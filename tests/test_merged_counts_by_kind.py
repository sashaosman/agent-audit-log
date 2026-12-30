from agent_audit_log import AuditEvent, AuditTrail, EventKind


def log(trail, kind, actor, action):
    trail.log(AuditEvent(kind, actor, action, "db/1", "success", "t1"))


def test_merged_counts_by_kind_spans_both_trails():
    a = AuditTrail()
    log(a, EventKind.TOOL_CALL, "agent-a", "read")
    log(a, EventKind.TOOL_CALL, "agent-a", "write")
    b = AuditTrail()
    log(b, EventKind.ERROR, "agent-b", "publish")
    log(b, EventKind.TOOL_CALL, "agent-b", "read")

    assert a.merged_counts_by_kind(b) == {"error": 1, "tool_call": 3}


def test_merged_kind_counts_line_up_with_merged_by_kind():
    a = AuditTrail()
    log(a, EventKind.TOOL_CALL, "agent-a", "read")
    b = AuditTrail()
    log(b, EventKind.DECISION, "agent-b", "publish")
    log(b, EventKind.TOOL_CALL, "agent-b", "read")

    counts = a.merged_counts_by_kind(b)
    for kind, n in counts.items():
        assert len(a.merged_by_kind(b, kind)) == n
    assert sum(counts.values()) == len(a.merged_records(b))


def test_merged_counts_by_kind_empty_and_originals_unchanged():
    a = AuditTrail()
    b = AuditTrail()
    assert a.merged_counts_by_kind(b) == {}
    log(a, EventKind.TOOL_CALL, "agent-a", "read")
    assert a.merged_counts_by_kind(b) == {"tool_call": 1}
    assert len(a) == 1 and len(b) == 0
