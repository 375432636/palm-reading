# 技术栈图

```mermaid
graph LR
    subgraph 语言与运行时["语言与运行时"]
        Python["Python 3.11+"]
        UV["UV 包管理"]
    end

    subgraph 核心依赖["核心依赖"]
        httpx["httpx<br/>异步 HTTP 客户端"]
    end

    subgraph VLM后端["VLM 后端"]
        QwenLocal["qwen35-2b-vlm<br/>(本地 llama.cpp)"]
        QwenCloud["qwen-flash<br/>(阿里云 DashScope)"]
    end

    subgraph 开发工具["开发工具"]
        Pytest["pytest<br/>pytest-asyncio<br/>pytest-cov"]
        Black["black<br/>(格式化)"]
        Isort["isort<br/>(import 排序)"]
    end

    Python --> UV
    UV --> httpx
    httpx --> QwenLocal
    httpx --> QwenCloud
    UV --> Pytest
    UV --> Black
    UV --> Isort
```
