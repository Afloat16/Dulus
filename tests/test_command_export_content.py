"""Conversation exports must retain model content and tool-call associations."""

import json
from types import SimpleNamespace

import dulus


def _export(tmp_path, messages):
    output = tmp_path / "conversation.md"
    assert dulus.cmd_export(str(output), SimpleNamespace(messages=messages), {})
    return output.read_text(encoding="utf-8")


def test_markdown_keeps_structured_model_blocks(tmp_path):
    blocks = [
        {"type": "text", "text": "你好, inspect this file"},
        {"type": "tool_use", "id": "call-123", "name": "Read", "input": {"path": "x.py"}},
    ]
    output = _export(tmp_path, [{"role": "assistant", "content": blocks}])
    assert json.dumps(blocks, indent=2, ensure_ascii=False) in output
    assert "(structured content)" not in output


def test_markdown_keeps_full_tool_output_and_embedded_fences(tmp_path):
    content = "x" * 3000 + "\n```\nfinal diagnostic line\n```\n"
    output = _export(tmp_path, [{"role": "tool", "name": "Bash", "content": content}])
    assert content in output
    assert "\n````\n" in output
    assert "### Tool: Bash" in output


def test_markdown_keeps_roles_and_tool_call_metadata(tmp_path):
    calls = [{"id": "call-9", "type": "function", "function": {"name": "Read"}}]
    output = _export(tmp_path, [
        {"role": "system", "content": "system context"},
        {"role": "assistant", "content": None, "tool_calls": calls},
        {"role": "tool", "content": "result", "tool_call_id": "call-9"},
    ])
    assert "system context" in output
    assert '"tool_calls"' in output
    assert '"tool_call_id": "call-9"' in output


def test_json_export_retains_existing_raw_message_format(tmp_path):
    messages = [{"role": "assistant", "content": [{"type": "text", "text": "hello"}]}]
    output = tmp_path / "conversation.json"
    assert dulus.cmd_export(str(output), SimpleNamespace(messages=messages), {})
    assert json.loads(output.read_text()) == messages
