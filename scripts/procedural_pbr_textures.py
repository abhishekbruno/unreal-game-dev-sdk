"""Deterministic, zero-dependency procedural PBR texture generator (Albedo, Normal, ORM) for UE 5.8+."""

from __future__ import annotations

import argparse
import hashlib
import math
import struct
import zlib
from pathlib import Path


def _hash2d(ix: int, iy: int, seed: int) -> float:
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def _tile_noise(u: float, v: float, period: int, seed: int) -> float:
    x = u * period
    y = v * period
    x0 = int(math.floor(x)) % period
    y0 = int(math.floor(y)) % period
    x1 = (x0 + 1) % period
    y1 = (y0 + 1) % period
    tx = x - math.floor(x)
    ty = y - math.floor(y)
    sx = tx * tx * (3.0 - 2.0 * tx)
    sy = ty * ty * (3.0 - 2.0 * ty)
    c00 = _hash2d(x0, y0, seed)
    c10 = _hash2d(x1, y0, seed)
    c01 = _hash2d(x0, y1, seed)
    c11 = _hash2d(x1, y1, seed)
    a = c00 + (c10 - c00) * sx
    b = c01 + (c11 - c01) * sx
    return a + (b - a) * sy


def _fbm_tile(u: float, v: float, base_period: int, octaves: int, seed: int) -> float:
    val = 0.0
    amp = 0.5
    norm = 0.0
    freq = base_period
    for i in range(octaves):
        val += amp * _tile_noise(u, v, freq, seed + i * 31)
        norm += amp
        amp *= 0.5
        freq *= 2
    return val / max(norm, 1e-6)


def _clamp_u8(x: float) -> int:
    return max(0, min(255, int(round(x * 255.0))))


def _write_png_rgb(path: Path, width: int, height: int, rgb_bytes: bytes) -> None:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    stride = width * 3
    raw_rows = bytearray()
    for y in range(height):
        raw_rows.append(0)  # filter type 0
        start = y * stride
        raw_rows.extend(rgb_bytes[start : start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(raw_rows), 6)) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _height_to_normal(heights: list[float], size: int, strength: float) -> bytes:
    out = bytearray(size * size * 3)
    for y in range(size):
        ym = (y - 1) % size
        yp = (y + 1) % size
        for x in range(size):
            xm = (x - 1) % size
            xp = (x + 1) % size
            dx = (heights[y * size + xp] - heights[y * size + xm]) * strength
            dy = (heights[yp * size + x] - heights[ym * size + x]) * strength
            nx, ny, nz = -dx, -dy, 1.0
            inv = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            idx = (y * size + x) * 3
            out[idx] = _clamp_u8((nx * inv) * 0.5 + 0.5)
            out[idx + 1] = _clamp_u8((ny * inv) * 0.5 + 0.5)
            out[idx + 2] = _clamp_u8((nz * inv) * 0.5 + 0.5)
    return bytes(out)


