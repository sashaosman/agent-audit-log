from agent_audit_log import AuditEvent, AuditTrail, EventKind
from agent_audit_log.otel import OtelSink


class FakeEmitter:
    """The OTel emit shape, captured instead of collected."""

    def __init__(self):
        self.calls = []

    def emit(self, **kwargs):
        self.calls.append(kwargs)


def trail_with(emitter):
    return AuditTrail(sink=OtelSink(emitter))


def test_records_are_emitted_with_the_full_body():
    emitter = FakeEmitter()
    trail = trail_with(emitter)
    trail.log(
        AuditEvent(EventKind.TOOL_CALL, "agent-a", "read", "db/1", "success", "t1")
    )
    assert len(emitter.calls) == 1
    body = emitter.calls[0]["body"]
    assert body["action"] == "read"
    assert body["record_hash"]  # the chain survives the trip
    assert emitter.calls[0]["severity_text"] == "INFO"
    assert emitter.calls[0]["severity_number"] == 9


def test_attributes_carry_the_filterable_fields():
    emitter = FakeEmitter()
    trail_with(emitter).log(
        AuditEvent(EventKind.TOOL_CALL, "agent-a", "read", "db/1", "success", "t1")
    )
    attrs = emitter.calls[0]["attributes"]
    assert attrs["actor"] == "agent-a"
    assert attrs["kind"] == "tool_call"
    assert attrs["trace_id"] == "t1"
    assert "detail" not in attrs  # nested payloads stay in the body


def test_failed_outcome_is_error_severity():
    emitter = FakeEmitter()
    trail_with(emitter).log(
        AuditEvent(EventKind.ERROR, "agent-a", "blow-up", "db/1", "failed", "t1")
    )
    assert emitter.calls[0]["severity_text"] == "ERROR"
    assert emitter.calls[0]["severity_number"] == 17
