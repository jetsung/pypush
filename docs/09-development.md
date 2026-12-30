# 本地开发

本页说明如何搭建开发环境、运行测试与构建文档站。任务统一写在 `justfile` 里，执行 `just` 可以列出全部任务。

## 前置环境

| 工具 | 用途 |
| :--- | :--- |
| [uv](https://docs.astral.sh/uv/) | 管理依赖与运行命令 |
| [just](https://github.com/casey/just) | 统一的项目任务入口 |
| prek | 提交前钩子，配置见 `prek.toml` |
| [zensical](https://zensical.org/) | 构建与预览文档站，安装：`uv tool install zensical` |
| [direnv](https://direnv.net/)（可选） | 进入目录时自动加载 `.envrc` 与 `.env` |

Python 版本见 `.python-version`。这些工具都可以用 [mise](https://mise.jdx.dev/) 安装。

## 常用任务

```bash
just                # 列出全部任务
just install        # 安装依赖（uv sync）
just update         # 更新依赖锁文件并同步
just hooks-install  # 安装提交前钩子，首次克隆后执行一次

just test           # 离线测试，不联网
just check          # 静态检查、格式检查与离线测试，不修改文件
just fix            # 自动修复可修复的问题并格式化
just prek           # 运行全部提交前钩子（会自动修改文件）

just docs-test      # 执行 README 与文档站各页面的 Python 示例
just docs-build     # 构建文档站到 site/
just docs-serve     # 本地预览文档站

just build          # 构建发行包到 dist/
just clean          # 清理构建产物与缓存
```

首次克隆后依次执行 `just install` 与 `just hooks-install`。

## 测试

测试基于 pytest，全部离线运行：发送经假的传输层完成，不产生真实网络调用。

```bash
just test           # 全部离线测试
just test -k bark   # 只运行名称匹配的用例
just test -x        # 首个失败即停止
```

`just test` 之后的参数原样传给 pytest。测试文件与它们覆盖的内容：

| 文件 | 覆盖 |
| :--- | :--- |
| `tests/test_provider_protocol.py`、`tests/test_message_delivery.py` | 协议：声明校验、构造、发送参数校验、结果判定 |
| `tests/test_registry.py` | 注册表与工厂：按名称创建、注册、entry point 自动发现 |
| `tests/test_builtin_providers.py` | 内置平台的声明与请求契约 |
| `tests/test_email.py`、`tests/test_transport.py`、`tests/test_smtp_transport.py` | 邮件平台与 HTTP、SMTP 传输的离线部分 |
| `tests/test_public_api.py`、`tests/test_result.py`、`tests/test_errors.py`、`tests/test_helper.py` | 包顶层导出、结果对象、异常与签名函数 |
| `tests/test_conftest.py`、`tests/test_docs.py` | 测试夹具自身的行为、README 与文档站各页面的 Python 示例可执行 |
| `tests/test_<平台>.py`（如 `tests/test_bark.py`） | 集成测试：用 `.env` 中的凭据向真实平台发送，见下文 |

公共夹具（假传输层、常用消息）在 `tests/conftest.py`，其行为由 `tests/test_conftest.py` 保证。

### 编写用例

离线用例通过 `tests/conftest.py` 的 `patched_transport` 夹具把传输层换成假实现，发送不产生真实网络调用；
`fake_transport` 是同一个假实现，可以在发送前设置响应。发出的请求记录在 `patched_transport.requests` 里：

```python
import json

from ipush import Bark


def test_bark_sends_device_key(fake_transport, patched_transport):
    fake_transport.content = b'{"code": 200}'  # Bark 以响应的 code 等于 200 判定成功

    res = Bark(token='k').send('iPush test', title='提醒')

    assert res.ok
    request = patched_transport.requests[0]
    assert request['url'] == 'https://api.day.app/push'
    body = json.loads(request['data'])
    assert body == {'title': '提醒', 'body': 'iPush test', 'device_key': 'k'}
```

邮件平台的用例使用同一个夹具：SMTP 投递记录在 `patched_transport.smtp.deliveries`，HTTP 请求与 SMTP 投递
的合并记录按发生顺序排列在 `patched_transport.deliveries`。

新增内置平台时，在 `tests/test_builtin_providers.py` 的 `BUILTIN_PROVIDERS` 列表里登记注册名、平台类与
最小凭据，共享的参数化用例会自动覆盖它；平台特有的行为另写用例。

### 集成测试

集成测试会向真实平台发送消息（包括真实发送邮件），带有 `integration` 标记，不在 `just test` 的范围内。
凭据写在仓库根目录的 `.env` 里，变量名参照 `.envrc` 模板；`.env` 已被 `.gitignore` 忽略。

```bash
just test-integration          # 全部平台，运行前会要求确认
just test-integration -k bark  # 只运行指定的平台
just --yes test-integration    # 跳过确认
```

跳过确认的 `--yes` 必须放在配方名之前，放在其后会被当作 pytest 的参数。没有配置凭据的平台会自动跳过。
`just test-integration` 会自己加载 `.env`，不依赖 direnv；使用 direnv 时，改完 `.envrc` 需要执行一次
`direnv allow`。

## 文档站点

文档源是仓库里的 `docs/`，用 [zensical](https://zensical.org/) 构建为静态站点，配置在 `zensical.toml`；
构建产物输出到 `site/`，已被 `.gitignore` 忽略。站点地址：<https://pypush.gcli.cn/>。

```bash
just docs-test                                # 执行 README 与 docs/*.md 中的 Python 示例
just docs-build                               # 构建到 site/
just docs-build --strict                      # 严格模式：断链等警告视为错误
just docs-serve                               # 本地预览，默认 http://localhost:8000
just docs-serve --dev-addr 127.0.0.1:8001     # 换一个地址
```

页面以带序号的文件名命名，序号即左侧导航顺序，例如 `docs/03-interface.md`；导航在 `zensical.toml` 的 `nav`
中按同样的顺序登记。新增或调整页面时：

1. 在 `docs/` 下新建带序号的 Markdown 文件，以一级标题开头；页面之间用相对链接互相引用，如
   `04-providers.md`。
2. 在 `zensical.toml` 的 `nav` 中登记。
3. 页面中的 Python 示例必须自包含。`just docs-test` 会把 README 与 `docs/*.md` 中的每个 `python` 代码块放在
   全新的命名空间里执行，因此每个代码块都要写全导入语句；演示异常时用 `try`/`except` 包住；凭据用占位值
   （如 `token='k'`），域名用 `example.com`。签名示意之类不是可执行代码的内容，放进不带语言标签的代码块。
4. 执行 `just docs-test` 与 `just docs-build --strict`。

文档示例在假的传输层下执行，不会真的发送消息。

### 部署

`.github/workflows/docs.yml` 在 `main` 与 `dev*` 分支上 `docs/`、`zensical.toml` 或工作流文件本身发生变更时
触发（也可以手动触发）：一次构建打包，随后发布到三个渠道。

| 渠道 | 条件 | 配置 |
| :--- | :--- | :--- |
| gh-pages 分支（GitHub Pages） | 总会执行 | 首次部署后把仓库 Settings → Pages 的来源切换到 `gh-pages` 分支；自定义域名取仓库变量 `PAGES_DOMAIN` |
| SSH 服务器 | 仓库变量 `ENABLE_SSH_DEPLOY` 为 `true` | Secrets：`SSH_HOSTNAME`、`SSH_PORT`、`SSH_USERNAME`、`SSH_KEY` |
| EdgeOne Pages | 设置了 Secret `EDGEONE_API_TOKEN` | `EDGEONE_API_TOKEN` |

未配置的渠道会被跳过。

## 提交前钩子

提交前钩子由 prek 管理，钩子清单在 `prek.toml`：ruff 检查与格式化、冲突标记、调试语句、行尾空白与文件末尾
换行。

```bash
just hooks-install   # 安装 git 钩子，首次克隆后执行一次
just prek            # 对全部已追踪文件运行钩子
```

`just prek` 只处理已被 git 追踪的文件。新增的文件先 `git add`，或者显式指定：

```bash
git ls-files --others --exclude-standard -z | xargs -0 prek run --files
```

## 底层命令

不装 just 也可以直接使用底层命令：

| 任务 | 底层命令 |
| :--- | :--- |
| `just install` | `uv sync` |
| `just test` | `uv run python -m pytest -m "not integration"` |
| `just test-integration` | 加载 `.env` 后执行 `uv run python -m pytest -m integration` |
| `just check` | `uv run ruff check . --no-fix`、`uv run ruff format --check .`，以及离线测试 |
| `just fix` | `uv run ruff check . --fix`、`uv run ruff format .` |
| `just prek` | `prek run -a` |
| `just docs-test` | `uv run python -m pytest tests/test_docs.py` |
| `just docs-build` | `zensical build --clean` |
| `just docs-serve` | `zensical serve` |
| `just build` | `uv build` |

## 代码结构速览

各模块的职责见[架构设计](01-architecture.md)。目录布局：

```text
.
├── src/ipush/         # 库源码
├── tests/             # 测试
├── docs/              # 文档站页面
├── zensical.toml      # 文档站配置
├── justfile           # 项目任务
├── prek.toml          # 提交前钩子
└── pyproject.toml     # 包元数据与工具配置
```
