"""Structured audit events for AI agent systems."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class EventKind(str, Enum):
    TOOL_CALL = "tool_call"
    MODEL_CALL = "model_call"
    DECISION = "decision"
    DATA_ACCESS = "data_access"
    HANDOFF = "handoff"
    ERROR = "error"


@dataclass
class AuditEvent:
    kind: EventKind
    actor: str
    action: str
    resource: str = ""
    outcome: str = "success"
    trace_id: str = ""
    detail: dict = field(default_factory=dict)
