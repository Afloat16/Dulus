"""Shared query terms must retain weight in small memory collections."""
import pytest

from memory.vector_search import search_similar_memories


@pytest.mark.parametrize("matching_count", [1, 2, 5])
def test_query_shared_by_all_but_one_document_still_retrieves_memories(matching_count):
    memories = [(f"relevant-{i}", "carrots celery") for i in range(matching_count)]
    memories.append(("unrelated", "potato broccoli"))

    results = search_similar_memories("carrots", memories, top_k=len(memories))

    assert {identifier for identifier, score in results} == {
        f"relevant-{i}" for i in range(matching_count)
    }
    assert all(0 < score <= 1 for _, score in results)


def test_exact_single_memory_match_remains_normalized():
    results = search_similar_memories("carrots", [("match", "carrots")])
    assert results == [("match", pytest.approx(1.0))]


def test_unrelated_query_has_no_results():
    assert search_similar_memories("carrots", [("unrelated", "potato broccoli")]) == []
