"""
Deep Edge Palm Reading - AI 手相识别工具

通过 VLLM API 分析手掌照片并提供手相解读。

使用示例:
    import deep_edge_palm_reading as dpr

    # 异步调用
    result = await dpr.analyze("path/to/palm.jpg")
    print(result)

    # 指定后端
    result = await dpr.analyze("path/to/palm.jpg", backend="cloud")
"""

from __future__ import annotations

from deep_edge_palm_reading.vlm_client import analyze, query_vlm

__version__ = "0.1.0"
__all__ = ["analyze", "query_vlm"]
