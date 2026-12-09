from datetime import datetime, timezone

from agent_audit_log import AuditEvent, AuditTrail, EventKind, load_jsonl


def make_trail() -> AuditTrail:
    trail = AuditTrail()
    for action in ("first", "second", "third"):
        trail.log(AuditEvent(kind=EventKind.TOOL_CALL, actor="agent-a", action=action))
    # pin the timestamps so the boundaries are exact, not timing luck
    stamps = [
        "2026-12-09T14:00:00+00:00",
        "2026-12-09T14:30:00+00:00",
        "2026-12-09T15:00:00+00:00",
    ]
    for record, stamp in zip(trail._records, stamps):
        record.timestamp = stamp
    return trail


def test_between_is_inclusive_on_both_ends():
    rows = make_trail().between("2026-12-09T14:00:00+00:00", "2026-12-09T15:00:00+00:00")
    assert [r.action for r in rows] == ["first", "second", "third"]


def test_between_accepts_datetimes_and_excludes_outside():
    rows = make_trail().between(
        datetime(2026, 12, 9, 14, 15, tzinfo=timezone.utc),
        datetime(2026, 12, 9, 14, 45, tzinfo=timezone.utc),
    )
    assert [r.action for r in rows] == ["second"]


def test_export_by_outcome_round_trips(tmp_path):
    trail = AuditTrail()
    trail.log(AuditEvent(kind=EventKind.TOOL_CALL, actor="a", action="ok"))
    trail.log(AuditEvent(kind=EventKind.ERROR, actor="a", action="boom", outcome="failed"))
    path = tmp_path / "failed.jsonl"
    assert trail.export_jsonl(str(path), outcome="failed") == 1
    rows = load_jsonl(str(path))
    assert rows[0]["action"] == "boom" and rows[0]["outcome"] == "failed"
