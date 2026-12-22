# Agent Audit Log

Tamper evident, hash chained audit trails for AI agent systems.

## Commands (verified)
```bash
pip install -e ".[dev]"     # Python >=3.10, no runtime dependencies
python -m pytest -q         # 49 tests, no network
agent-audit-verify --help   # console script, after install
```
Pytest is configured in `pyproject.toml` (`pythonpath = ["src"]`), so tests run from a fresh clone with only pytest present.

## Layout
- `src/agent_audit_log/events.py` AuditEvent, EventKind
- `trail.py` AuditTrail, StoredRecord, load_jsonl. Each record hashes the one before it.
- `sinks.py` JsonlSink, MemorySink
- `verify.py` verify_rows plus the CLI. Works on plain dict rows from a JSONL export, returns the first broken sequence number.

## Conventions
- Python, src layout, `from __future__ import annotations`, dataclasses over dicts at boundaries.
- No new runtime dependency without a reason in the PR/commit text. Tests are plain pytest functions, no fixtures framework, no network.
- Module docstrings explain why, not what. Keep that voice. Short, concrete, no marketing.
- Every behaviour change gets a test in `tests/`, named for the behaviour.
- Do not edit `*.egg-info/`, `__pycache__/`, `.pytest_cache/`. They are build output.

## Watch out
- Hash input format is a compatibility surface. Changing serialisation, field order or defaults invalidates existing trails. If you must, version it and say so.
- Verification must stay usable on cold storage rows, with no live objects.
