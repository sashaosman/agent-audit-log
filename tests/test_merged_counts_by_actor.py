from agent_audit_log import AuditEvent, AuditTrail, EventKind


def log(trail, actor, outcome):
    trail.log(AuditEvent(EventKind.TOOL_CALL, actor, "read", "db/1", outcome, "t1"))


def test_merged_counts_by_actor_spans_both_trails():
    a = AuditTrail()
    log(a, "agent-a", "success")
    log(a, "agent-a", "failed")
    b = AuditTrail()
    log(b, "agent-a", "success")
    log(b, "agent-b", "failed")

    assert a.merged_counts_by_actor(b) == {
        "agent-a": {"failed": 1, "success": 2},
        "agent-b": {"failed": 1},
    }


def test_merged_actor_counts_line_up_with_merged_by_actor():
    a = AuditTrail()
    log(a, "agent-a", "success")
    b = AuditTrail()
    log(b, "agent-b", "failed")
    log(b, "agent-a", "failed")

    counts = a.merged_counts_by_actor(b)
    for actor, outcomes in counts.items():
        assert sum(outcomes.values()) == len(a.merged_by_actor(b, actor))
    assert sum(sum(o.values()) for o in counts.values()) == len(a.merged_records(b))


def test_merged_counts_by_actor_empty_and_originals_unchanged():
    a = AuditTrail()
    b = AuditTrail()
    assert a.merged_counts_by_actor(b) == {}
    log(a, "agent-a", "success")
    assert a.merged_counts_by_actor(b) == {"agent-a": {"success": 1}}
    assert len(a) == 1 and len(b) == 0
