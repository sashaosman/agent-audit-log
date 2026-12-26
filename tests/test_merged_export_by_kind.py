from agent_audit_log import AuditEvent, AuditTrail, EventKind, load_jsonl


def log(trail, actor, kind, action):
    trail.log(AuditEvent(kind, actor, action, "db/1", "success", "t1"))


def two_trails():
    a = AuditTrail()
    log(a, "agent-a", EventKind.TOOL_CALL, "read")
    log(a, "agent-a", EventKind.ERROR, "blow-up")
    b = AuditTrail()
    log(b, "agent-b", EventKind.TOOL_CALL, "publish")
    log(b, "agent-b", EventKind.DECISION, "approve")
    return a, b


def test_export_merged_filtered_by_kind(tmp_path):
    a, b = two_trails()
    out = tmp_path / "tools.jsonl"
    assert a.export_merged_jsonl(b, str(out), kind=EventKind.TOOL_CALL) == 2
    rows = load_jsonl(str(out))
    assert [r["action"] for r in rows] == ["read", "publish"]
    assert all(r["kind"] == "tool_call" for r in rows)


def test_export_merged_kind_accepts_the_plain_string(tmp_path):
    a, b = two_trails()
    out = tmp_path / "errors.jsonl"
    assert a.export_merged_jsonl(b, str(out), kind="error") == 1
    rows = load_jsonl(str(out))
    assert [r["action"] for r in rows] == ["blow-up"]


def test_export_merged_kind_and_actor_compose(tmp_path):
    a, b = two_trails()
    out = tmp_path / "both.jsonl"
    assert (
        a.export_merged_jsonl(b, str(out), actor="agent-b", kind=EventKind.TOOL_CALL)
        == 1
    )
    rows = load_jsonl(str(out))
    assert [r["action"] for r in rows] == ["publish"]


def test_export_merged_unknown_kind_writes_nothing(tmp_path):
    a, b = two_trails()
    out = tmp_path / "none.jsonl"
    assert a.export_merged_jsonl(b, str(out), kind="no_such_kind") == 0
    assert load_jsonl(str(out)) == []
