"""
Tests for the VLM client module.
"""

from __future__ import annotations

import base64
import json
import logging
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from deep_edge_palm_reading import vlm_client


class TestSetupLogging:
    """Tests for setup_logging()."""

    def test_setup_logging_should_configure_root_logger(self):
        """Test: setup_logging should configure logging with given level."""
        # Reset root logger handlers for test isolation
        root = logging.getLogger()
        old_handlers = list(root.handlers)
        old_level = root.level
        root.handlers.clear()

        try:
            vlm_client.setup_logging(logging.DEBUG)
            assert root.level == logging.DEBUG
            assert any(isinstance(h, logging.StreamHandler) for h in root.handlers)
        finally:
            root.handlers.clear()
            root.setLevel(old_level)
            for h in old_handlers:
                root.handlers.append(h)


class TestLoadPrompt:
    """Tests for load_prompt()."""

    def test_load_prompt_with_valid_file_should_return_content(
        self, sample_prompt_path: Path, sample_prompt_text: str
    ):
        """Test: load_prompt with valid file returns content."""
        result = vlm_client.load_prompt(sample_prompt_path)
        assert result == sample_prompt_text

    def test_load_prompt_with_missing_file_should_return_none(self, tmp_path: Path):
        """Test: load_prompt with missing file returns None."""
        missing = tmp_path / "nonexistent.md"
        result = vlm_client.load_prompt(missing)
        assert result is None

    def test_load_prompt_with_empty_file_should_return_empty_string(self, tmp_path: Path):
        """Test: load_prompt with empty file returns empty string."""
        empty = tmp_path / "empty.md"
        empty.write_text("", encoding="utf-8")
        result = vlm_client.load_prompt(empty)
        assert result == ""


class TestLoadImage:
    """Tests for load_image()."""

    def test_load_image_with_valid_file_should_return_bytes(self, sample_image_path: Path):
        """Test: load_image with valid file returns bytes."""
        result = vlm_client.load_image(sample_image_path)
        assert isinstance(result, bytes)
        assert len(result) > 0

    def test_load_image_with_missing_file_should_return_none(self, tmp_path: Path):
        """Test: load_image with missing file returns None."""
        missing = tmp_path / "nonexistent.jpg"
        result = vlm_client.load_image(missing)
        assert result is None


class TestBuildPayload:
    """Tests for build_payload()."""

    def test_build_payload_should_include_all_fields(
        self, sample_image_bytes: bytes, sample_prompt_text: str
    ):
        """Test: build_payload returns correct payload structure."""
        payload = vlm_client.build_payload(sample_prompt_text, sample_image_bytes, "test-model")

        assert payload["model"] == "test-model"
        assert len(payload["messages"]) == 2
        assert payload["messages"][0]["role"] == "system"
        assert payload["messages"][0]["content"] == sample_prompt_text

        user_content = payload["messages"][1]["content"]
        assert user_content[0]["type"] == "text"
        assert user_content[0]["text"] == "帮我进行手相分析"
        assert user_content[1]["type"] == "image_url"
        assert "data:image/jpeg;base64," in user_content[1]["image_url"]["url"]

    def test_build_payload_should_encode_image_as_base64(
        self, sample_image_bytes: bytes, sample_prompt_text: str
    ):
        """Test: build_payload base64-encodes image bytes correctly."""
        payload = vlm_client.build_payload(sample_prompt_text, sample_image_bytes, "test-model")

        b64_url = payload["messages"][1]["content"][1]["image_url"]["url"]
        prefix = "data:image/jpeg;base64,"
        assert b64_url.startswith(prefix)

        encoded = b64_url[len(prefix) :]
        decoded = base64.b64decode(encoded)
        assert decoded == sample_image_bytes

    def test_build_payload_should_set_stream_to_true(
        self, sample_image_bytes: bytes, sample_prompt_text: str
    ):
        """Test: build_payload sets streaming to True."""
        payload = vlm_client.build_payload(sample_prompt_text, sample_image_bytes, "test-model")
        assert payload["stream"] is True

    def test_build_payload_should_set_max_tokens(
        self, sample_image_bytes: bytes, sample_prompt_text: str
    ):
        """Test: build_payload sets max_tokens."""
        payload = vlm_client.build_payload(sample_prompt_text, sample_image_bytes, "test-model")
        assert payload["max_tokens"] == 2048


