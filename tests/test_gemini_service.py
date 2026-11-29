
from unittest.mock import MagicMock, patch

import pytest

from app.services.gemini_service import generate_response


@patch("app.services.gemini_service.get_gemini_client")
def test_generate_response_success(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_interaction = MagicMock()
    mock_interaction.output_text = "Gemini connection successful"

    mock_client.interactions.create.return_value = mock_interaction

    result = generate_response("Test prompt")

    assert result == "Gemini connection successful"

    mock_client.interactions.create.assert_called_once_with(
        model="gemini-3.5-flash-lite",
        input="Test prompt",
        timeout=60
    )

    mock_client.close.assert_called_once()


@patch("app.services.gemini_service.get_gemini_client")
def test_generate_response_strips_whitespace(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_interaction = MagicMock()
    mock_interaction.output_text = "  Hello Gemini  "

    mock_client.interactions.create.return_value = mock_interaction

    result = generate_response("Test prompt")

    assert result == "Hello Gemini"


def test_generate_response_rejects_non_string_prompt():
    with pytest.raises(TypeError, match="Prompt must be a string"):
        generate_response(123)


def test_generate_response_rejects_empty_prompt():
    with pytest.raises(ValueError, match="Prompt cannot be empty"):
        generate_response("   ")


@patch("app.services.gemini_service.get_gemini_client")
def test_generate_response_rejects_empty_response(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_interaction = MagicMock()
    mock_interaction.output_text = ""

    mock_client.interactions.create.return_value = mock_interaction

    with pytest.raises(ValueError, match="Gemini returned an empty response"):
        generate_response("Test prompt")

    mock_client.close.assert_called_once()


@patch("app.services.gemini_service.get_gemini_client")
def test_client_closes_when_gemini_request_fails(mock_get_client):
    mock_client = MagicMock()
    mock_get_client.return_value = mock_client

    mock_client.interactions.create.side_effect = RuntimeError("API error")

    with pytest.raises(RuntimeError, match="API error"):
        generate_response("Test prompt")

    mock_client.close.assert_called_once()
