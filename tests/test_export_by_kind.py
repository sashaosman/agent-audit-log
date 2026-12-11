from agent_audit_log import EventKind, load_jsonl

from test_export import make_trail


def test_export_only_tool_calls(tmp_path):
    path = tmp_path / "tools.jsonl"
    written = make_trail().export_jsonl(str(path), kind=EventKind.TOOL_CALL)
    assert written == 1
    rows = load_jsonl(str(path))
    assert rows[0]["action"] == "lookup"


def test_export_kind_accepts_a_plain_string(tmp_path):
    path = tmp_path / "errors.jsonl"
    written = make_trail().export_jsonl(str(path), kind="error")
    assert written == 1
    assert load_jsonl(str(path))[0]["kind"] == "error"


def test_export_kind_and_outcome_combine(tmp_path):
    # the error in make_trail is also the failed one, so both filters
    # together still find exactly it; asking for successful errors finds none
    trail = make_trail()
    path = tmp_path / "both.jsonl"
    assert trail.export_jsonl(str(path), kind="error", outcome="failed") == 1
    assert trail.export_jsonl(str(path), kind="error", outcome="success") == 0
