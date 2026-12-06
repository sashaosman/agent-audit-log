from agent_audit_log import AuditEvent, AuditTrail, EventKind, load_jsonl, verify_rows


def make_trail() -> AuditTrail:
    trail = AuditTrail()
    trail.log(AuditEvent(kind=EventKind.TOOL_CALL, actor="agent-a", action="lookup", trace_id="t1"))
    trail.log(AuditEvent(kind=EventKind.MODEL_CALL, actor="agent-a", action="draft", trace_id="t1"))
    trail.log(AuditEvent(kind=EventKind.ERROR, actor="agent-b", action="send", outcome="failed", trace_id="t2"))
    return trail


def test_export_round_trips_through_load_and_verify(tmp_path):
    path = tmp_path / "out" / "trail.jsonl"
    written = make_trail().export_jsonl(str(path))
    assert written == 3
    rows = load_jsonl(str(path))
    assert [r["action"] for r in rows] == ["lookup", "draft", "send"]
    ok, bad = verify_rows(rows)
    assert ok and bad is None


def test_export_filtered_slice_keeps_original_chain(tmp_path):
    # exporting a query result writes those records as-is; the hashes still
    # point at the full trail, which is what an auditor would expect
    trail = make_trail()
    path = tmp_path / "errors.jsonl"
    written = trail.export_jsonl(str(path), records=trail.failures())
    assert written == 1
    rows = load_jsonl(str(path))
    assert rows[0]["kind"] == "error" and rows[0]["seq"] == 2


def test_export_empty_trail_writes_empty_file(tmp_path):
    path = tmp_path / "empty.jsonl"
    assert AuditTrail().export_jsonl(str(path)) == 0
    assert load_jsonl(str(path)) == []
