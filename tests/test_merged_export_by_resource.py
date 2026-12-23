from agent_audit_log import AuditEvent, AuditTrail, EventKind, load_jsonl


def log(trail, actor, action, resource):
    trail.log(
        AuditEvent(EventKind.TOOL_CALL, actor, action, resource, "success", "t1")
    )


def two_trails():
    a = AuditTrail()
    log(a, "agent-a", "a1", "db/x")
    log(a, "agent-b", "a2", "db/y")
    b = AuditTrail()
    log(b, "agent-b", "b1", "db/x")
    log(b, "agent-a", "b2", "db/z")
    return a, b


def test_export_merged_filtered_by_resource(tmp_path):
    a, b = two_trails()
    out = tmp_path / "one-resource.jsonl"
    assert a.export_merged_jsonl(b, str(out), resource="db/x") == 2
    rows = load_jsonl(str(out))
    assert [r["action"] for r in rows] == ["a1", "b1"]
    assert all(r["resource"] == "db/x" for r in rows)


def test_export_merged_resource_and_actor_compose(tmp_path):
    a, b = two_trails()
    out = tmp_path / "both.jsonl"
    assert a.export_merged_jsonl(b, str(out), actor="agent-b", resource="db/x") == 1
    rows = load_jsonl(str(out))
    assert [r["action"] for r in rows] == ["b1"]


def test_export_merged_unknown_resource_writes_nothing(tmp_path):
    a, b = two_trails()
    out = tmp_path / "none.jsonl"
    assert a.export_merged_jsonl(b, str(out), resource="db/nope") == 0
    assert load_jsonl(str(out)) == []
