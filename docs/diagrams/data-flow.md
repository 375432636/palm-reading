# 数据流图

```mermaid
flowchart LR
    A["图片路径<br/>(--image)"] --> B[CLI 解析参数]
    B --> C{选择后端}
    C -->|local| D[load_image<br/>加载图片]
    C -->|cloud| D

    D -->|bytes| E[base64 encode]
    E -->|data:image/jpeg;base64,...| F[构建 Payload]
    G[Prompt 文件<br/>palm_reading.md] -->|system_prompt| F

    F -->|JSON| H[VLM API<br/>POST /chat/completions]
    H -->|SSE Stream| I[解析响应流]
    I -->|data: [DONE]| J[累加完整文本]
    J -->|"log & print"| K[输出结果]
```
