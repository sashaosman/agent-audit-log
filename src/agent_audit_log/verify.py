"""Verify a stored audit trail without loading it as live objects.

Works on plain rows (dicts), the shape you get from a JSONL export, so an
operator can check a file pulled out of cold storage. Returns the sequence
number of the first record that fails, because "the chain is broken" is
less useful than "the chain breaks at record 41".
"""

from __future__ import annotations

import sys

from .trail import _hash, load_jsonl


def verify_rows(rows: list[dict]) -> tuple[bool, int | None]:
    prev = "GENESIS"
    for row in rows:
        if row["prev_hash"] != prev:
            return False, row["seq"]
        payload = {k: v for k, v in row.items() if k != "record_hash"}
        if _hash(payload) != row["record_hash"]:
            return False, row["seq"]
        prev = row["record_hash"]
    return True, None


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: agent-audit-verify <audit.jsonl>", file=sys.stderr)
        return 2
    try:
        rows = load_jsonl(args[0])
    except FileNotFoundError:
        print(f"error: no such file: {args[0]}", file=sys.stderr)
        return 2
    except Exception as exc:  # unreadable or malformed jsonl
        print(f"error: could not read {args[0]}: {exc}", file=sys.stderr)
        return 2
    if not rows:
        print("OK: 0 records, nothing to verify")
        return 0
    ok, bad_seq = verify_rows(rows)
    if ok:
        print(f"OK: {len(rows)} records, chain intact")
        return 0
    print(f"BROKEN: first bad record at seq {bad_seq}")
    return 1


__all__ = ["verify_rows", "main"]
