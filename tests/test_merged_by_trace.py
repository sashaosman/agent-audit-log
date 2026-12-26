from agent_audit_log import AuditEvent, AuditTrail, EventKind, load_jsonl


def log(trail, actor, action, trace_id):
    trail.log(AuditEvent(EventKind.TOOL_CALL, actor, action, "db/1", "success", trace_id))


def test_merged_by_trace_spans_both_trails_in_order():
    a = AuditTrail()
    log(a, "agent-a", "read", "t-1")
    log(a, "agent-a", "write", "t-2")
    b = AuditTrail()
    log(b, "agent-b", "publish", "t-1")

    merged = a.merged_by_trace(b, "t-1")
    assert [r.action for r in merged] == ["read", "publish"]
    assert all(r.trace_id == "t-1" for r in merged)


def test_merged_by_trace_unknown_is_empty_and_originals_alone():
    a = AuditTrail()
    log(a, "agent-a", "read", "t-1")
    b = AuditTrail()
    log(b, "agent-b", "read", "t-1")
    assert a.merged_by_trace(b, "t-9") == []
    assert len(a) == 1 and len(b) == 1


def test_export_merged_jsonl_can_filter_by_trace(tmp_path):
    a = AuditTrail()
    log(a, "agent-a", "read", "t-1")
    log(a, "agent-a", "write", "t-2")
    b = AuditTrail()
    log(b, "agent-b", "publish", "t-1")

    out = tmp_path / "trace.jsonl"
    assert a.export_merged_jsonl(b, str(out), trace_id="t-1") == 2
    rows = load_jsonl(str(out))
    assert [r["action"] for r in rows] == ["read", "publish"]