class TestQueryVlm:
    """Tests for query_vlm()."""

    @pytest.fixture
    def mock_async_client(self):
        """Patch httpx.AsyncClient and return a mock client instance."""
        with patch("httpx.AsyncClient") as mock_cls:
            mock_instance = MagicMock()
            mock_cls.return_value = mock_instance
            mock_cls.return_value.__aenter__.return_value = mock_instance
            yield mock_instance

    async def test_query_vlm_should_return_accumulated_text(
        self, sample_image_bytes: bytes, sample_prompt_text: str, mock_async_client
    ):
        """Test: query_vlm accumulates streaming tokens into full text."""
        expected = "你好，这是一段手相分析结果。"

        async def _lines():
            for chunk in ["你好，这", "是一段手相", "分析结果。"]:
                data = json.dumps({"choices": [{"delta": {"content": chunk}}]})
                yield f"data: {data}"
            yield "data: [DONE]"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.reason_phrase = "OK"
        mock_response.aiter_lines = _lines

        async def _aread():
            return b""

        mock_response.aread = _aread

        stream_ctx = MagicMock()
        stream_ctx.__aenter__.return_value = mock_response

        mock_async_client.stream.return_value = stream_ctx

        result = await vlm_client.query_vlm(
            name="test-backend",
            base_url="http://localhost:8080/v1",
            model="test-model",
            api_key="test-key",
            system_prompt=sample_prompt_text,
            image_bytes=sample_image_bytes,
            timeout=30.0,
        )

        assert result == expected

    async def test_query_vlm_with_empty_response_should_return_empty_string(
        self, sample_image_bytes: bytes, sample_prompt_text: str, mock_async_client
    ):
        """Test: query_vlm returns empty string when API returns no content."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.reason_phrase = "OK"

        async def _lines():
            yield "data: [DONE]"  # No content chunks, just DONE

        mock_response.aiter_lines = _lines

        async def _aread():
            return b""

        mock_response.aread = _aread

        stream_ctx = MagicMock()
        stream_ctx.__aenter__.return_value = mock_response
        mock_async_client.stream.return_value = stream_ctx

        result = await vlm_client.query_vlm(
            name="test-backend",
            base_url="http://localhost:8080/v1",
            model="test-model",
            api_key="test-key",
            system_prompt=sample_prompt_text,
            image_bytes=sample_image_bytes,
            timeout=30.0,
        )

        assert result == ""

    async def test_query_vlm_should_build_correct_request(
        self, sample_image_bytes: bytes, sample_prompt_text: str, mock_async_client
    ):
        """Test: query_vlm sends correctly structured request."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.reason_phrase = "OK"

        async def _lines():
            yield "data: [DONE]"

        mock_response.aiter_lines = _lines

        async def _aread():
            return b""

        mock_response.aread = _aread

        stream_ctx = MagicMock()
        stream_ctx.__aenter__.return_value = mock_response
        mock_async_client.stream.return_value = stream_ctx

        await vlm_client.query_vlm(
            name="test-backend",
            base_url="http://localhost:8080/v1",
            model="test-model",
            api_key="test-key-123",
            system_prompt=sample_prompt_text,
            image_bytes=sample_image_bytes,
            timeout=30.0,
        )

        mock_async_client.stream.assert_called_once()
        call_args, call_kwargs = mock_async_client.stream.call_args
        assert call_args[0] == "POST"
        assert call_args[1] == "http://localhost:8080/v1/chat/completions"
        assert call_kwargs["headers"]["Authorization"] == "Bearer test-key-123"
        assert call_kwargs["json"]["model"] == "test-model"
        assert call_kwargs["json"]["stream"] is True

    async def test_query_vlm_with_http_error_should_raise(
        self, sample_image_bytes: bytes, sample_prompt_text: str, mock_async_client
    ):
        """Test: query_vlm raises HTTPStatusError on non-200 response."""
        mock_response = MagicMock()
        mock_response.status_code = 400
        mock_response.reason_phrase = "Bad Request"

        async def _aread():
            return b'{"error": "invalid_request"}'

        mock_response.aread = _aread

        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Bad Request", request=MagicMock(), response=mock_response
        )

        stream_ctx = MagicMock()
        stream_ctx.__aenter__.return_value = mock_response
        mock_async_client.stream.return_value = stream_ctx

        with pytest.raises(httpx.HTTPStatusError):
            await vlm_client.query_vlm(
                name="test-backend",
                base_url="http://localhost:8080/v1",
                model="test-model",
                api_key="test-key",
                system_prompt=sample_prompt_text,
                image_bytes=sample_image_bytes,
                timeout=30.0,
            )

    async def test_query_vlm_with_timeout_should_raise(
        self, sample_image_bytes: bytes, sample_prompt_text: str, mock_async_client
    ):
        """Test: query_vlm raises TimeoutException on timeout."""
        mock_async_client.stream.side_effect = httpx.TimeoutException(
            "Request timed out", request=MagicMock()
        )

        with pytest.raises(httpx.TimeoutException):
            await vlm_client.query_vlm(
                name="test-backend",
                base_url="http://localhost:8080/v1",
                model="test-model",
                api_key="test-key",
                system_prompt=sample_prompt_text,
                image_bytes=sample_image_bytes,
                timeout=1.0,
            )

    async def test_query_vlm_should_skip_keepalive_lines(
        self, sample_image_bytes: bytes, sample_prompt_text: str, mock_async_client
    ):
        """Test: query_vlm skips non-JSON keepalive lines."""

        async def _lines():
            yield 'data: {"choices":[{"delta":{"content":"结果"}}]}'
            yield ": keepalive ping"
            yield "data: [DONE]"

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.reason_phrase = "OK"
        mock_response.aiter_lines = _lines

        async def _aread():
            return b""

        mock_response.aread = _aread

        stream_ctx = MagicMock()
        stream_ctx.__aenter__.return_value = mock_response
        mock_async_client.stream.return_value = stream_ctx

        result = await vlm_client.query_vlm(
            name="test-backend",
            base_url="http://localhost:8080/v1",
            model="test-model",
            api_key="test-key",
            system_prompt=sample_prompt_text,
            image_bytes=sample_image_bytes,
            timeout=30.0,
        )

        assert result == "结果"


