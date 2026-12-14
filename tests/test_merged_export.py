from agent_audit_log import AuditEvent, AuditTrail, EventKind, load_jsonl


def log(trail, actor, action):
    trail.log(
        AuditEvent(EventKind.TOOL_CALL, actor, action, "db/x", "success", "t1")
    )


def test_export_merged_jsonl_writes_both_trails_in_order(tmp_path):
    a = AuditTrail()
    log(a, "agent-a", "a1")
    b = AuditTrail()
    log(b, "agent-b", "b1")
    log(b, "agent-a", "b2")

    out = tmp_path / "merged.jsonl"
    assert a.export_merged_jsonl(b, str(out)) == 3
    rows = load_jsonl(str(out))
    assert [r["action"] for r in rows] == ["a1", "b1", "b2"]


def test_export_merged_jsonl_empty_trails(tmp_path):
    out = tmp_path / "empty.jsonl"
    assert AuditTrail().export_merged_jsonl(AuditTrail(), str(out)) == 0
    assert load_jsonl(str(out)) == []


def test_export_merged_jsonl_leaves_originals_alone(tmp_path):
    a = AuditTrail()
    log(a, "agent-a", "a1")
    b = AuditTrail()
    log(b, "agent-b", "b1")
    a.export_merged_jsonl(b, str(tmp_path / "m.jsonl"))
    assert len(a) == 1 and len(b) == 1
