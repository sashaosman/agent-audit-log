from agent_audit_log import AuditEvent, AuditTrail, EventKind


def log(trail, actor, action, resource):
    trail.log(
        AuditEvent(EventKind.TOOL_CALL, actor, action, resource, "success", "t1")
    )


def test_merged_by_resource_spans_both_trails_in_order():
    a = AuditTrail()
    log(a, "agent-a", "read", "db/customers/123")
    log(a, "agent-b", "read", "db/orders/9")
    b = AuditTrail()
    log(b, "agent-b", "update", "db/customers/123")

    merged = a.merged_by_resource(b, "db/customers/123")
    assert [r.action for r in merged] == ["read", "update"]
    assert all(r.resource == "db/customers/123" for r in merged)


def test_merged_by_resource_unknown_resource_is_empty():
    a = AuditTrail()
    log(a, "agent-a", "read", "db/customers/123")
    assert a.merged_by_resource(AuditTrail(), "db/nope") == []


def test_merged_by_resource_leaves_originals_alone():
    a = AuditTrail()
    log(a, "agent-a", "read", "db/customers/123")
    b = AuditTrail()
    log(b, "agent-b", "update", "db/customers/123")
    a.merged_by_resource(b, "db/customers/123")
    assert len(a) == 1 and len(b) == 1
