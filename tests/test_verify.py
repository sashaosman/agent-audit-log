import json

from agent_audit_log import AuditEvent, AuditTrail, EventKind
from agent_audit_log.verify import verify_rows


def _rows(tmp_path):
    path = tmp_path / "audit.jsonl"
    trail = AuditTrail()
    for i in range(3):
        trail.log(
            AuditEvent(
                kind=EventKind.TOOL_CALL,
                actor="agent-1",
                action="read",
                resource=f"db.customers:{i}",
                trace_id="t-1",
            )
        )
    rows = []
    for record in trail._records:
        rows.append(json.loads(json.dumps(record.__dict__)))
    path.write_text("\n".join(json.dumps(r) for r in rows))
    return rows


def test_verify_intact_rows(tmp_path):
    ok, bad = verify_rows(_rows(tmp_path))
    assert ok and bad is None


def test_verify_detects_edit(tmp_path):
    rows = _rows(tmp_path)
    rows[1]["resource"] = "db.payroll:9"
    ok, bad = verify_rows(rows)
    assert not ok and bad == 1


def test_verify_detects_deletion(tmp_path):
    rows = _rows(tmp_path)
    del rows[1]
    ok, bad = verify_rows(rows)
    assert not ok and bad == 2
