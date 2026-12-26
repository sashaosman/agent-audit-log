# Agent Audit Log

Tamper evident audit trails for AI agent systems.

When an agent takes an action in production, someone eventually asks three
questions: what happened, who authorized it, and can you prove the record
was not edited afterwards. Most agent frameworks answer the first question
with a log line and cannot answer the third at all.

This library keeps a hash chained trail. Every record links to the hash of
the record before it, so editing or deleting anything in the middle breaks
verification for the whole chain after it. The trail is the evidence, not a
summary of the evidence.

## Features

- Structured events for tool calls, model calls, decisions, data access,
  handoffs, and errors
- Hash chained records with one call verification
- Trace based queries, so one agent run reads as one story, plus queries
  by actor, by resource, and by event kind (`by_kind` takes the enum or
  its string value)
- Offline verification of exported trails with `verify_rows`, which names
  the first record where the chain breaks
- JSON Lines sink that drops into any existing log pipeline, plus
  `export_jsonl` to write a trail (or a filtered slice of it, say just the
  failures, just one kind of record, or just one actor's records) back out
  to a file that `verify_rows` can check later
- Memory sink for tests

## Quick start

```python
from agent_audit_log import AuditEvent, AuditTrail, EventKind, JsonlSink

trail = AuditTrail(sink=JsonlSink("audit.jsonl"))
trail.log(AuditEvent(
    kind=EventKind.TOOL_CALL,
    actor="support-agent",
    action="lookup_customer",
    resource="db/customers/123",
    trace_id="run-42",
))

assert trail.verify()
print(trail.by_trace("run-42"))
```

## Integrations

**OpenTelemetry** (https://github.com/open-telemetry/opentelemetry-python,
Apache License 2.0). `agent_audit_log.otel.OtelSink` is a sink like
the JSONL one, except each record is handed to an emitter in the
shape of the OpenTelemetry Logs API `emit` call: the full record,
hashes included, as the body, the flat fields as attributes, and a
severity that follows the outcome (failed is ERROR, the rest INFO).
The emitter is duck typed, so a real OTel logger and a test fake
both fit, and nothing here imports OpenTelemetry; install the
`otel` extra (`pip install agent-audit-log[otel]`) for the real
API types. No OpenTelemetry code is copied or vendored here.

## Why hash chaining

Compliance reviews in regulated industries do not accept "the logs say so"
when the team being reviewed also controls the logs. A chain makes silent
edits detectable without needing a separate trusted system on day one. It is
a small mechanism that changes the conversation with auditors completely.

## Tests

```bash
pip install -e . && pytest
```

## License

MIT
