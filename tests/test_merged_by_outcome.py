from agent_audit_log import AuditEvent, AuditTrail, EventKind


def log(trail, actor, action, outcome):
    trail.log(AuditEvent(EventKind.TOOL_CALL, actor, action, "db/1", outcome, "t1"))


def test_merged_by_outcome_spans_both_trails_in_order():
    a = AuditTrail()
    log(a, "agent-a", "read", "success")
    log(a, "agent-a", "write", "failed")
    b = AuditTrail()
    log(b, "agent-b", "publish", "failed")

    merged = a.merged_by_outcome(b, "failed")
    assert [r.action for r in merged] == ["write", "publish"]
    assert all(r.outcome == "failed" for r in merged)


def test_merged_by_outcome_success_cut():
    a = AuditTrail()
    log(a, "agent-a", "read", "success")
    b = AuditTrail()
    log(b, "agent-b", "publish", "failed")
    assert [r.action for r in a.merged_by_outcome(b, "success")] == ["read"]


def test_merged_by_outcome_unknown_is_empty_and_originals_alone():
    a = AuditTrail()
    log(a, "agent-a", "read", "success")
    b = AuditTrail()
    log(b, "agent-b", "read", "success")
    assert a.merged_by_outcome(b, "partial") == []
    assert len(a) == 1 and len(b) == 1
