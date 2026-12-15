from agent_audit_log import AuditEvent, AuditTrail, EventKind


def trail_with_traffic() -> AuditTrail:
    trail = AuditTrail()
    trail.log(AuditEvent(kind=EventKind.TOOL_CALL, actor="scout", action="lookup"))
    trail.log(AuditEvent(kind=EventKind.TOOL_CALL, actor="scout", action="send", outcome="failed"))
    trail.log(AuditEvent(kind=EventKind.MODEL_CALL, actor="scribe", action="draft"))
    return trail


def test_counts_by_actor_groups_outcomes():
    counts = trail_with_traffic().counts_by_actor()
    assert counts == {
        "scout": {"failed": 1, "success": 1},
        "scribe": {"success": 1},
    }


def test_counts_by_actor_empty_trail():
    assert AuditTrail().counts_by_actor() == {}


def test_counts_by_actor_keys_sorted():
    counts = trail_with_traffic().counts_by_actor()
    assert list(counts) == sorted(counts)
    for outcomes in counts.values():
        assert list(outcomes) == sorted(outcomes)
