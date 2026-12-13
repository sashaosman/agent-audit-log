from agent_audit_log import AuditEvent, AuditTrail, EventKind


def log(trail, actor, action):
    trail.log(
        AuditEvent(EventKind.TOOL_CALL, actor, action, "db/x", "success", "t1")
    )


def test_merged_by_actor_spans_both_trails_in_order():
    a = AuditTrail()
    log(a, "agent-a", "a1")
    log(a, "agent-b", "b1")
    b = AuditTrail()
    log(b, "agent-a", "a2")

    merged = a.merged_by_actor(b, "agent-a")
    assert [r.action for r in merged] == ["a1", "a2"]
    assert all(r.actor == "agent-a" for r in merged)


def test_merged_by_actor_unknown_actor_is_empty():
    a = AuditTrail()
    log(a, "agent-a", "a1")
    assert a.merged_by_actor(AuditTrail(), "nobody") == []


def test_merged_by_actor_leaves_originals_alone():
    a = AuditTrail()
    log(a, "agent-a", "a1")
    b = AuditTrail()
    log(b, "agent-a", "a2")
    a.merged_by_actor(b, "agent-a")
    assert len(a) == 1 and len(b) == 1
