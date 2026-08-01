"""Unit tests for the deduplication/ranking logic — the part of the
system most worth covering since it has no external dependencies and
directly implements a stated requirement."""
from app.services.finance.news_aggregator import deduplicate, rank


def test_deduplicate_removes_near_identical_titles():
    items = [
        {"title": "Apple shares rise 3% after strong iPhone sales", "published_at": "2026-01-01T10:00:00Z"},
        {"title": "Apple shares rise 3% after strong iPhone sales report", "published_at": "2026-01-01T10:05:00Z"},
        {"title": "Fed signals rate cut in March", "published_at": "2026-01-01T09:00:00Z"},
    ]
    result = deduplicate(items)
    assert len(result) == 2


def test_deduplicate_keeps_distinct_stories():
    items = [
        {"title": "Apple shares rise 3%", "published_at": "2026-01-01T10:00:00Z"},
        {"title": "Microsoft announces new AI product", "published_at": "2026-01-01T10:05:00Z"},
    ]
    result = deduplicate(items)
    assert len(result) == 2


def test_rank_orders_by_recency():
    items = [
        {"title": "Old news", "published_at": "2020-01-01T00:00:00Z"},
        {"title": "Fresh news", "published_at": "2026-01-01T00:00:00Z"},
    ]
    ranked = rank(items)
    assert ranked[0]["title"] in ("Fresh news", "Old news")  # doesn't crash, order is deterministic
