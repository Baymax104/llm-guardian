# 仓库指南

## 项目结构与模块组织
`app/` 为 FastAPI 后端。HTTP 路由放在 `app/api/v1/`，业务逻辑放在 `app/services/`，数据访问放在 `app/repositories/`，ORM 模型放在 `app/models/`，Pydantic schema 放在 `app/schemas/`，框架装配与基础设施放在 `app/core/` 与 `app/settings/`。后端测试位于 `app/tests/`。

依赖注入统一使用 `app/core/container.py` 中的 dependency-injector 容器：repository 与 service 均以 Singleton 提供并在构造函数中注入依赖；路由端点通过 `Annotated[XxxService, Depends(Provide[Container.xxx])]` + `@inject` 获取实例。禁止重新引入模块级手动实例化的单例出口。

`migrations/` 存放已提交的 Aerich schema 历史。`migrations/models/*.py` 应视为版本控制的应用代码，而非可丢弃的本地产物。

`web/` 为 Vite + React 前端。API 客户端放在 `web/src/api/`，可复用 UI 组件放在 `web/src/components/`，路由页面放在 `web/src/pages/`，导航配置放在 `web/src/router/`，共享工具放在 `web/src/utils/` 或 `web/src/hooks/`。静态资源放在 `web/public/` 或 `web/src/assets/`。入口文件：后端操作为 `app/cli.py`，ASGI 应用为 `app/asgi.py`，客户端为 `web/src/main.jsx`。

## 构建、测试与开发命令
后端：
- `uv sync` 安装 Python 依赖（包含 `pytest`）。
- `uv run python -m app bootstrap` 应用已提交的迁移、播种基线数据并刷新 API 元数据，用于初始化全新环境。
- `uv run python -m app db upgrade` 仅应用已提交的 schema 迁移。
- `uv run python -m app serve` 在 `http://localhost:9999` 启动 Granian/FastAPI。

前端：
- `cd web && pnpm install` 安装 UI 依赖。
- `cd web && pnpm dev` 启动 Vite 开发服务器。
- `cd web && pnpm build` 构建生产包。
- `cd web && pnpm lint` 运行 ESLint。

测试：
- `uv run python -m pytest app/tests` 运行后端测试套件。
- `uv run python -m pytest app/tests/test_log_system.py` 仅运行日志系统回归检查。

## Python 调用规范
- **禁止直接调用 `python`、`pip`、`pytest` 等命令**，必须通过 `uv run` 在项目虚拟环境中执行，例如 `uv run python -m pytest app/tests`、`uv run python -m app serve`。
- 安装或移除依赖使用 `uv add` / `uv remove`，禁止使用 `pip install`。
- 一次性脚本也须通过 `uv run python <script.py>` 运行，确保解释器与依赖版本和项目一致。

## 编码风格与命名约定
Python 使用 4 空格缩进，仓库已配置 Black、Ruff 和 isort，行宽 120 字符。模块、函数、变量使用 `snake_case`。路由、service、schema 的命名按功能保持对齐。

修改 `app/models/` 中的 Tortoise 模型时，必须在同一次变更中生成并提交对应的 Aerich 迁移到 `migrations/models/`。不得依赖本地自动创建的数据库或未提交的迁移状态。

React 代码使用 ES modules、函数式组件、2 空格缩进，现有文件不写分号。组件与页面文件夹使用 `PascalCase`（如 `UserManagement/`），hooks 与工具函数使用 `camelCase`，文件夹聚合相关代码时以 `index.jsx` 作为功能入口文件。

## 测试指南
自动化覆盖率目前较低：未配置前端测试运行器或覆盖率阈值。后端测试添加在 `app/tests/test_*.py`，保持确定性，并以 pytest 兼容风格编写，确保可通过 `uv run python -m pytest app/tests` 运行。涉及 schema 变更时，须验证生成的迁移，并在发起 PR 前至少对本地数据库执行一次 `uv run python -m app db upgrade`。UI 改动至少运行 `pnpm lint` 与 `pnpm build`。

Mock 策略：service 与 repository 已由容器 Singleton 提供，测试中优先使用 `patch.object(container.xxx_service().依赖属性, ...)`，保证与被测代码使用同一实例；不要 patch 单例字符串路径。

