"""OpenTelemetry sink: audit records out as OTel log records.

OpenTelemetry (https://github.com/open-telemetry/opentelemetry-python,
Apache License 2.0) is where log pipelines in most stacks already
land. This sink turns each stored record into the keyword shape the
OTel Logs API ``emit`` call takes (body, attributes, severity) and
hands it to an emitter you supply, so the trail can feed the same
collector as the rest of the system instead of living in a side file.

The emitter is duck typed on purpose: anything with
``emit(body=..., attributes=..., severity_text=..., severity_number=...)``
works, which is the shape of an OTel ``Logger`` once you bind the
record fields, and a two line fake in tests. Nothing here imports
OpenTelemetry; install the ``otel`` extra and pass a real logger's
emit (wrapped to bind its instrumentation scope) when you wire it
for real. No OpenTelemetry code is copied or vendored here.

Severity follows the OTel severity numbering: a failed outcome is
ERROR (17), everything else is INFO (9). The full record rides in
the body, hashes included, so the chain can still be verified from
the exported side; the flat scalar fields also go in attributes,
where a collector can filter on them.
"""

from __future__ import annotations

_INFO = ("INFO", 9)
_ERROR = ("ERROR", 17)

_ATTRIBUTE_FIELDS = (
    "seq",
    "kind",
    "actor",
    "action",
    "resource",
    "outcome",
    "trace_id",
    "record_hash",
)


class OtelSink:
    """Sink protocol: write(record dict) -> emitter.emit(...)."""

    def __init__(self, emitter) -> None:
        self._emitter = emitter

    def write(self, record: dict) -> None:
        severity_text, severity_number = (
            _ERROR if record.get("outcome") == "failed" else _INFO
        )
        self._emitter.emit(
            body=record,
            attributes={k: record[k] for k in _ATTRIBUTE_FIELDS if k in record},
            severity_text=severity_text,
            severity_number=severity_number,
        )
