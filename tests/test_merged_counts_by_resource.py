from agent_audit_log import AuditEvent, AuditTrail, EventKind


def log(trail, resource, outcome):
    trail.log(AuditEvent(EventKind.TOOL_CALL, "agent-a", "read", resource, outcome, "t1"))


def test_merged_counts_by_resource_spans_both_trails():
    a = AuditTrail()
    log(a, "db/1", "success")
    log(a, "db/1", "failed")
    b = AuditTrail()
    log(b, "db/1", "success")
    log(b, "db/2", "failed")

    assert a.merged_counts_by_resource(b) == {
        "db/1": {"failed": 1, "success": 2},
        "db/2": {"failed": 1},
    }


def test_merged_resource_counts_line_up_with_merged_by_resource():
    a = AuditTrail()
    log(a, "db/1", "success")
    b = AuditTrail()
    log(b, "db/2", "failed")
    log(b, "db/1", "failed")

    counts = a.merged_counts_by_resource(b)
    for resource, outcomes in counts.items():
        assert sum(outcomes.values()) == len(a.merged_by_resource(b, resource))
    assert sum(sum(o.values()) for o in counts.values()) == len(a.merged_records(b))


def test_merged_counts_by_resource_empty_and_originals_unchanged():
    a = AuditTrail()
    b = AuditTrail()
    assert a.merged_counts_by_resource(b) == {}
    log(a, "db/1", "success")
    assert a.merged_counts_by_resource(b) == {"db/1": {"success": 1}}
    assert len(a) == 1 and len(b) == 0
