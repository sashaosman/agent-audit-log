from dataclasses import asdict

from agent_audit_log import AuditEvent, AuditTrail, EventKind, MemorySink, verify_rows


def make_trail() -> AuditTrail:
    trail = AuditTrail(sink=MemorySink())
    trail.log(AuditEvent(kind=EventKind.TOOL_CALL, actor="agent-a", action="lookup", trace_id="t1"))
    trail.log(AuditEvent(kind=EventKind.MODEL_CALL, actor="agent-a", action="draft", trace_id="t1"))
    trail.log(AuditEvent(kind=EventKind.TOOL_CALL, actor="agent-b", action="send", trace_id="t2"))
    trail.log(AuditEvent(kind=EventKind.ERROR, actor="agent-b", action="send", outcome="failed", trace_id="t2"))
    return trail


def test_by_kind_with_enum():
    kinds = make_trail().by_kind(EventKind.TOOL_CALL)
    assert [r.action for r in kinds] == ["lookup", "send"]


def test_by_kind_with_plain_string():
    # exported trails come back as strings, queries should still work
    assert len(make_trail().by_kind("error")) == 1


def test_by_kind_no_match():
    assert make_trail().by_kind(EventKind.HANDOFF) == []


def test_verify_rows_on_exported_records():
    trail = make_trail()
    rows = [asdict(r) for r in trail._records]
    ok, bad = verify_rows(rows)
    assert ok and bad is None


def test_verify_rows_spots_a_tampered_record():
    trail = make_trail()
    rows = [asdict(r) for r in trail._records]
    rows[1]["actor"] = "someone-else"
    ok, bad = verify_rows(rows)
    assert not ok and bad == 1
