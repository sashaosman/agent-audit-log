from agent_audit_log import AuditEvent, AuditTrail, EventKind, load_jsonl


def log(trail, actor, detail, trace_id="t-1"):
    trail.log(AuditEvent(EventKind.TOOL_CALL, actor, "read", "db/1", "success", trace_id, detail))


def test_merged_by_detail_key_spans_both_trails():
    a = AuditTrail()
    log(a, "agent-a", {"region": "us"})
    log(a, "agent-a", {})
    b = AuditTrail()
    log(b, "agent-b", {"region": "eu", "model": "x"})
    merged = a.merged_by_detail_key(b, "region")
    assert [r.actor for r in merged] == ["agent-a", "agent-b"]
    assert a.merged_by_detail_key(b, "model")[0].actor == "agent-b"


def test_merged_by_detail_key_missing_key_is_empty():
    a = AuditTrail(); log(a, "agent-a", {"region": "us"})
    b = AuditTrail(); log(b, "agent-b", {})
    assert a.merged_by_detail_key(b, "nope") == []
    assert len(a) == 1 and len(b) == 1


def test_export_merged_jsonl_can_filter_by_detail_key(tmp_path):
    a = AuditTrail(); log(a, "agent-a", {"region": "us"}); log(a, "agent-a", {})
    b = AuditTrail(); log(b, "agent-b", {"region": "eu"})
    out = tmp_path / "detail.jsonl"
    assert a.export_merged_jsonl(b, str(out), detail_key="region") == 2
    assert [r["actor"] for r in load_jsonl(str(out))] == ["agent-a", "agent-b"]