class TestQueryVlmNonStream:
    """Tests for query_vlm() with stream=False (non-streaming path)."""

    @pytest.fixture
    def mock_async_client(self):
        """Patch httpx.AsyncClient with async-compatible mock."""
        with patch("httpx.AsyncClient") as mock_cls:
            mock_instance = MagicMock()
            mock_cls.return_value = mock_instance
            mock_cls.return_value.__aenter__.return_value = mock_instance
            # Make post return a coroutine-like response
            mock_response = MagicMock()
            mock_instance.post = AsyncMock(return_value=mock_response)
            yield mock_instance, mock_response

    async def test_nonstream_should_return_response_text(
        self, sample_image_bytes: bytes, sample_prompt_text: str, mock_async_client
    ):
        """Test: non-streaming query returns response content."""
        mock_instance, mock_response = mock_async_client
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "手相分析结果：金形手。"}}]
        }

        result = await vlm_client.query_vlm(
            name="test-backend",
            base_url="http://localhost:8080/v1",
            model="test-model",
            api_key="test-key",
            system_prompt=sample_prompt_text,
            image_bytes=sample_image_bytes,
            timeout=30.0,
            stream=False,
            max_tokens=4096,
        )

        assert result == "手相分析结果：金形手。"
        mock_instance.post.assert_called_once()

    async def test_nonstream_with_empty_content_should_return_empty(
        self, sample_image_bytes: bytes, sample_prompt_text: str, mock_async_client
    ):
        """Test: non-streaming returns empty string when content is empty."""
        mock_instance, mock_response = mock_async_client
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": None}}]
        }

        result = await vlm_client.query_vlm(
            name="test-backend",
            base_url="http://localhost:8080/v1",
            model="test-model",
            api_key="test-key",
            system_prompt=sample_prompt_text,
            image_bytes=sample_image_bytes,
            timeout=30.0,
            stream=False,
        )

        assert result == ""

    async def test_nonstream_with_http_error_should_raise(
        self, sample_image_bytes: bytes, sample_prompt_text: str, mock_async_client
    ):
        """Test: non-streaming raises HTTPStatusError on non-200."""
        mock_instance, mock_response = mock_async_client
        mock_response.status_code = 400
        mock_response.text = '{"error": "bad request"}'
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "Bad Request", request=MagicMock(), response=mock_response
        )

        with pytest.raises(httpx.HTTPStatusError):
            await vlm_client.query_vlm(
                name="test-backend",
                base_url="http://localhost:8080/v1",
                model="test-model",
                api_key="test-key",
                system_prompt=sample_prompt_text,
                image_bytes=sample_image_bytes,
                timeout=30.0,
                stream=False,
            )


