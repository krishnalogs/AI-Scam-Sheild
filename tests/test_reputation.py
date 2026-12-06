from unittest.mock import patch

from backend.reputation import _cache, check_url


def test_reputation_checks_are_off_by_default(monkeypatch):
    monkeypatch.delenv("ENABLE_REPUTATION", raising=False)
    with patch("backend.reputation._safe_browsing", side_effect=AssertionError("must not call")):
        assert check_url("https://example.com") == []


def test_enabled_reputation_results_are_cached(monkeypatch):
    monkeypatch.setenv("ENABLE_REPUTATION", "true")
    monkeypatch.setenv("GOOGLE_SAFE_BROWSING_API_KEY", "not-a-real-key")
    _cache.clear()
    finding = {"id": "test_reputation"}
    with patch("backend.reputation._safe_browsing", return_value=[finding]) as provider:
        assert check_url("https://example.com") == [finding]
        assert check_url("https://example.com") == [finding]

    provider.assert_called_once()
    _cache.clear()
