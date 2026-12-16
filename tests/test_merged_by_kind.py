from agent_audit_log import AuditEvent, AuditTrail, EventKind


def log(trail, kind, actor, action):
    trail.log(AuditEvent(kind, actor, action, "db/x", "success", "t1"))


def test_merged_by_kind_spans_both_trails_in_order():
    a = AuditTrail()
    log(a, EventKind.TOOL_CALL, "agent-a", "a1")
    log(a, EventKind.ERROR, "agent-a", "boom")
    b = AuditTrail()
    log(b, EventKind.TOOL_CALL, "agent-b", "b1")

    merged = a.merged_by_kind(b, EventKind.TOOL_CALL)
    assert [r.action for r in merged] == ["a1", "b1"]
    assert all(r.kind == "tool_call" for r in merged)


def test_merged_by_kind_accepts_a_plain_string():
    a = AuditTrail()
    log(a, EventKind.TOOL_CALL, "agent-a", "a1")
    assert len(a.merged_by_kind(AuditTrail(), "tool_call")) == 1


def test_merged_by_kind_leaves_originals_alone():
    a = AuditTrail()
    log(a, EventKind.TOOL_CALL, "agent-a", "a1")
    b = AuditTrail()
    log(b, EventKind.ERROR, "agent-b", "boom")
    a.merged_by_kind(b, EventKind.TOOL_CALL)
    assert len(a) == 1 and len(b) == 1