class TestMain:
    """Tests for main()."""

    async def test_main_with_valid_args_should_return_result(
        self, tmp_path: Path, sample_image_bytes: bytes
    ):
        """Test: main() loads prompt, image and calls query_vlm."""
        # Create prompt file
        prompt_dir = tmp_path / "prompts"
        prompt_dir.mkdir()
        prompt_file = prompt_dir / "deep_edge_palm_reading.md"
        prompt_file.write_text("测试提示词", encoding="utf-8")

        # Create image file
        image_file = tmp_path / "hand.jpg"
        image_file.write_bytes(sample_image_bytes)

        # Mock prompt path resolution first, so vlm_client.PROMPT_PATH points to our file
        with (
            patch.object(vlm_client, "PROMPT_PATH", prompt_file),
            patch("deep_edge_palm_reading.vlm_client.query_vlm", new_callable=AsyncMock) as mock_query,
        ):
            mock_query.return_value = "测试分析结果"

            result = await vlm_client.main(["--image", str(image_file), "--backend", "cloud"])

            assert result == "测试分析结果"
            mock_query.assert_awaited_once()
            call_args = mock_query.await_args
            assert call_args.kwargs["name"] == "cloud (aliyun qwen-flash)"
            assert call_args.kwargs["model"] == "qwen-flash"

    async def test_main_with_missing_image_should_exit(self, tmp_path: Path):
        """Test: main() raises FileNotFoundError when image is missing."""
        missing = tmp_path / "nonexistent.jpg"
        with patch.object(vlm_client, "PROMPT_PATH", tmp_path / "prompts" / "deep_edge_palm_reading.md"):
            with pytest.raises(FileNotFoundError):
                await vlm_client.main(["--image", str(missing)])

    async def test_main_with_default_backend_should_use_local(
        self, tmp_path: Path, sample_image_bytes: bytes
    ):
        """Test: main() defaults to local backend."""
        prompt_dir = tmp_path / "prompts"
        prompt_dir.mkdir()
        prompt_file = prompt_dir / "deep_edge_palm_reading.md"
        prompt_file.write_text("测试提示词", encoding="utf-8")

        image_file = tmp_path / "hand.jpg"
        image_file.write_bytes(sample_image_bytes)

        with (
            patch.object(vlm_client, "PROMPT_PATH", prompt_file),
            patch("deep_edge_palm_reading.vlm_client.query_vlm", new_callable=AsyncMock) as mock_query,
        ):
            mock_query.return_value = "结果"
            result = await vlm_client.main(["--image", str(image_file)])
            assert result == "结果"
            call_args = mock_query.await_args
            assert call_args.kwargs["name"] == "local (qwen35-2b-vlm)"
            assert call_args.kwargs["model"] == "qwen35-2b-vlm"

    async def test_main_with_2b_backend_should_use_non_stream(
        self, tmp_path: Path, sample_image_bytes: bytes
    ):
        """Test: main() with --backend 2b passes stream=False."""
        prompt_dir = tmp_path / "prompts"
        prompt_dir.mkdir()
        prompt_file = prompt_dir / "deep_edge_palm_reading.md"
        prompt_file.write_text("测试提示词", encoding="utf-8")

        image_file = tmp_path / "hand.jpg"
        image_file.write_bytes(sample_image_bytes)

        with (
            patch.object(vlm_client, "PROMPT_PATH", prompt_file),
            patch("deep_edge_palm_reading.vlm_client.query_vlm", new_callable=AsyncMock) as mock_query,
        ):
            mock_query.return_value = "结果"
            result = await vlm_client.main(["--image", str(image_file), "--backend", "2b"])
            assert result == "结果"
            call_args = mock_query.await_args
            assert call_args.kwargs["stream"] is False
            assert call_args.kwargs["max_tokens"] == 8192
            assert call_args.kwargs["name"] == "2b-local (qwen35-2b-vlm @ 10.10.33.141:8085)"
