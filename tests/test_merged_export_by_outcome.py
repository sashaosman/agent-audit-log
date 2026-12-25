from agent_audit_log import AuditEvent, AuditTrail, EventKind, load_jsonl


def log(trail, actor, action, outcome):
    trail.log(AuditEvent(EventKind.TOOL_CALL, actor, action, "db/1", outcome, "t1"))


def two_trails():
    a = AuditTrail()
    log(a, "agent-a", "read", "success")
    log(a, "agent-a", "write", "failed")
    b = AuditTrail()
    log(b, "agent-b", "publish", "failed")
    log(b, "agent-b", "read-back", "success")
    return a, b


def test_export_merged_filtered_by_outcome(tmp_path):
    a, b = two_trails()
    out = tmp_path / "failures.jsonl"
    assert a.export_merged_jsonl(b, str(out), outcome="failed") == 2
    rows = load_jsonl(str(out))
    assert [r["action"] for r in rows] == ["write", "publish"]
    assert all(r["outcome"] == "failed" for r in rows)


def test_export_merged_outcome_and_actor_compose(tmp_path):
    a, b = two_trails()
    out = tmp_path / "both.jsonl"
    assert a.export_merged_jsonl(b, str(out), actor="agent-b", outcome="failed") == 1
    rows = load_jsonl(str(out))
    assert [r["action"] for r in rows] == ["publish"]


def test_export_merged_unknown_outcome_writes_nothing(tmp_path):
    a, b = two_trails()
    out = tmp_path / "none.jsonl"
    assert a.export_merged_jsonl(b, str(out), outcome="partial") == 0
    assert load_jsonl(str(out)) == []
