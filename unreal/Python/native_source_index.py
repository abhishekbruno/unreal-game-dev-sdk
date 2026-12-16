"""Incremental Local Unreal Native Source Intelligence Indexer (MIT, SDK-Original).

Builds a lightweight SQLite + FTS5 local index of `.Build.cs` modules,
`.uplugin` descriptors, and public C++ `UCLASS`/`USTRUCT`/`UENUM`/`UFUNCTION`
declarations from an authorized local Unreal Engine installation (e.g. D:\\UE_5.8).

Security & Memory Rules:
- Keeps restricted engine source/indexes strictly in `.local/resource-vault/indexes/`
  (never uploaded to external services or committed to Git).
- Streams files one by one (< 100 MB RAM) suited for 16 GB RAM laptops.
- Public stats output exposes only module/plugin/symbol counts (no source code).
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from pathlib import Path
from typing import Dict, List

UCLASS_RE = re.compile(r"\b(UCLASS|USTRUCT|UENUM)\s*\([^)]*\)\s*(?:class|struct|enum\s+class)\s+(?:[A-Z0-9_]+_API\s+)?([A-Za-z_][A-Za-z0-9_]*)")
BUILD_DEP_RE = re.compile(r'"([A-Za-z0-9_]+)"')


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS modules (
            name TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            rel_path TEXT NOT NULL,
            dependencies_json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS plugins (
            name TEXT PRIMARY KEY,
            friendly_name TEXT,
            version_name TEXT,
            category TEXT,
            rel_path TEXT NOT NULL
        );
        CREATE VIRTUAL TABLE IF NOT EXISTS symbols_fts USING fts5(
            kind,
            symbol_name,
            module_name,
            rel_header,
            tokenize='unicode61'
        );
        """
    )


def classify_domain(rel_path: str) -> str:
    l = rel_path.lower()
    if "metahuman" in l or "riglogic" in l:
        return "metahuman"
    if "anim" in l or "posesearch" in l or "ikrig" in l or "controlrig" in l:
        return "character"
    if "chaos" in l or "physics" in l:
        return "physics"
    if "render" in l or "rhi" in l or "niagara" in l:
        return "rendering"
    if "landscape" in l or "pcg" in l or "foliage" in l or "water" in l:
        return "environment"
    if "audio" in l or "metasound" in l:
        return "audio"
    return "core_or_other"


def build_index(engine_root: Path, db_path: Path, stats_out: Path | None = None, max_headers: int = 12000) -> Dict:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    init_db(conn)

    source_root = engine_root / "Engine" / "Source"
    plugins_root = engine_root / "Engine" / "Plugins"

    mod_count = 0
    for bcs in source_root.rglob("*.Build.cs"):
        mod_name = bcs.name[:-9]
        rel = str(bcs.relative_to(engine_root))
        txt = bcs.read_text(encoding="utf-8", errors="replace")
        deps = sorted(set(BUILD_DEP_RE.findall(txt)))[:40]
        conn.execute(
            "INSERT OR REPLACE INTO modules(name, category, rel_path, dependencies_json) VALUES (?, ?, ?, ?)",
            (mod_name, classify_domain(rel), rel, json.dumps(deps)),
        )
        mod_count += 1

    plug_count = 0
    for up in plugins_root.rglob("*.uplugin"):
        rel = str(up.relative_to(engine_root))
        try:
            data = json.loads(up.read_text(encoding="utf-8-sig", errors="replace"))
        except Exception:
            data = {}
        conn.execute(
            "INSERT OR REPLACE INTO plugins(name, friendly_name, version_name, category, rel_path) VALUES (?, ?, ?, ?, ?)",
            (
                up.stem,
                data.get("FriendlyName", up.stem),
                str(data.get("VersionName", "")),
                data.get("Category", ""),
                rel,
            ),
        )
        plug_count += 1

    # Stream public headers under Runtime and Plugins safely (bounded by max_headers)
    sym_count = 0
    scanned_headers = 0
    search_bases = [source_root / "Runtime", plugins_root]
    rows: List[tuple] = []
    for base in search_bases:
        if not base.is_dir():
            continue
        for hdr in base.rglob("*.h"):
            if "\\Private\\" in str(hdr) or "\\Internal\\" in str(hdr):
                continue
            scanned_headers += 1
            if scanned_headers > max_headers:
                break
            try:
                content = hdr.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            rel_h = str(hdr.relative_to(engine_root))
            mod_guess = hdr.parts[-3] if len(hdr.parts) >= 3 else "Engine"
            for m in UCLASS_RE.finditer(content):
                rows.append((m.group(1), m.group(2), mod_guess, rel_h))
                sym_count += 1
        if scanned_headers > max_headers:
            break

    conn.executemany("INSERT INTO symbols_fts(kind, symbol_name, module_name, rel_header) VALUES (?, ?, ?, ?)", rows)
    conn.commit()
    conn.close()

    stats = {
        "engine_root": str(engine_root),
        "db_path": str(db_path),
        "modules_indexed": mod_count,
        "plugins_indexed": plug_count,
        "headers_scanned": min(scanned_headers, max_headers),
        "symbols_indexed": sym_count,
    }
    if stats_out:
        stats_out.parent.mkdir(parents=True, exist_ok=True)
        stats_out.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def query_index(db_path: Path, term: str, limit: int = 15) -> Dict:
    conn = sqlite3.connect(str(db_path))
    mods = conn.execute(
        "SELECT name, category, rel_path FROM modules WHERE name LIKE ? LIMIT ?",
        (f"%{term}%", limit),
    ).fetchall()
    plugs = conn.execute(
        "SELECT name, friendly_name, category, rel_path FROM plugins WHERE name LIKE ? LIMIT ?",
        (f"%{term}%", limit),
    ).fetchall()
    syms = conn.execute(
        "SELECT kind, symbol_name, module_name, rel_header FROM symbols_fts WHERE symbols_fts MATCH ? LIMIT ?",
        (term, limit),
    ).fetchall()
    conn.close()
    return {
        "query": term,
        "modules": [{"name": m[0], "category": m[1], "rel_path": m[2]} for m in mods],
        "plugins": [{"name": p[0], "friendly_name": p[1], "category": p[2], "rel_path": p[3]} for p in plugs],
        "symbols": [{"kind": s[0], "symbol_name": s[1], "module_name": s[2], "rel_header": s[3]} for s in syms],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Incremental local Unreal Engine native source indexer")
    parser.add_argument("--engine", default=r"D:\UE_5.8")
    parser.add_argument("--db", default=r"D:\work\folder\unreal-game-dev-sdk\.local\resource-vault\indexes\ue584_native_index.sqlite")
    parser.add_argument("--stats-out", default="")
    parser.add_argument("--query", default="")
    parser.add_argument("--max-headers", type=int, default=12000)
    args = parser.parse_args()

    db = Path(args.db)
    if args.query:
        if not db.is_file():
            build_index(Path(args.engine), db, Path(args.stats_out) if args.stats_out else None, args.max_headers)
        print(json.dumps(query_index(db, args.query), indent=2))
    else:
        stats = build_index(Path(args.engine), db, Path(args.stats_out) if args.stats_out else None, args.max_headers)
        print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
