
"""Reliable Gemini service for MatSelect AI."""

import time

from google import genai
from services.errors import report
from config import get_secret


MAX_ATTEMPTS = 3
REQUEST_TIMEOUT = 20000


def is_retryable_error(exc):
    """Identify temporary errors that may succeed on retry."""

    message = str(exc).lower()

    status_code = getattr(exc, "code", None)

    if status_code is None:
        status_code = getattr(exc, "status_code", None)

    retryable_codes = (408, 429, 500, 502, 503, 504)

    if status_code in retryable_codes:
        return True

    retryable_messages = (
        "503",
        "429",
        "500",
        "502",
        "504",
        "unavailable",
        "resource_exhausted",
        "deadline exceeded",
        "timed out",
        "timeout",
        "connection reset",
        "temporarily unavailable",
    )

    return any(item in message for item in retryable_messages)


def ask_gemini(prompt, as_json=False):
    """
    Generate a response using Gemini.

    Args:
        prompt: Input prompt.
        as_json: Request JSON-formatted output.

    Returns:
        str: Generated response.
        None: If generation fails.
    """

    key = get_secret("GEMINI_API_KEY")

    if not key:
        report("Gemini", "GEMINI_API_KEY is missing.")
        return None

    model = get_secret(
        "GEMINI_MODEL",
        "gemini-2.5-flash"
    )

    generation_config = None

    if as_json:
        generation_config = {
            "response_mime_type": "application/json"
        }

    try:
        client = genai.Client(
            api_key=key,
            http_options={
                "timeout": REQUEST_TIMEOUT
            }
        )

    except Exception as exc:
        report("Gemini client creation", exc)
        return None

    for attempt in range(1, MAX_ATTEMPTS + 1):

        try:
            print(
                f"Gemini request: attempt {attempt}/{MAX_ATTEMPTS}",
                flush=True
            )

            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=generation_config
            )

            result = response.text

            if not result or not result.strip():
                report(
                    "Gemini",
                    "Gemini returned an empty response."
                )
                return None

            return result.strip()

        except Exception as exc:

            if (
                is_retryable_error(exc)
                and attempt < MAX_ATTEMPTS
            ):
                wait_time = 2 ** attempt

                print(
                    f"Temporary Gemini error. "
                    f"Retrying in {wait_time} seconds...",
                    flush=True
                )

                time.sleep(wait_time)
                continue

            report("Gemini", exc)
            return None

    return None
