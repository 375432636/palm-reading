"""
VLM client for palm reading.

Sends the palm reading system prompt + a palm image directly to a VLM API
and logs + returns the full streaming response.

Usage:
    python -m deep_edge_palm_reading.cli --image /path/to/palm.jpg
    python -m deep_edge_palm_reading.cli --image /path/to/palm.jpg --backend cloud

Import:
    import deep_edge_palm_reading as dpr
    result = await dpr.analyze("path/to/palm.jpg")
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import sys
from pathlib import Path
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
PROMPT_PATH = REPO_ROOT / "src/deep_edge_palm_reading/prompts/palm_reading.md"

# Local VLM backend config
LOCAL_BACKEND: dict[str, str | bool | int] = {
    "name": "local (qwen35-2b-vlm)",
    "base_url": "http://127.0.0.1:8082/v1",
    "model": "qwen35-2b-vlm",
    "api_key": "llama-cpp",
    "stream": True,
    "max_tokens": 2048,
}

# Cloud VLM backend config (aliyun dashscope)
CLOUD_BACKEND: dict[str, str | bool | int] = {
    "name": "cloud (aliyun qwen-flash)",
    "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "model": "qwen-flash",
    "api_key": "sk-459f9aa4a98344fbaf1258e32954b13e",
    "stream": True,
    "max_tokens": 2048,
}

# 2B model server backend (extended thinking → non-streaming + larger token budget)
BACKEND_2B: dict[str, str | bool | int] = {
    "name": "2b-local (qwen35-2b-vlm @ 10.10.33.141:8085)",
    "base_url": "http://10.10.33.141:8085/v1",
    "model": "qwen35-2b-vlm",
    "api_key": "llama-cpp",
    "stream": False,
    "max_tokens": 8192,
}

BACKEND_CHOICES: dict[str, dict[str, str | bool | int]] = {
    "local": LOCAL_BACKEND,
    "cloud": CLOUD_BACKEND,
    "2b": BACKEND_2B,
}


def setup_logging(level: int = logging.INFO) -> None:
    """
    Configure logging to stdout with the given level.

    Args:
        level: Logging level (default: INFO).
    """
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stdout,
    )


def load_prompt(path: Path) -> Optional[str]:
    """
    Load the palm reading system prompt from a markdown file.

    Args:
        path: Path to the prompt markdown file.

    Returns:
        The prompt text as a string, or None if the file is missing.
    """
    if not path.exists():
        logger.error("Prompt file not found: %s", path)
        return None
    text = path.read_text(encoding="utf-8")
    logger.info("Prompt loaded: %s (%d chars)", path, len(text))
    return text


def load_image(path: Path) -> Optional[bytes]:
    """
    Load an image file as raw bytes.

    Args:
        path: Path to the image file (JPEG/PNG).

    Returns:
        Raw image bytes, or None if the file is missing.
    """
    if not path.exists():
        logger.error("Image file not found: %s", path)
        return None
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    logger.info(
        "Image loaded: %s (%d bytes, sha256=%s...)",
        path,
        len(data),
        sha[:16],
    )
    return data


def build_payload(
    system_prompt: str,
    image_bytes: bytes,
    model: str,
    stream: bool = True,
    max_tokens: int = 2048,
) -> dict:
    """
    Build the VLM API request payload.

    Args:
        system_prompt: The palm reading system prompt text.
        image_bytes: Raw bytes of the palm image.
        model: Target model name string.
        stream: Whether to use streaming mode (default: True).
        max_tokens: Maximum tokens for the response (default: 2048).

    Returns:
        A dict ready to be JSON-serialized as the API request body.
    """
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    return {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "帮我进行手相分析"},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b64}"},
                    },
                ],
            },
        ],
        "stream": stream,
        "max_tokens": max_tokens,
    }


async def query_vlm(
    name: str,
    base_url: str,
    model: str,
    api_key: str,
    system_prompt: str,
    image_bytes: bytes,
    timeout: float = 120.0,
    stream: bool = True,
    max_tokens: int = 2048,
) -> str:
    """
    Send the palm image + system prompt to a VLM and return the full response.

    Supports both streaming (SSE) and non-streaming modes.

    Args:
        name: Human-readable backend name (for logging).
        base_url: API base URL (e.g. ``http://127.0.0.1:8082/v1``).
        model: Model identifier string.
        api_key: API key for authentication.
        system_prompt: The palm reading system prompt.
        image_bytes: Raw image bytes.
        timeout: Request timeout in seconds (default: 120.0).
        stream: Whether to use streaming mode (default: True).
        max_tokens: Maximum tokens for the response (default: 2048).

    Returns:
        The full text response from the VLM.

    Raises:
        httpx.HTTPStatusError: If the API returns a non-2xx status code.
        httpx.TimeoutException: If the request times out.
    """
    url = f"{base_url.rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = build_payload(system_prompt, image_bytes, model, stream=stream, max_tokens=max_tokens)

    logger.info("=== Backend: %s ===", name)
    logger.info("URL: %s | Model: %s | Stream: %s", url, model, stream)
    payload_size = len(json.dumps(payload))
    b64_size = len(payload["messages"][1]["content"][1]["image_url"]["url"])
    logger.info("Payload: %d bytes (b64 image: %d chars)", payload_size, b64_size)

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            if stream:
                full_text = await _query_vlm_stream(client, url, payload, headers)
            else:
                full_text = await _query_vlm_nonstream(client, url, payload, headers)
    except httpx.TimeoutException:
        logger.error("Request exceeded %ss timeout", timeout)
        raise
    except httpx.HTTPStatusError:
        logger.error("API returned an error status")
        raise

    logger.info("Full response received (%d chars)", len(full_text))
    logger.debug("Response content:\n%s", full_text)

    if not full_text.strip():
        logger.warning("Empty response — check VLM server logs")

    return full_text


async def _query_vlm_stream(
    client: httpx.AsyncClient,
    url: str,
    payload: dict,
    headers: dict,
) -> str:
    """
    Execute a streaming VLM query and accumulate SSE tokens.

    Args:
        client: The httpx async client.
        url: Full API endpoint URL.
        payload: Request body dict.
        headers: Request headers dict.

    Returns:
        Accumulated text from streaming response.
    """
    accumulated: list[str] = []
    async with client.stream("POST", url, json=payload, headers=headers) as response:
        logger.info("HTTP %s %s", response.status_code, response.reason_phrase)
        if response.status_code != 200:
            body = await response.aread()
            error_text = body.decode("utf-8", errors="replace")[:1000]
            logger.error("API error body: %s", error_text)
            response.raise_for_status()

        async for line in response.aiter_lines():
            if not line or not line.startswith("data:"):
                continue
            data_str = line[len("data:") :].strip()
            if data_str == "[DONE]":
                break
            try:
                chunk = json.loads(data_str)
                delta = chunk.get("choices", [{}])[0].get("delta", {})
                content = delta.get("content", "")
                if content:
                    accumulated.append(content)
            except (json.JSONDecodeError, KeyError, IndexError):
                pass
    return "".join(accumulated)


async def _query_vlm_nonstream(
    client: httpx.AsyncClient,
    url: str,
    payload: dict,
    headers: dict,
) -> str:
    """
    Execute a non-streaming VLM query and return the full response.

    Args:
        client: The httpx async client.
        url: Full API endpoint URL.
        payload: Request body dict.
        headers: Request headers dict.

    Returns:
        Complete response text.
    """
    response = await client.post(url, json=payload, headers=headers)
    logger.info("HTTP %s %s", response.status_code, response.reason_phrase)
    if response.status_code != 200:
        error_text = response.text[:1000]
        logger.error("API error body: %s", error_text)
        response.raise_for_status()

    data = response.json()
    choice = data.get("choices", [{}])[0]
    return choice.get("message", {}).get("content", "") or ""


async def analyze(
    image_path: str,
    backend: str = "local",
    timeout: float = 120.0,
) -> str:
    """
    Analyze a palm image and return the reading result.

    This is the main public API for programmatic use.

    Args:
        image_path: Path to the palm image file (JPEG/PNG).
        backend: VLM backend to use ("local", "cloud", "2b").
        timeout: Request timeout in seconds (default: 120.0).

    Returns:
        The palm reading analysis text.

    Raises:
        FileNotFoundError: If the image file does not exist.
        ValueError: If the backend name is invalid.
        httpx.HTTPStatusError: If the API returns an error.
        httpx.TimeoutException: If the request times out.
    """
    if backend not in BACKEND_CHOICES:
        raise ValueError(
            f"Unknown backend '{backend}'. Choices: {list(BACKEND_CHOICES.keys())}"
        )

    prompt = load_prompt(PROMPT_PATH)
    if prompt is None:
        raise FileNotFoundError(f"Prompt file not found: {PROMPT_PATH}")

    image = load_image(Path(image_path))
    if image is None:
        raise FileNotFoundError(f"Image file not found: {image_path}")

    cfg = BACKEND_CHOICES[backend]
    result = await query_vlm(
        name=str(cfg["name"]),
        base_url=str(cfg["base_url"]),
        model=str(cfg["model"]),
        api_key=str(cfg["api_key"]),
        system_prompt=prompt,
        image_bytes=image,
        timeout=timeout,
        stream=bool(cfg.get("stream", True)),
        max_tokens=int(cfg.get("max_tokens", 2048)),
    )
    return result


async def main(argv: Optional[list[str]] = None) -> str:
    """
    Execute the palm reading VLM pipeline from CLI args.

    Loads prompt → loads image → queries VLM → returns result.

    Args:
        argv: Optional argument list (for testing). Defaults to sys.argv.

    Returns:
        The VLM response text.

    Raises:
        SystemExit: If prompt or image cannot be loaded.
    """
    import argparse

    setup_logging()
    parser = argparse.ArgumentParser(description="Standalone palm reading VLM tool")
    parser.add_argument(
        "--image",
        required=True,
        help="Path to palm image file (JPEG/PNG)",
    )
    parser.add_argument(
        "--backend",
        default="local",
        choices=list(BACKEND_CHOICES.keys()),
        help="VLM backend: local (127.0.0.1:8082), cloud (aliyun), 2b (10.10.33.141:8085)",
    )
    args = parser.parse_args(argv)

    result = await analyze(
        image_path=args.image,
        backend=args.backend,
    )
    print(result)
    return result


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
