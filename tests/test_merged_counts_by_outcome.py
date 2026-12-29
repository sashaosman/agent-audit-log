from agent_audit_log import AuditEvent, AuditTrail, EventKind


def log(trail, actor, action, outcome):
    trail.log(AuditEvent(EventKind.TOOL_CALL, actor, action, "db/1", outcome, "t1"))


def test_merged_counts_by_outcome_spans_both_trails():
    a = AuditTrail()
    log(a, "agent-a", "read", "success")
    log(a, "agent-a", "write", "failed")
    b = AuditTrail()
    log(b, "agent-b", "publish", "failed")
    log(b, "agent-b", "read", "success")

    assert a.merged_counts_by_outcome(b) == {"failed": 2, "success": 2}


def test_merged_counts_line_up_with_merged_by_outcome():
    a = AuditTrail()
    log(a, "agent-a", "read", "success")
    log(a, "agent-a", "write", "failed")
    b = AuditTrail()
    log(b, "agent-b", "publish", "failed")

    counts = a.merged_counts_by_outcome(b)
    for outcome, n in counts.items():
        assert len(a.merged_by_outcome(b, outcome)) == n
    assert sum(counts.values()) == len(a.merged_records(b))


def test_merged_counts_empty_and_originals_unchanged():
    a = AuditTrail()
    b = AuditTrail()
    assert a.merged_counts_by_outcome(b) == {}
    log(a, "agent-a", "read", "success")
    assert a.merged_counts_by_outcome(b) == {"success": 1}
    assert len(a) == 1 and len(b) == 0
