import asyncio
import threading

import httpx
import pytest

from app.services import model_client


def test_generate_uses_gradio_api_and_formats_context(monkeypatch):
    main_thread = threading.get_ident()
    calls = {}

    class FakeClient:
        def __init__(self, space_id, **kwargs):
            calls["space_id"] = space_id
            calls["client_options"] = kwargs

        def predict(self, **kwargs):
            calls["predict_thread"] = threading.get_ident()
            calls["prediction"] = kwargs
            return {"answer": "  Contact us at info@example.com.  "}

    monkeypatch.setattr(model_client, "Client", FakeClient)
    monkeypatch.setattr(model_client, "HF_SPACE_ID", "karthikeyan270/nybbbot")
    monkeypatch.setattr(model_client, "HF_SPACE_TOKEN", "")
    monkeypatch.setattr(model_client, "HF_REQUEST_TIMEOUT_SECONDS", 17)

    answer = asyncio.run(
        model_client.generate_grounded_answer(
            "How can I contact the company?",
            [
                {
                    "chunk": {
                        "page_title": "Contact",
                        "page_url": "https://nybinfotech.com/contact",
                        "text": "Email info@example.com.",
                    }
                }
            ],
            [{"role": "user", "content": "Tell me about the company."}],
        )
    )

    assert answer == "Contact us at info@example.com."
    assert calls["space_id"] == "karthikeyan270/nybbbot"
    assert calls["client_options"] == {
        "hf_token": None,
        "verbose": False,
        "httpx_kwargs": {"timeout": 17},
    }
    assert calls["prediction"]["question"] == "How can I contact the company?"
    assert calls["prediction"]["api_name"] == "/generate_answer"
    assert "Contact (https://nybinfotech.com/contact)" in calls["prediction"]["context"]
    assert "Email info@example.com." in calls["prediction"]["context"]
    assert "user: Tell me about the company." in calls["prediction"]["context"]
    assert calls["predict_thread"] != main_thread


def test_generate_passes_explicit_empty_context(monkeypatch):
    calls = {}

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def predict(self, **kwargs):
            calls.update(kwargs)
            return "Not enough context."

    monkeypatch.setattr(model_client, "Client", FakeClient)

    answer = asyncio.run(model_client.generate_grounded_answer("Question?", [], []))

    assert answer == "Not enough context."
    assert calls["context"] == (
        "Retrieved website context:\nNo relevant website context was retrieved."
    )


@pytest.mark.parametrize(
    ("error", "expected_message"),
    [
        (TimeoutError("private timeout details"), "The AI model timed out."),
        (httpx.ConnectError("private connection details"), "temporarily unavailable"),
    ],
)
def test_generate_maps_space_errors_to_safe_errors(monkeypatch, error, expected_message):
    class FailingClient:
        def __init__(self, *args, **kwargs):
            pass

        def predict(self, **kwargs):
            raise error

    monkeypatch.setattr(model_client, "Client", FailingClient)

    with pytest.raises(model_client.ModelUnavailableError) as raised:
        asyncio.run(model_client.generate_grounded_answer("Question?", [], []))

    assert expected_message in str(raised.value)
    assert "private" not in str(raised.value)


def test_generate_logs_zerogpu_quota_without_exposing_upstream_message(monkeypatch, caplog):
    class QuotaLimitedClient:
        def __init__(self, *args, **kwargs):
            pass

        def predict(self, **kwargs):
            raise RuntimeError(
                "You have exceeded your ZeroGPU runs limit. Do not expose this upstream detail."
            )

    monkeypatch.setattr(model_client, "Client", QuotaLimitedClient)

    with pytest.raises(model_client.ModelUnavailableError) as raised:
        asyncio.run(model_client.generate_grounded_answer("Question?", [], []))

    assert "at capacity" in str(raised.value)
    failure_logs = [
        record
        for record in caplog.records
        if record.getMessage() == "Hugging Face Gradio request failed"
    ]
    assert len(failure_logs) == 1
    assert failure_logs[0].failure_kind == "zerogpu_quota_exceeded"
    assert failure_logs[0].exception_class == "RuntimeError"
    assert failure_logs[0].space_id == "karthikeyan270/nybbbot"
    assert failure_logs[0].api_name == "/generate_answer"
    assert "Do not expose" not in caplog.text


def test_generate_logs_upstream_http_status(monkeypatch, caplog):
    class HttpErrorClient:
        def __init__(self, *args, **kwargs):
            pass

        def predict(self, **kwargs):
            request = httpx.Request("POST", "https://example.invalid/run")
            response = httpx.Response(502, request=request)
            raise httpx.HTTPStatusError("upstream failure", request=request, response=response)

    monkeypatch.setattr(model_client, "Client", HttpErrorClient)

    with pytest.raises(model_client.ModelUnavailableError):
        asyncio.run(model_client.generate_grounded_answer("Question?", [], []))

    failure_logs = [
        record
        for record in caplog.records
        if record.getMessage() == "Hugging Face Gradio request failed"
    ]
    assert len(failure_logs) == 1
    assert failure_logs[0].failure_kind == "upstream_http_error"
    assert failure_logs[0].http_status_code == 502


@pytest.mark.parametrize("result", ["  ", None, {"answer": 42}, ["one", "two"]])
def test_generate_rejects_empty_or_unexpected_responses(monkeypatch, result):
    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def predict(self, **kwargs):
            return result

    monkeypatch.setattr(model_client, "Client", FakeClient)

    with pytest.raises(model_client.ModelUnavailableError):
        asyncio.run(model_client.generate_grounded_answer("Question?", [], []))
