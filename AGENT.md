# AGENT.md — AI Agent 执行规范

## 任务执行流程

1. **理解需求** — 确认用户需求并拆解为具体任务
2. **读取规范** — 读取 CLAUDE.md 和 AGENT.md 了解项目约束
3. **Plan 模式** — 复杂任务进入 Plan 模式设计实现方案
4. **TDD 开发** — 遵循 RED → GREEN → REFACTOR 流程
5. **代码格式化** — black + isort 格式化代码
6. **测试验证** — pytest --cov 确保覆盖率 ≥ 80%
7. **完成确认** — 运行完整的测试套件并确认通过

## Plan 模式强制约束

- 步骤必须指定命名规范（kebab-case 文件命名，snake_case 函数命名）
- 步骤必须包含类型注解和 docstring 要求
- API 设计必须遵循 RESTful 规范（如果涉及）
- 测试步骤必须遵循 TDD 顺序（先测试后实现）
- 必须包含覆盖率验证步骤

## 代码实现强制约束

### 命名规范

- 包名/目录: snake_case（如 `deep_edge_palm_reading`）
- 项目名: kebab-case（如 `deep-edge-palm-reading`）
- 文件名: kebab-case（如 `vlm-client.py`）
- 变量/函数: snake_case（如 `load_image()`）
- 类名: PascalCase（如 `VlmClient`）
- 常量: UPPER_SNAKE_CASE（如 `DEFAULT_TIMEOUT`）

### 代码质量

- 所有函数必须包含类型注解
- 所有公开函数必须包含 docstring（Args / Returns / Raises）
- 禁止使用 print() — 使用 logging 模块
- 禁止裸 except — 捕获特定异常类型
- 异常必须记录日志（logger.exception 或 logger.error）

## 任务完成强制验证

- [ ] 所有测试通过（pytest）
- [ ] 测试覆盖率 ≥ 80%（pytest --cov）
- [ ] 代码已格式化（black + isort）
- [ ] 类型注解完整
- [ ] 公开函数有 docstring
- [ ] 无 print() 语句
- [ ] 无裸 except 捕获

## 禁止事项汇总

- ❌ 禁止使用 print() 输出（使用 logger）
- ❌ 禁止使用裸 except:
- ❌ 禁止忽略类型注解
- ❌ 禁止不写 docstring
- ❌ 禁止测试依赖执行顺序
- ❌ 禁止在未通过测试的情况下提交
