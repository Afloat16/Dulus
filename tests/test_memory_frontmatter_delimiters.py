"""Only complete delimiter lines separate memory metadata from its body."""
import pytest

from memory.store import has_stacked_frontmatter, parse_frontmatter, strip_embedded_frontmatter


def test_inline_dashes_in_metadata_do_not_end_the_header():
    text = "---\nname: deploy\ndescription: build --- then restart\n---\nActual body\n"
    meta, body = parse_frontmatter(text)
    assert meta["description"] == "build --- then restart"
    assert body == "Actual body"
    assert not has_stacked_frontmatter(text)


def test_stacked_crlf_headers_are_detected_and_peeled():
    text = "---\r\nname: original\r\n---\r\n---\r\nname: duplicate\r\ntype: user\r\n---\r\nBody"
    meta, body = parse_frontmatter(text)
    assert meta == {"name": "original", "type": "user"}
    assert body == "Body"
    assert has_stacked_frontmatter(text)


@pytest.mark.parametrize("opening", ["----", "--- not metadata"])
def test_markdown_with_dash_prefix_is_preserved(opening):
    text = f"{opening}\nname: example\n---\nBody\n"
    assert parse_frontmatter(text) == ({}, text)
    assert strip_embedded_frontmatter(text) == text
    assert not has_stacked_frontmatter(text)


def test_body_thematic_break_does_not_count_as_stacked_metadata():
    text = "---\nname: example\n---\n---\n## Body\n"
    assert not has_stacked_frontmatter(text)
    assert parse_frontmatter(text) == ({"name": "example"}, "---\n## Body")


def test_header_can_close_at_end_of_file():
    assert parse_frontmatter("---\nname: example\n---") == ({"name": "example"}, "")
