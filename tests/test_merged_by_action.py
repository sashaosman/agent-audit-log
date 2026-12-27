from agent_audit_log import AuditEvent, AuditTrail, EventKind, load_jsonl


def log(trail, actor, action, trace_id="t-1"):
    trail.log(AuditEvent(EventKind.TOOL_CALL, actor, action, "db/1", "success", trace_id))


def test_merged_by_action_spans_both_trails_in_order():
    a = AuditTrail()
    log(a, "agent-a", "read")
    log(a, "agent-a", "write")
    b = AuditTrail()
    log(b, "agent-b", "read")
    merged = a.merged_by_action(b, "read")
    assert [r.actor for r in merged] == ["agent-a", "agent-b"]
    assert all(r.action == "read" for r in merged)


def test_merged_by_action_unknown_is_empty_and_originals_alone():
    a = AuditTrail(); log(a, "agent-a", "read")
    b = AuditTrail(); log(b, "agent-b", "read")
    assert a.merged_by_action(b, "delete") == []
    assert len(a) == 1 and len(b) == 1


def test_export_merged_jsonl_can_filter_by_action(tmp_path):
    a = AuditTrail(); log(a, "agent-a", "read"); log(a, "agent-a", "write")
    b = AuditTrail(); log(b, "agent-b", "read")
    out = tmp_path / "action.jsonl"
    assert a.export_merged_jsonl(b, str(out), action="read") == 2
    rows = load_jsonl(str(out))
    assert [r["actor"] for r in rows] == ["agent-a", "agent-b"]
