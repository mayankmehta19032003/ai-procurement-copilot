from google import genai

from app.core.config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    validate_config
)


def get_gemini_client():
    """Create a Gemini API client."""

    validate_config()

    return genai.Client(api_key=GEMINI_API_KEY)


def generate_response(prompt: str) -> str:
    """
    Send a prompt to Gemini and return its text response.
    """

    if not isinstance(prompt, str):
        raise TypeError("Prompt must be a string.")

    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    client = get_gemini_client()

    try:
        interaction = client.interactions.create(
            model=GEMINI_MODEL,
            input=prompt,
            timeout=60
        )

        response_text = interaction.output_text

        if not response_text:
            raise ValueError("Gemini returned an empty response.")

        return response_text.strip()

    finally:
        client.close()
