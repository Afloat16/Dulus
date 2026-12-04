"""Python grep fallback should emit overlapping context only once."""
from pathlib import Path

import tools


def test_adjacent_matches_share_context_without_duplicates(tmp_path: Path):
    target = tmp_path / "source.txt"
    target.write_text("before\nneedle one\nneedle two\nafter\n", encoding="utf-8")

    result = tools._grep_python_pure("needle", target, output_mode="content", context=1)

    assert result.splitlines() == [
        f"{target}:1-before", f"{target}:2:needle one",
        f"{target}:3:needle two", f"{target}:4-after",
    ]


def test_overlapping_windows_stay_ordered_and_keep_match_markers(tmp_path: Path):
    target = tmp_path / "source.txt"
    target.write_text("zero\nHIT one\nbridge\nhit two\nlast\n", encoding="utf-8")

    result = tools._grep_python_pure("hit", target, output_mode="content",
                                     case_insensitive=True, context=2)

    assert result.splitlines() == [
        f"{target}:1-zero", f"{target}:2:HIT one", f"{target}:3-bridge",
        f"{target}:4:hit two", f"{target}:5-last",
    ]


def test_disjoint_windows_do_not_include_the_gap(tmp_path: Path):
    target = tmp_path / "source.txt"
    target.write_text("hit\none\ngap\ngap\ntwo\nhit\n", encoding="utf-8")

    assert tools._grep_python_pure("hit", target, output_mode="content", context=1).splitlines() == [
        f"{target}:1:hit", f"{target}:2-one", f"{target}:5-two", f"{target}:6:hit",
    ]


def test_dense_matches_do_not_spend_the_output_limit_on_repeated_context(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    target = Path("dense.txt")
    target.write_text("needle\n" * 350, encoding="utf-8")

    result = tools._grep_python_pure("needle", target, output_mode="content", context=4)

    assert len(result.splitlines()) == 350
    assert result.endswith(f"{target}:350:needle")


def test_non_content_modes_count_matching_lines_and_emit_each_file_once(tmp_path: Path):
    target = tmp_path / "source.txt"
    target.write_text("hit hit\nhit\n", encoding="utf-8")

    assert tools._grep_python_pure("hit", target, output_mode="count", context=2) == f"{target}:2"
    assert tools._grep_python_pure("hit", target, context=2) == str(target)
