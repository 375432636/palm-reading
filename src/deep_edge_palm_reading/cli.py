"""
CLI entry point for deep edge palm reading.

Usage:
    deep-palm-reading --image /path/to/palm.jpg
    deep-palm-reading --image /path/to/palm.jpg --backend cloud
"""

from __future__ import annotations

import asyncio

from deep_edge_palm_reading.vlm_client import main as vlm_main


def main() -> None:
    """
    Entry point for the deep-palm-reading CLI.

    Parses command-line arguments and delegates to the VLM client pipeline.
    """
    asyncio.run(vlm_main())


if __name__ == "__main__":
    main()
