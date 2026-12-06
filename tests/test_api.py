import asyncio
import threading

import httpx
import pytest

from backend import app as api


async def _send(method: str, path: str, **kwargs):
    transport = httpx.ASGITransport(app=api.app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, path, **kwargs)


def _request(method: str, path: str, **kwargs):
    return asyncio.run(_send(method, path, **kwargs))


def test_health_and_frontend_are_served_locally():
    health = _request("GET", "/health")
    page = _request("GET", "/")

    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert page.status_code == 200
    assert "ScamShield" in page.text


def test_analyze_returns_explainable_rule_result_without_model():
    response = _request(
        "POST",
        "/analyze",
        json={
            "text": "Urgent: send your OTP at https://example.com/verify",
            "source": "sms",
            "lang": "en",
            "use_llm": False,
        },
    )
    result = response.json()

    assert response.status_code == 200
    assert 0 <= result["score"] <= 99
    assert result["verdict"]
    assert result["findings"]
    assert result["findings"][0]["evidence"]
    assert result["highlights"]
    assert result["llm"] is None
    assert result["llm_status"] == "disabled"
    assert result["source"] == "sms"


def test_health_remains_responsive_during_analysis(monkeypatch):
    analysis_started = threading.Event()
    release_analysis = threading.Event()

    def slow_assessment(*_args):
        analysis_started.set()
        release_analysis.wait(timeout=2)
        return {"status": "complete"}

    monkeypatch.setattr(api, "assess_message", slow_assessment)

    async def scenario():
        transport = httpx.ASGITransport(app=api.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            release_timer = threading.Timer(0.5, release_analysis.set)
            release_timer.start()
            analysis = asyncio.create_task(client.post("/analyze", json={"text": "test", "use_llm": False}))
            try:
                assert await asyncio.to_thread(analysis_started.wait, timeout=1)
                health = await client.get("/health")
                responsive_before_release = not release_analysis.is_set()
                release_analysis.set()
                result = await analysis
            finally:
                release_analysis.set()
                release_timer.cancel()
            return health, result, responsive_before_release

    health, result, responsive_before_release = asyncio.run(scenario())

    assert health.status_code == 200
    assert result.status_code == 200
    assert responsive_before_release


def test_test_sample_image_routes_are_restricted():
    served = _request("GET", "/test-samples/bank_phish.jpg")
    unknown = _request("GET", "/test-samples/unknown.jpg")

    assert served.status_code == 200
    assert served.headers["content-type"].startswith("image/")
    assert unknown.status_code == 404
    assert unknown.json()["error"] is not None


def test_unavailable_model_is_explicitly_reported_as_rules_only(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setattr(api, "analyze_with_llm", lambda *_args: None)

    result = api.assess_message("A sample message", "web", "en", True)

    assert result["llm"] is None
    assert result["llm_status"] == "unavailable"


def test_validation_errors_are_structured_and_do_not_echo_submitted_text():
    response = _request(
        "POST",
        "/analyze",
        json={"text": "secret message", "source": "unknown", "lang": "en", "use_llm": False},
    )

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "invalid_request"
    assert "message" in error
    assert "secret message" not in response.text


def test_image_analysis_uses_local_ocr(monkeypatch):
    monkeypatch.setattr(api, "extract_text", lambda _image, _lang: "Your account is blocked.")
    response = _request(
        "POST",
        "/analyze-image",
        files={"file": ("message.png", b"local-image", "image/png")},
        data={"lang": "en", "use_llm": "false"},
    )

    assert response.status_code == 200
    assert response.json()["source"] == "screenshot"
    assert response.json()["extracted_text"] == "Your account is blocked."
    assert response.json()["findings"]


def test_extract_image_returns_text_without_creating_a_report(monkeypatch):
    monkeypatch.setattr(api, "extract_text", lambda _image, _lang: "Text from screenshot")

    def unexpected_analysis(*_args):
        raise AssertionError("Text extraction must not run scam analysis.")

    monkeypatch.setattr(api, "assess_message", unexpected_analysis)
    response = _request(
        "POST",
        "/extract-image",
        files={"file": ("message.png", b"local-image", "image/png")},
        data={"lang": "en"},
    )

    assert response.status_code == 200
    assert response.json() == {"extracted_text": "Text from screenshot"}


def test_image_upload_rejects_unsupported_media_type():
    response = _request(
        "POST",
        "/analyze-image",
        files={"file": ("message.txt", b"not an image", "text/plain")},
        data={"lang": "en"},
    )

    assert response.status_code == 415
    assert response.json()["error"]["code"] == "request_error"


def test_image_analysis_rejects_oversized_extracted_text(monkeypatch):
    monkeypatch.setattr(api, "extract_text", lambda _image, _lang: "x" * (api.MAX_TEXT_LENGTH + 1))
    response = _request(
        "POST",
        "/analyze-image",
        files={"file": ("message.png", b"local-image", "image/png")},
        data={"lang": "en", "use_llm": "false"},
    )

    assert response.status_code == 413
    assert "15,000 character limit" in response.json()["error"]["message"]


def test_rate_limit_returns_a_structured_response(monkeypatch):
    api._rate_state.clear()
    monkeypatch.setattr(api, "RATE_LIMIT", 1)
    first = _request("POST", "/analyze", json={"text": "hello", "use_llm": False})
    second = _request("POST", "/analyze", json={"text": "hello", "use_llm": False})

    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "rate_limited"

