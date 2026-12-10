from agent_audit_log import AuditEvent, AuditTrail, EventKind


def test_counts_by_kind_and_outcome():
    trail = AuditTrail()
    trail.log(AuditEvent(kind=EventKind.TOOL_CALL, actor="a", action="lookup"))
    trail.log(AuditEvent(kind=EventKind.TOOL_CALL, actor="a", action="send", outcome="failed"))
    trail.log(AuditEvent(kind=EventKind.MODEL_CALL, actor="a", action="draft"))
    counts = trail.counts()
    assert counts["total"] == 3
    assert counts["by_kind"] == {"model_call": 1, "tool_call": 2}
    assert counts["by_outcome"] == {"failed": 1, "success": 2}


def test_counts_empty_trail():
    assert AuditTrail().counts() == {"total": 0, "by_kind": {}, "by_outcome": {}}