def generate_surface_set(out_dir: Path, preset: str, size: int = 256) -> dict[str, str]:
    """Generate tileable Albedo, Normal, and ORM (R=AO, G=Roughness, B=Metallic) PNGs."""
    albedo = bytearray(size * size * 3)
    orm = bytearray(size * size * 3)
    heights = [0.0] * (size * size)

    for y in range(size):
        v = y / size
        for x in range(size):
            u = x / size
            idx = (y * size + x) * 3
            n_macro = _fbm_tile(u, v, 4, 3, 11)
            n_micro = _fbm_tile(u, v, 16, 3, 73)
            # Anisotropic streak noise for brushed metals
            n_streak = _tile_noise(u, v * 0.15, 64, 199)

            if preset == "concrete":
                # Slab joints every 0.5 UV
                seam = min(abs((u * 2.0) % 1.0 - 0.5), abs((v * 2.0) % 1.0 - 0.5))
                joint = 1.0 if seam > 0.485 else 0.0
                h = 0.55 + 0.25 * (n_macro - 0.5) + 0.22 * (n_micro - 0.5) - 0.35 * joint
                base = 0.26 + 0.09 * (n_macro - 0.5) + 0.06 * (n_micro - 0.5) - 0.09 * joint
                ao = 0.92 - 0.42 * joint - 0.12 * max(0.0, 0.5 - n_macro)
                rough = 0.72 + 0.18 * n_macro + 0.08 * n_micro - 0.08 * (1.0 - n_macro)
                metal = 0.0
                r, g, b = base, base * 1.01, base * 1.02

            elif preset == "brushed_steel":
                h = 0.5 + 0.28 * (n_streak - 0.5) + 0.10 * (n_micro - 0.5)
                base = 0.44 + 0.12 * (n_streak - 0.5) + 0.06 * (n_macro - 0.5)
                ao = 0.88 + 0.10 * n_streak
                rough = 0.24 + 0.16 * n_macro + 0.08 * (1.0 - n_streak)
                metal = 0.92
                r, g, b = base * 0.96, base * 0.99, base * 1.04

            elif preset == "painted_steel":
                # Continuous industrial slate-blue enamel with organic micro-grain and subtle localized scuffs
                streak = _fbm_tile(u, v, 8, 3, 19)
                scuff = max(0.0, (n_macro - 0.68) * 3.1)
                fleck = 1.0 if n_micro > 0.76 and n_macro > 0.56 else 0.0
                h = 0.52 + 0.06 * (streak - 0.5) - 0.08 * scuff + 0.05 * (n_micro - 0.5)
                r = (0.14 + 0.04 * streak) * (1.0 - 0.35 * fleck) + 0.26 * fleck
                g = (0.19 + 0.04 * streak) * (1.0 - 0.35 * fleck) + 0.28 * fleck
                b = (0.25 + 0.05 * streak) * (1.0 - 0.35 * fleck) + 0.31 * fleck
                ao = 0.94 - 0.14 * scuff - 0.10 * fleck
                rough = (0.44 + 0.14 * n_macro + 0.06 * streak) * (1.0 - 0.4 * fleck) + 0.28 * fleck
                metal = 0.18 + 0.65 * fleck

            elif preset == "rusted_copper":
                ox = max(0.0, (n_macro - 0.52) * 2.2)
                h = 0.5 + 0.25 * (n_micro - 0.5) + 0.20 * ox
                r = 0.64 * (1.0 - ox) + 0.34 * ox
                g = 0.34 * (1.0 - ox) + 0.16 * ox
                b = 0.18 * (1.0 - ox) + 0.10 * ox
                ao = 0.90 - 0.25 * ox
                rough = 0.26 + 0.45 * ox + 0.10 * n_micro
                metal = 0.92 * (1.0 - ox) + 0.15 * ox

            elif preset == "hazard_trim":
                stripe = ((u * 4.0 + v * 4.0) % 1.0) < 0.5
                wear = 1.0 if n_macro > 0.72 else 0.0
                h = 0.5 + 0.08 * (n_micro - 0.5) - 0.12 * wear
                if wear > 0.5:
                    r, g, b = 0.38, 0.40, 0.42
                    metal, rough = 0.85, 0.32
                elif stripe:
                    r, g, b = 0.78 - 0.10 * n_micro, 0.50 - 0.08 * n_micro, 0.05
                    metal, rough = 0.12, 0.44 + 0.12 * n_micro
                else:
                    r, g, b = 0.09, 0.10, 0.11
                    metal, rough = 0.15, 0.52 + 0.12 * n_micro
                ao = 0.90 - 0.18 * wear

            else:  # floor_grate
                gx = abs((u * 8.0) % 1.0 - 0.5)
                gy = abs((v * 8.0) % 1.0 - 0.5)
                bar = 1.0 if (gx > 0.34 or gy > 0.34) else 0.0
                h = 0.25 + 0.60 * bar + 0.08 * (n_micro - 0.5)
                base = (0.36 * bar + 0.09 * (1.0 - bar)) * (0.9 + 0.2 * n_macro)
                r, g, b = base, base * 1.02, base * 1.05
                ao = 0.38 + 0.58 * bar
                rough = 0.34 + 0.22 * (1.0 - bar) + 0.12 * n_micro
                metal = 0.88 * bar + 0.20 * (1.0 - bar)

            heights[y * size + x] = h
            albedo[idx] = _clamp_u8(r)
            albedo[idx + 1] = _clamp_u8(g)
            albedo[idx + 2] = _clamp_u8(b)
            orm[idx] = _clamp_u8(ao)
            orm[idx + 1] = _clamp_u8(rough)
            orm[idx + 2] = _clamp_u8(metal)

    norm_bytes = _height_to_normal(heights, size, 3.2)
    files = {
        "albedo": str(out_dir / f"T_{preset}_Albedo.png"),
        "normal": str(out_dir / f"T_{preset}_Normal.png"),
        "orm": str(out_dir / f"T_{preset}_ORM.png"),
    }
    _write_png_rgb(Path(files["albedo"]), size, size, bytes(albedo))
    _write_png_rgb(Path(files["normal"]), size, size, norm_bytes)
    _write_png_rgb(Path(files["orm"]), size, size, bytes(orm))
    return files


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--size", type=int, default=256)
    args = parser.parse_args()
    manifest = {}
    for preset in ("concrete", "brushed_steel", "painted_steel", "rusted_copper", "hazard_trim", "floor_grate"):
        manifest[preset] = generate_surface_set(args.out, preset, size=args.size)
    print(manifest)


if __name__ == "__main__":
    main()
