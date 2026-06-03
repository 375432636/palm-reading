# 系统总体架构图

```mermaid
graph TB
    subgraph 用户层["用户层"]
        CLI[CLI 命令行]
    end

    subgraph 应用层["应用层"]
        VC[VlmClient<br/>核心业务逻辑]
        PL[PromptLoader<br/>提示词加载]
        IL[ImageLoader<br/>图片加载]
    end

    subgraph 外部服务["外部服务"]
        LocalVLM["Local VLM<br/>(qwen35-2b-vlm)"]
        CloudVLM["Cloud VLM<br/>(aliyun qwen-flash)"]
    end

    CLI -->|"--image /path/img.jpg"| VC
    VC -->|load_prompt| PL
    VC -->|load_image| IL
    VC -->|HTTP POST /chat/completions| LocalVLM
    VC -->|HTTP POST /chat/completions| CloudVLM
    PL -->|"读取<br/>palm_reading.md"| FS[文件系统]
    IL -->|"读取<br/>图片文件"| FS
```
