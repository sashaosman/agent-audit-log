from agent_audit_log import (
    AuditEvent,
    AuditTrail,
    EventKind,
    JsonlSink,
    MemorySink,
    load_jsonl,
)


def sample_event(**kw) -> AuditEvent:
    base = dict(
        kind=EventKind.TOOL_CALL,
        actor="support-agent",
        action="lookup_customer",
        resource="db/customers/123",
        trace_id="trace-1",
    )
    base.update(kw)
    return AuditEvent(**base)


def test_chain_verifies():
    trail = AuditTrail()
    trail.log(sample_event())
    trail.log(sample_event(action="issue_refund", outcome="blocked"))
    assert len(trail) == 2
    assert trail.verify()


def test_tampering_breaks_verification():
    trail = AuditTrail()
    record = trail.log(sample_event())
    trail.log(sample_event())
    record.action = "quietly_changed"
    assert not trail.verify()


def test_queries():
    trail = AuditTrail()
    trail.log(sample_event())
    trail.log(sample_event(trace_id="trace-2", outcome="error"))
    assert len(trail.by_trace("trace-1")) == 1
    assert len(trail.by_actor("support-agent")) == 2
    assert len(trail.failures()) == 1


def test_jsonl_round_trip(tmp_path):
    path = tmp_path / "audit.jsonl"
    trail = AuditTrail(sink=JsonlSink(path))
    trail.log(sample_event())
    trail.log(sample_event(action="export", outcome="blocked"))
    rows = load_jsonl(str(path))
    assert len(rows) == 2
    assert rows[1]["prev_hash"] == rows[0]["record_hash"]


def test_memory_sink():
    sink = MemorySink()
    trail = AuditTrail(sink=sink)
    trail.log(sample_event())
    assert sink.records[0]["action"] == "lookup_customer"
