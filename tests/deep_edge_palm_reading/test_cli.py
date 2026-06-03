"""
Tests for the CLI entry point.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from deep_edge_palm_reading import cli


class TestCli:
    """Tests for CLI entry point."""

    @patch("deep_edge_palm_reading.cli.vlm_main")
    def test_cli_main_should_run_vlm_main(self, mock_vlm_main):
        """Test: cli.main() should call vlm_main and complete."""
        mock_vlm_main.return_value = AsyncMock()
        cli.main()
        mock_vlm_main.assert_called_once()
