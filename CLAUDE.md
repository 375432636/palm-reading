# Deep Edge Palm Reading - AI 手相识别项目

## 项目概述

通过 VLLM API 分析手掌照片并提供手相解读。程序将手掌图片以 base64 编码发送至 VLM 后端（本地 qwen35-2b-vlm 或阿里云 qwen-flash），流式接收并返回手相分析结果。

支持 **CLI 命令行** 和 **Python import** 两种使用方式。

## 技术栈

- **语言**: Python 3.11+
- **包管理**: UV
- **HTTP 客户端**: httpx (异步)
- **测试**: pytest + pytest-asyncio + pytest-cov
- **格式化**: black + isort

## 遵循规范

本项目遵循公司 [开发标准](../company-standards/)
- **强制使用**: company-global-constraints（全局 Plan 约束）
- **强制使用**: company-init（项目初始化约束）

## 项目结构

```
deep-edge-palm-reading/
├── src/
│   └── deep_edge_palm_reading/   # 源代码 (import 名)
│       ├── __init__.py           # 公开 API: analyze, query_vlm
│       ├── cli.py                # CLI 入口
│       ├── vlm_client.py         # VLM API 客户端（核心逻辑）
│       └── prompts/
│           └── palm_reading.md   # 手相分析系统提示词
├── tests/
│   └── deep_edge_palm_reading/
│       ├── __init__.py
│       ├── conftest.py           # 共享 fixtures
│       ├── test_vlm_client.py    # VLM 客户端测试
│       └── test_cli.py           # CLI 测试
├── docs/
│   └── diagrams/                 # 项目图表
├── pyproject.toml
├── requirements.txt
├── CLAUDE.md
└── AGENT.md
```

## 使用方式

### CLI 命令行
```bash
deep-palm-reading --image /path/to/palm.jpg
deep-palm-reading --image /path/to/palm.jpg --backend cloud
```

### Python import
```python
import deep_edge_palm_reading as dpr

# 异步调用
result = await dpr.analyze("path/to/palm.jpg")
print(result)

# 指定后端
result = await dpr.analyze("path/to/palm.jpg", backend="cloud")

# 超时控制
result = await dpr.analyze("path/to/palm.jpg", backend="2b", timeout=300)
```

## 常用命令

```bash
# 安装依赖
uv sync

# 运行测试
uv run pytest

# 查看覆盖率
uv run pytest --cov --cov-fail-under=80

# 格式化代码
uv run black src/ tests/
uv run isort src/ tests/

# 本地安装（其他项目可 import）
uv pip install -e .
```

## 强制检查清单

- [ ] 测试已编写或更新
- [ ] pytest 全部通过
- [ ] 测试覆盖率 ≥ 80%
- [ ] 代码已格式化（black + isort）
- [ ] 函数包含类型注解
- [ ] 公开函数包含 docstring
- [ ] 禁止使用 print()（使用 logging）
