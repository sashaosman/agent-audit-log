from agent_audit_log import load_jsonl

from test_export import make_trail


def test_export_only_one_actor(tmp_path):
    path = tmp_path / "a.jsonl"
    written = make_trail().export_jsonl(str(path), actor="agent-a")
    assert written == 2
    rows = load_jsonl(str(path))
    assert [r["action"] for r in rows] == ["lookup", "draft"]
    assert all(r["actor"] == "agent-a" for r in rows)


def test_export_unknown_actor_writes_empty_file(tmp_path):
    path = tmp_path / "none.jsonl"
    assert make_trail().export_jsonl(str(path), actor="agent-c") == 0
    assert load_jsonl(str(path)) == []


def test_export_actor_and_kind_combine(tmp_path):
    # agent-b owns the only error in make_trail and agent-a has none, so
    # the two filters together separate the two actors cleanly
    trail = make_trail()
    path = tmp_path / "both.jsonl"
    assert trail.export_jsonl(str(path), actor="agent-b", kind="error") == 1
    assert trail.export_jsonl(str(path), actor="agent-a", kind="error") == 0


def test_export_actor_and_outcome_combine(tmp_path):
    trail = make_trail()
    path = tmp_path / "failed.jsonl"
    assert trail.export_jsonl(str(path), actor="agent-b", outcome="failed") == 1
    assert trail.export_jsonl(str(path), actor="agent-a", outcome="failed") == 0
