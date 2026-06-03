# 模块拆分图

```mermaid
graph TB
    subgraph src["src/palm_reading/"]
        Init["__init__.py<br/>版本信息"]
        CLI["cli.py<br/>CLI 入口<br/>asyncio.run(main())"]
        VC["vlm_client.py<br/>核心逻辑<br/>· setup_logging<br/>· load_prompt<br/>· load_image<br/>· build_payload<br/>· query_vlm<br/>· main"]
        Prompts["prompts/<br/>palm_reading.md"]
    end

    subgraph tests["tests/palm_reading/"]
        TInit["__init__.py"]
        Conf["conftest.py<br/>fixtures"]
        TVC["test_vlm_client.py<br/>· TestSetupLogging<br/>· TestLoadPrompt<br/>· TestLoadImage<br/>· TestBuildPayload<br/>· TestQueryVlm<br/>· TestMain"]
        TCLI["test_cli.py<br/>TestCli"]
    end

    CLI -->|import| VC
    VC -->|读取| Prompts
    TVC -->|测试| VC
    TCLI -->|测试| CLI
```
