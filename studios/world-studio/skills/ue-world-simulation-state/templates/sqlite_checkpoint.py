"""Offline checkpoint storage template. The caller owns the authorized SQLite connection."""

import hashlib
import json
import sqlite3
import zlib

MAX_CHECKPOINT = 4 * 1024 * 1024
MAX_BLOB = MAX_CHECKPOINT + 64 * 1024


def create_table(connection: sqlite3.Connection):
    connection.execute("""
        CREATE TABLE IF NOT EXISTS simulation_checkpoint (
            world TEXT PRIMARY KEY,
            revision INTEGER NOT NULL,
            size INTEGER NOT NULL,
            sha256 BLOB NOT NULL,
            compressed BLOB NOT NULL
        )
    """)


def save(connection, world, revision, expected_revision, validated_document):
    """Publish a Rust-validated checkpoint with a compare-and-swap on the current revision."""
    payload = validated_document.encode("utf-8")
    if not 0 < len(payload) <= MAX_CHECKPOINT:
        raise ValueError("Checkpoint outside byte budget")
    header = json.loads(payload)
    if header["world"] != world or header["revision"] != revision:
        raise ValueError("Checkpoint metadata does not match the document")
    if type(revision) is not int or not 0 <= revision < (1 << 53) or (
        expected_revision is not None and revision <= expected_revision
    ):
        raise ValueError("Revision must advance")
    if connection.in_transaction:
        raise ValueError("Checkpoint requires its own transaction")
    compressed = zlib.compress(payload)
    connection.execute("BEGIN IMMEDIATE")
    try:
        current = connection.execute(
            "SELECT revision FROM simulation_checkpoint WHERE world = ?", (world,)
        ).fetchone()
        if (None if current is None else current[0]) != expected_revision:
            raise ValueError("Checkpoint revision changed")
        connection.execute("""
            INSERT INTO simulation_checkpoint VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(world) DO UPDATE SET revision=excluded.revision, size=excluded.size,
                sha256=excluded.sha256, compressed=excluded.compressed
        """, (world, revision, len(payload), hashlib.sha256(payload).digest(), compressed))
        connection.execute("COMMIT")
    except BaseException:
        if connection.in_transaction:
            connection.execute("ROLLBACK")
        raise


def restore(connection, world):
    """Read a digest-checked checkpoint. Call world_state_validate before runtime use."""
    row = connection.execute("""
        SELECT revision, size,
            CASE WHEN length(sha256) = 32 THEN sha256 END,
            CASE WHEN length(compressed) <= ? THEN compressed END
        FROM simulation_checkpoint WHERE world = ?
    """, (MAX_BLOB, world)).fetchone()
    if row is None:
        return None
    revision, size, digest, compressed = row
    if type(size) is not int or not 0 < size <= MAX_CHECKPOINT or not isinstance(compressed, bytes):
        raise ValueError("Invalid stored checkpoint bounds")
    decoder = zlib.decompressobj()
    try:
        payload = decoder.decompress(compressed, size + 1)
    except zlib.error as error:
        raise ValueError("Invalid compressed checkpoint") from error
    if (len(payload) != size or not decoder.eof or decoder.unused_data
            or decoder.unconsumed_tail or hashlib.sha256(payload).digest() != digest):
        raise ValueError("Checkpoint integrity check failed")
    document = payload.decode("utf-8")
    header = json.loads(document)
    if header["world"] != world or header["revision"] != revision:
        raise ValueError("Stored metadata does not match the document")
    return revision, document
