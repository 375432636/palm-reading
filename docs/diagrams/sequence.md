# 时序图

```mermaid
sequenceDiagram
    actor User as 用户
    participant CLI as CLI
    participant VC as VlmClient
    participant FS as 文件系统
    participant VLM as VLM API

    User->>CLI: palm-reading --image hand.jpg
    CLI->>VC: main()

    VC->>FS: load_prompt(palm_reading.md)
    FS-->>VC: system_prompt

    VC->>FS: load_image(hand.jpg)
    FS-->>VC: image_bytes

    VC->>VC: build_payload()
    Note over VC: base64 encode image

    VC->>VLM: POST /chat/completions<br/>system + image
    activate VLM
    VLM-->>VC: SSE stream: data: {delta.content}
    loop 每个 token
        VC->>VC: accumulate content
    end
    VLM-->>VC: data: [DONE]
    deactivate VLM

    VC->>VC: log response
    VC-->>CLI: full_text
    CLI-->>User: print(result)
```
