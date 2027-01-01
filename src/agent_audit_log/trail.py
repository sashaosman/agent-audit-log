"""The audit trail itself: hash chained, queryable, exportable.

Each record links to the hash of the one before it. Editing or deleting a
record in the middle breaks verification for everything after it, which is
the property that makes an audit trail evidence rather than decoration.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from .events import AuditEvent, EventKind
from .sinks import JsonlSink, Sink


@dataclass
class StoredRecord:
    seq: int
    timestamp: str
    kind: str
    actor: str
    action: str
    resource: str
    outcome: str
    trace_id: str
    detail: dict
    prev_hash: str
    record_hash: str


def _as_utc(value):
    from datetime import datetime, timezone

    if isinstance(value, str):
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value


def _hash(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()

def _write_jsonl(path: str, rows) -> int:
    """Write records as JSONL rows, the shape load_jsonl reads back.

    export_jsonl and export_merged_jsonl both end here; the file
    format stays in one place so the two exports cannot drift apart.
    Returns how many records were written.
    """
    from pathlib import Path

    rows = list(rows)
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as fh:
        for record in rows:
            fh.write(json.dumps(asdict(record), sort_keys=True) + "\n")
    return len(rows)


class AuditTrail:
    def __init__(self, sink: Sink | None = None) -> None:
        self.sink = sink
        self._records: list[StoredRecord] = []

    def log(self, event: AuditEvent) -> StoredRecord:
        prev_hash = self._records[-1].record_hash if self._records else "GENESIS"
        payload = {
            "seq": len(self._records),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "kind": event.kind.value,
            "actor": event.actor,
            "action": event.action,
            "resource": event.resource,
            "outcome": event.outcome,
            "trace_id": event.trace_id,
            "detail": event.detail,
            "prev_hash": prev_hash,
        }
        record = StoredRecord(**payload, record_hash=_hash(payload))
        self._records.append(record)
        if self.sink is not None:
            self.sink.write(asdict(record))
        return record

    def verify(self) -> bool:
        prev = "GENESIS"
        for record in self._records:
            if record.prev_hash != prev:
                return False
            payload = asdict(record)
            expected = payload.pop("record_hash")
            if _hash(payload) != expected:
                return False
            prev = record.record_hash
        return True

    def by_trace(self, trace_id: str) -> list[StoredRecord]:
        return [r for r in self._records if r.trace_id == trace_id]

    def by_actor(self, actor: str) -> list[StoredRecord]:
        return [r for r in self._records if r.actor == actor]

    def by_kind(self, kind: EventKind | str) -> list[StoredRecord]:
        # accept the enum or its plain string value; audit exports and
        # ad hoc scripts tend to have the string
        value = kind.value if isinstance(kind, EventKind) else kind
        return [r for r in self._records if r.kind == value]

    def by_resource(self, resource: str) -> list[StoredRecord]:
        """Everything that touched one resource, whichever agent did it.

        The resource side of by_actor: when a customer record looks
        wrong, the question is who and what touched it, in order.
        """
        return [r for r in self._records if r.resource == resource]

    def failures(self) -> list[StoredRecord]:
        return [r for r in self._records if r.outcome != "success"]

    def between(self, start, end) -> list[StoredRecord]:
        """Records at or between two timestamps, inclusive on both ends.

        Incident reviews start from a clock, not a trace id. Accepts
        datetimes or ISO strings; naive datetimes are read as UTC, which
        matches how the timestamps are stored.
        """
        lo = _as_utc(start)
        hi = _as_utc(end)
        return [r for r in self._records if lo <= _as_utc(r.timestamp) <= hi]

    def export_jsonl(
        self,
        path: str,
        records: list[StoredRecord] | None = None,
        outcome: str | None = None,
        kind: EventKind | str | None = None,
        actor: str | None = None,
    ) -> int:
        # write the trail (or a filtered slice of it) back out as JSONL, in
        # the same shape JsonlSink produces, so load_jsonl and verify_rows
        # can read it straight back. returns how many records were written.
        # outcome="failed" is the common ask (give me the failures), so it
        # should not need a hand built slice first. kind works the same
        # way: hand someone just the tool calls, or just the errors. actor
        # completes the set: hand someone just one agent's slice, which is
        # the cut a per agent review actually asks for.
        rows = self._records if records is None else records
        if outcome is not None:
            rows = [r for r in rows if r.outcome == outcome]
        if kind is not None:
            wanted = kind.value if isinstance(kind, EventKind) else kind
            rows = [r for r in rows if r.kind == wanted]
        if actor is not None:
            rows = [r for r in rows if r.actor == actor]
        return _write_jsonl(path, rows)

    def counts(self) -> dict:
        """Record counts by kind and by outcome.

        The first cut in any review: what kind of work is this agent
        doing, and how much of it is failing. Sorted keys, same reason
        as everywhere else here, summaries should diff cleanly.
        """
        by_kind: dict[str, int] = {}
        by_outcome: dict[str, int] = {}
        for record in self._records:
            by_kind[record.kind] = by_kind.get(record.kind, 0) + 1
            by_outcome[record.outcome] = by_outcome.get(record.outcome, 0) + 1
        return {
            "total": len(self._records),
            "by_kind": dict(sorted(by_kind.items())),
            "by_outcome": dict(sorted(by_outcome.items())),
        }

    def counts_by_actor(self) -> dict:
        """Outcome counts split out per actor.

        counts() gives the shape of the whole trail. This says who
        produced it: one actor failing half its calls looks very
        different from every actor failing once, and the totals alone
        cannot tell those apart. Sorted at both levels so two runs
        diff cleanly.
        """
        per_actor: dict[str, dict[str, int]] = {}
        for record in self._records:
            bucket = per_actor.setdefault(record.actor, {})
            bucket[record.outcome] = bucket.get(record.outcome, 0) + 1
        return {
            actor: dict(sorted(outcomes.items()))
            for actor, outcomes in sorted(per_actor.items())
        }

    def merged_counts_by_outcome(self, other: "AuditTrail") -> dict:
        """Outcome counts for the merged timeline of two trails.

        counts() does this for one trail. An incident review works
        off the merged view, so it needs the same first cut there:
        how much of the combined timeline failed, across both
        services. Sorted keys, like counts(), so summaries diff
        cleanly. Neither trail is changed.
        """
        counts: dict[str, int] = {}
        for record in self.merged_records(other):
            counts[record.outcome] = counts.get(record.outcome, 0) + 1
        return dict(sorted(counts.items()))

    def merged_counts_by_kind(self, other: "AuditTrail") -> dict:
        """Kind counts for the merged timeline of two trails.

        merged_counts_by_outcome does the outcome cut; this is the
        other half of counts() for the merged view: what kind of
        work ran across both services during an incident. Sorted
        keys, like counts(), so summaries diff cleanly. Neither
        trail is changed.
        """
        counts: dict[str, int] = {}
        for record in self.merged_records(other):
            counts[record.kind] = counts.get(record.kind, 0) + 1
        return dict(sorted(counts.items()))

    def merged_counts_by_actor(self, other: "AuditTrail") -> dict:
        """Outcome counts per actor for the merged timeline.

        counts_by_actor does this for one trail. An incident review
        works off the merged view, so it needs the same cut there:
        which actor produced the failures, across both services.
        Sorted at both levels, like counts_by_actor, so summaries
        diff cleanly. Neither trail is changed.
        """
        per_actor: dict[str, dict[str, int]] = {}
        for record in self.merged_records(other):
            bucket = per_actor.setdefault(record.actor, {})
            bucket[record.outcome] = bucket.get(record.outcome, 0) + 1
        return {
            actor: dict(sorted(outcomes.items()))
            for actor, outcomes in sorted(per_actor.items())
        }

    def merged_counts_by_resource(self, other: "AuditTrail") -> dict:
        """Outcome counts per resource for the merged timeline.

        counts_by_actor splits the merged view by who. This is the
        same idea by what got touched: during an incident, one
        resource drawing most of the failures across both services
        is the lead, and the per trail totals cannot show it.
        Sorted at both levels, like merged_counts_by_actor, so
        summaries diff cleanly. Neither trail is changed.
        """
        per_resource: dict[str, dict[str, int]] = {}
        for record in self.merged_records(other):
            bucket = per_resource.setdefault(record.resource, {})
            bucket[record.outcome] = bucket.get(record.outcome, 0) + 1
        return {
            resource: dict(sorted(outcomes.items()))
            for resource, outcomes in sorted(per_resource.items())
        }

    @classmethod
    def from_jsonl(cls, path: str) -> "AuditTrail":
        """Rebuild a trail from an exported JSONL file.

        The rows already carry their hashes, so this does not re-log
        them (that would rewrite history with new timestamps). It loads
        them as stored and verifies the chain before handing the trail
        back; a file that does not verify raises ValueError.
        """
        trail = cls()
        trail._records = [StoredRecord(**row) for row in load_jsonl(path)]
        if not trail.verify():
            raise ValueError("jsonl trail failed hash chain verification")
        return trail

    def merged_records(self, other: "AuditTrail") -> list[StoredRecord]:
        """Both trails' records in timestamp order, for reading.

        Two services writing separate trails is normal; an incident
        review still needs one timeline. This is a reading view only:
        the two chains stay separate, so verify each trail on its own
        before merging, and do not treat the merged list as a chain.
        Neither trail is changed.
        """
        return sorted(
            [*self._records, *other._records],
            key=lambda r: (_as_utc(r.timestamp), r.seq),
        )

    def _merged_filtered(
        self, other: "AuditTrail", field: str, value: str
    ) -> list[StoredRecord]:
        """Merged timeline filtered to one value of one field.

        Every merged_by_* below is this: merge first, so the
        ordering rule stays in merged_records, then keep the rows
        whose field matches. Filtering after the merge is the
        invariant each of those methods used to restate.
        """
        return [r for r in self.merged_records(other) if getattr(r, field) == value]

    def merged_by_actor(
        self, other: "AuditTrail", actor: str
    ) -> list[StoredRecord]:
        """Merged timeline for just one actor, across both trails.

        merged_records gives the whole incident timeline, but the
        follow up question is usually narrower: what did this one
        agent do, in order, across both services. Filtering after the
        merge keeps the ordering rule in one place.
        """
        return self._merged_filtered(other, "actor", actor)

    def merged_by_kind(
        self, other: "AuditTrail", kind: EventKind | str
    ) -> list[StoredRecord]:
        """Merged timeline for just one kind of event, across both trails.

        merged_by_actor cuts the merged view by who. This is the
        same cut by what: during an incident you often want only the
        tool calls, or only the errors, from both services at once.
        Accepts the enum or its string value, like by_kind. Filtering
        after the merge keeps the ordering rule in one place.
        """
        wanted = kind.value if isinstance(kind, EventKind) else kind
        return self._merged_filtered(other, "kind", wanted)

    def merged_by_outcome(
        self, other: "AuditTrail", outcome: str
    ) -> list[StoredRecord]:
        """Merged timeline for just one outcome, across both trails.

        failures() does this for one trail. An incident spans two
        services, so the same question, what failed and in what order,
        needs the merged view. Filtering after the merge keeps the
        ordering rule in one place.
        """
        return self._merged_filtered(other, "outcome", outcome)

    def merged_by_trace(
        self, other: "AuditTrail", trace_id: str
    ) -> list[StoredRecord]:
        """Merged timeline for just one trace, across both trails.

        by_trace does this inside one trail, and a trace is exactly
        the thing that crosses services: one request, two trails,
        and the review wants its steps in order without the rest of
        the traffic in between. Filtering after the merge keeps the
        ordering rule in one place.
        """
        return self._merged_filtered(other, "trace_id", trace_id)

    def merged_by_action(
        self, other: "AuditTrail", action: str
    ) -> list[StoredRecord]:
        """Merged timeline for just one action, across both trails.

        The other merged cuts answer who, what kind, and which
        record. Action is the verb: every read, or every publish,
        whichever service ran it, in timestamp order. Filtering
        after the merge keeps the ordering rule in one place.
        """
        return self._merged_filtered(other, "action", action)

    def merged_by_resource(
        self, other: "AuditTrail", resource: str
    ) -> list[StoredRecord]:
        """Merged timeline for just one resource, across both trails.

        by_resource answers this for one trail; an incident usually
        spans two services, so the same question needs the merged
        view. Everything that touched the record, whoever did it, in
        timestamp order. Filtering after the merge keeps the ordering
        rule in one place.
        """
        return self._merged_filtered(other, "resource", resource)

    def merged_by_detail_key(
        self, other: "AuditTrail", key: str
    ) -> list[StoredRecord]:
        """Merged timeline for records carrying one detail key.

        The structured cuts cover the fixed fields. The detail dict
        is where callers stash the extra context (a model name, a
        token count, a region), and an incident question often starts
        there: show me every step that recorded a region, across both
        services. Presence is the cut, not the value, because the
        value varies per step. Filtering after the merge keeps the
        ordering rule in one place.
        """
        return [r for r in self.merged_records(other) if key in (r.detail or {})]

    def merged_by_detail_value(
        self, other: "AuditTrail", key: str, value
    ) -> list[StoredRecord]:
        """Merged timeline for records where one detail key holds a value.

        merged_by_detail_key answers who recorded a region at all;
        the follow-up is usually narrower: which steps ran in the eu.
        Same merged ordering, originals unchanged. Values compare
        as stored, so a count stays a count and a name stays a name.
        """
        return [
            r
            for r in self.merged_records(other)
            if (r.detail or {}).get(key) == value and key in (r.detail or {})
        ]

    def export_merged_jsonl(
        self,
        other: "AuditTrail",
        path: str,
        actor: str | None = None,
        resource: str | None = None,
        outcome: str | None = None,
        kind: EventKind | str | None = None,
        trace_id: str | None = None,
        action: str | None = None,
        detail_key: str | None = None,
        detail_value=None,
    ) -> int:
        """Write the merged view of two trails out as one JSONL file.

        merged_records is handy in memory, but an incident review
        usually wants a file to hand around. Same rows, same order,
        same shape as export_jsonl, so load_jsonl reads it back. The
        two chains still verify separately; this file is a timeline,
        not a new chain. Returns how many records were written.

        Pass actor to hand someone just one agent's slice of the
        merged timeline, which is the cut a per agent review of an
        incident actually asks for; it filters the merged rows, so
        the ordering rule stays in merged_records. Pass resource for
        the same idea by record instead: everything that touched one
        resource across both services. Pass outcome for the failures
        cut, which is the file an incident review usually opens
        first. Pass kind for the kind cut export_jsonl already had:
        hand someone just the tool calls, or just the errors, from
        both services at once; it takes the enum or its string value,
        like by_kind. The filters compose.
        """
        rows = self.merged_records(other)
        if actor is not None:
            rows = [r for r in rows if r.actor == actor]
        if resource is not None:
            rows = [r for r in rows if r.resource == resource]
        if outcome is not None:
            rows = [r for r in rows if r.outcome == outcome]
        if kind is not None:
            wanted = kind.value if isinstance(kind, EventKind) else kind
            rows = [r for r in rows if r.kind == wanted]
        if trace_id is not None:
            rows = [r for r in rows if r.trace_id == trace_id]
        if action is not None:
            rows = [r for r in rows if r.action == action]
        if detail_key is not None:
            rows = [r for r in rows if detail_key in (r.detail or {})]
        if detail_value is not None:
            # narrows the detail_key cut to one value; on its own it
            # has no key to look up, so it changes nothing
            if detail_key is not None:
                rows = [r for r in rows if (r.detail or {}).get(detail_key) == detail_value]
        return _write_jsonl(path, rows)

    def __len__(self) -> int:
        return len(self._records)


def load_jsonl(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


__all__ = ["AuditTrail", "StoredRecord", "load_jsonl", "JsonlSink"]
