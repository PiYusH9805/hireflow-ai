"""Shared Azure connection. No keys or raw provider exceptions are printed."""

import os
import socket
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class AzureSetupError(ValueError):
    pass


def read_settings() -> dict:
    # Read afresh so editing .env takes effect on the next explicit request.
    values = {**dotenv_values(ENV_FILE), **os.environ}
    names = ("AZURE_OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_DEPLOYMENT")
    settings = {name: str(values.get(name) or "").strip() for name in names}
    missing = [name for name in names if not settings[name]]
    if missing:
        raise AzureSetupError("Add these variables to .env beside app.py: " + ", ".join(missing))
    key = settings["AZURE_OPENAI_API_KEY"]
    if "replace_with" in key.lower() or "xxxx" in key.lower():
        raise AzureSetupError("The API key looks like a placeholder. Put the real key in your local .env only.")

    url = urlsplit(settings["AZURE_OPENAI_ENDPOINT"])
    host = url.hostname or ""
    if host.startswith("your-resource."):
        raise AzureSetupError("The endpoint is still an example. Copy your real resource endpoint from Azure into .env.")
    if (url.scheme != "https" or not host.endswith((".openai.azure.com", ".services.ai.azure.com"))
            or url.username or url.password or url.query or url.fragment or url.port not in (None, 443)
            or url.path.rstrip("/") not in ("", "/openai/v1")):
        raise AzureSetupError("Use the HTTPS Azure resource endpoint, without a deployment path or query string.")
    settings["base_url"] = f"https://{host}/openai/v1/"
    for role in ('JD', 'PARSER', 'MATCHER', 'INTERVIEW'):
        settings[role] = str(values.get(f'AZURE_{role}_DEPLOYMENT') or settings['AZURE_OPENAI_DEPLOYMENT']).strip()
    settings['EMBEDDING'] = str(values.get('AZURE_EMBEDDING_DEPLOYMENT') or 'text-embedding-3-small').strip()
    settings['TRANSCRIPTION'] = str(values.get('AZURE_TRANSCRIPTION_DEPLOYMENT') or '').strip()
    return settings


def make_client(settings: dict) -> OpenAI:
    return OpenAI(api_key=settings["AZURE_OPENAI_API_KEY"], base_url=settings["base_url"],
                  timeout=45.0, max_retries=1)


def safe_error(error: Exception) -> str:
    """Deliberately omit raw response bodies, headers and credentials."""
    if isinstance(error, AzureSetupError):
        return str(error)
    from hireflow.schemas.resumes import WorkflowError
    if isinstance(error, WorkflowError):
        return str(error)
    if isinstance(error, APITimeoutError):
        return "Azure timed out. Wait briefly and retry your request."
    if isinstance(error, APIConnectionError):
        cause = error
        seen = set()
        while cause is not None and id(cause) not in seen:
            seen.add(id(cause))
            if isinstance(cause, socket.gaierror):
                return "Azure hostname could not be resolved (DNS). Check the endpoint spelling in .env and your DNS/network connection."
            cause = cause.__cause__ or cause.__context__
        return "Cannot reach Azure. Check your internet, resource endpoint and Azure network rules."
    if isinstance(error, APIStatusError):
        messages = {
            400: "Azure rejected the request. Check deployment support for structured outputs and resource configuration.",
            401: "Azure authentication failed. Check that the key belongs to this resource and is still valid.",
            403: "Azure denied access. Check resource permissions, key authentication and network restrictions.",
            404: "Resource or deployment not found. Match the endpoint and deployment name exactly with Azure.",
            429: "Azure quota or rate limit reached. Check deployment capacity and retry later.",
        }
        return messages.get(error.status_code, f"Azure returned HTTP {error.status_code}. Try again later.")
    return "The response could not be processed. Retry or check that the configured deployment supports structured outputs."


def structured_call(role: str, system: str, payload: str, schema):
    settings = read_settings()
    with make_client(settings) as client:
        response = client.chat.completions.parse(
            model=settings[role], response_format=schema,
            messages=[{'role': 'system', 'content': system}, {'role': 'user', 'content': payload}],
            max_completion_tokens=6500, store=False,
        )
    message = response.choices[0].message
    if message.refusal or message.parsed is None:
        from hireflow.schemas.resumes import WorkflowError
        raise WorkflowError('The model did not return a usable structured response. Review the input and retry.')
    return message.parsed, {'deployment': settings[role], 'model': response.model,
                            'tokens': response.usage.total_tokens if response.usage else None}


def embed_texts(texts: list[str]) -> tuple[list[list[float]], str]:
    settings = read_settings()
    with make_client(settings) as client:
        response = client.embeddings.create(model=settings['EMBEDDING'], input=texts)
    data = sorted(response.data, key=lambda item: item.index)
    if len(data) != len(texts):
        raise ValueError('Incomplete embedding response')
    return [item.embedding for item in data], settings['EMBEDDING']


def check_connection() -> str:
    settings = read_settings()
    with make_client(settings) as client:
        response = client.chat.completions.create(
            model=settings["AZURE_OPENAI_DEPLOYMENT"],
            messages=[{"role": "user", "content": "Reply with the single word OK."}],
            max_completion_tokens=8,
            store=False,
        )
    if not response.choices or not response.choices[0].message.content:
        raise ValueError("No text returned")
    return "Azure connection successful. The configured deployment returned a response."
