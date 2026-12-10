import json

import pytest

from agent_audit_log import AuditEvent, AuditTrail, EventKind


def make_trail() -> AuditTrail:
    trail = AuditTrail()
    trail.log(AuditEvent(kind=EventKind.TOOL_CALL, actor="agent-a", action="lookup", trace_id="t1"))
    trail.log(AuditEvent(kind=EventKind.ERROR, actor="agent-a", action="send", outcome="failed", trace_id="t1"))
    return trail


def test_from_jsonl_round_trip(tmp_path):
    trail = make_trail()
    path = tmp_path / "trail.jsonl"
    trail.export_jsonl(str(path))
    loaded = AuditTrail.from_jsonl(str(path))
    assert len(loaded) == 2
    assert loaded.verify()
    assert [r.action for r in loaded.by_trace("t1")] == ["lookup", "send"]
    assert len(loaded.failures()) == 1


def test_from_jsonl_rejects_tampering(tmp_path):
    trail = make_trail()
    path = tmp_path / "trail.jsonl"
    trail.export_jsonl(str(path))
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    rows[1]["actor"] = "mallory"
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        AuditTrail.from_jsonl(str(path))
