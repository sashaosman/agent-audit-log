from agent_audit_log import AuditEvent, AuditTrail, EventKind, load_jsonl


def log(trail, actor, action):
    trail.log(
        AuditEvent(EventKind.TOOL_CALL, actor, action, "db/x", "success", "t1")
    )


def two_trails():
    a = AuditTrail()
    log(a, "agent-a", "a1")
    log(a, "agent-b", "a2")
    b = AuditTrail()
    log(b, "agent-b", "b1")
    log(b, "agent-a", "b2")
    return a, b


def test_export_merged_filtered_by_actor(tmp_path):
    a, b = two_trails()
    out = tmp_path / "one-actor.jsonl"
    assert a.export_merged_jsonl(b, str(out), actor="agent-a") == 2
    rows = load_jsonl(str(out))
    assert [r["action"] for r in rows] == ["a1", "b2"]
    assert all(r["actor"] == "agent-a" for r in rows)


def test_export_merged_unknown_actor_writes_nothing(tmp_path):
    a, b = two_trails()
    out = tmp_path / "none.jsonl"
    assert a.export_merged_jsonl(b, str(out), actor="nobody") == 0
    assert load_jsonl(str(out)) == []


def test_export_merged_without_actor_is_unchanged(tmp_path):
    a, b = two_trails()
    out = tmp_path / "all.jsonl"
    assert a.export_merged_jsonl(b, str(out)) == 4
    assert len(load_jsonl(str(out))) == 4