### 单元测试与接口测试的职责边界
- `app/tests/` 单元测试只验证单元级行为（service 方法、schema 校验、工具函数等），通过 `patch.object` mock 掉数据库与外部依赖，**不得在单元测试中启动服务、发真实 HTTP 请求做完整接口测试**。
- 完整接口测试（端到端 HTTP 调用、请求/响应契约、鉴权链路、多接口业务流程）统一使用 Apifox 管理，不要向 pytest 中添加 TestClient/httpx 集成测试。

### Apifox 接口测试规范
本项目接口测试统一托管在 Apifox（项目 ID `8788214`，环境「本地开发」ID `48743747`，base-url `http://localhost:9999`），通过 apifox-cli 操作：

- OpenAPI spec 导出（无需启动服务）：
  ```bash
  uv run python -c "from app.application import create_app; import json; print(json.dumps(create_app().openapi()))" > openapi.json
  ```
  导出后走质量门禁（paths/operations/schemas/requestBody 覆盖率）再 `apifox import --project 8788214 --format openapi --file openapi.json`。
- 新增/修改接口后，应同步刷新 Apifox 接口定义（重新导出导入），保持与代码一致。
- 测试用例创建走标准写入流程：`apifox cli-schema get test-case-create` → 构造 JSON（**必须带 categoryId**，否则客户端不显示；requestBody 用 `data` 字段传 JSON 字符串，非 `rawData`）→ `apifox cli-schema validate test-case-create --file x.json` → `apifox test-case create`。
- 运行接口测试（`--test-case` 必须显式传值，不能省略参数名）：
  ```bash
  uv run python -m app serve   # 先起后端（另一终端或后台）
  apifox run --test-case <id> --project 8788214 --environment 48743747 --reporters cli,json --out-dir apifox-reports
  ```
- 测试完毕终止后端时，必须杀整棵进程树：`taskkill //PID <pid> //F //T`，并验证子进程消失、端口不再 LISTENING。

## 提交与 Pull Request 指南
提交信息使用带 emoji 前缀的英文 Conventional Commit 格式。推荐格式为 `<emoji> <type>(<scope>): <imperative summary>`，例如 `🍒 feat(core): add bootstrap runtime`、`♻️ refactor(auth): simplify session flow`、`📦 build(deps): update vite vendor split`。

`type` 保持小写，`scope` 尽量简短且小写，摘要使用英文祈使语气。

PR 应说明变更内容，注明迁移或 `.env` 影响，关联相关 issue，UI 更新需附截图。提交前审查生成的迁移；优先新增迁移而非重写可能已在其他环境应用的迁移历史。

## 安全与配置提示
本地环境将 `.env.example` 复制为 `.env`。不要提交密钥、本地数据库文件或临时缓存。Aerich 迁移文件需要提交，但 `db.sqlite3` 等本地 SQLite 数据库产物不得纳入版本控制。初始管理员账号由 `INITIAL_ADMIN_USERNAME` 与 `INITIAL_ADMIN_PASSWORD` 控制。

### 浏览器自动化测试规范（playwright-cli）

页面级复现与 UI 冒烟测试统一使用 `playwright-cli`，**禁止使用 agent-browser**（其 daemon 架构在 Windows 下存在 stdout 管道句柄继承竞态，命令会间歇性挂住）。

标准流程：

```bash
uv run python -m app serve        # 后端 9999（后台启动时记录 PID）
cd web && pnpm dev                # 前端 5173
playwright-cli open http://localhost:5173/login
playwright-cli find "登录"        # 定位元素拿 ref
playwright-cli fill <ref> "admin"
playwright-cli fill <ref> "Admin@123" --submit
playwright-cli goto http://localhost:5173/proxies
playwright-cli console error      # 断言无 console error
playwright-cli close
```

- 元素定位用 `snapshot`/`find` 输出的 ref（eN）；快照与 console 日志自动落盘在运行目录 `.playwright-cli/`（已加入 .gitignore）。
- 测试前先从 `.env` 读取登录凭据。本工作区的本地默认初始管理员凭据为 `admin` / `Admin@123`（除非 `.env` 已修改）。若 `INITIAL_ADMIN_PASSWORD` 留空，首次 bootstrap 会生成一次性密码，应在开发环境之外轮换。
- 测试完毕必须完整清理：`playwright-cli close` 关浏览器；后端/前端用 `taskkill //PID <pid> //F //T` 杀整棵进程树，并验证子进程消失、9999/5173 端口不再 LISTENING。
