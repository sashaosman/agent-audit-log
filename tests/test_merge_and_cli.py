import json

from agent_audit_log import AuditEvent, AuditTrail, EventKind
from agent_audit_log.verify import main


def trail_with(*actions):
    trail = AuditTrail()
    for action in actions:
        trail.log(AuditEvent(EventKind.TOOL_CALL, "agent", action, "db/x", "success", "t1"))
    return trail


def test_merged_records_interleaves_by_time_and_keeps_originals():
    a = trail_with("a1", "a2")
    b = trail_with("b1")
    merged = a.merged_records(b)
    assert len(merged) == 3
    stamps = [r.timestamp for r in merged]
    assert stamps == sorted(stamps)
    assert len(a) == 2 and len(b) == 1


def test_cli_ok_broken_and_missing(tmp_path, capsys):
    trail = trail_with("one", "two")
    path = tmp_path / "trail.jsonl"
    trail.export_jsonl(str(path))
    assert main([str(path)]) == 0
    assert "chain intact" in capsys.readouterr().out

    rows = [json.loads(line) for line in path.read_text().splitlines()]
    rows[1]["action"] = "tampered"
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    assert main([str(path)]) == 1

    assert main([str(tmp_path / "nope.jsonl")]) == 2
    assert main([]) == 2
