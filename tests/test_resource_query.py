from agent_audit_log import AuditEvent, AuditTrail, EventKind


def make_trail() -> AuditTrail:
    trail = AuditTrail()
    trail.log(AuditEvent(kind=EventKind.DATA_ACCESS, actor="agent-a", action="read",
                         resource="db/customers/123", trace_id="t1"))
    trail.log(AuditEvent(kind=EventKind.TOOL_CALL, actor="agent-b", action="update",
                         resource="db/customers/123", trace_id="t2"))
    trail.log(AuditEvent(kind=EventKind.DATA_ACCESS, actor="agent-a", action="read",
                         resource="db/orders/9", trace_id="t3"))
    return trail


def test_by_resource_spans_actors():
    records = make_trail().by_resource("db/customers/123")
    assert [r.actor for r in records] == ["agent-a", "agent-b"]
    assert [r.action for r in records] == ["read", "update"]


def test_by_resource_no_match_is_empty():
    assert make_trail().by_resource("db/nope") == []
