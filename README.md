# iPush

向 APP、微信平台、邮箱推送通知。
遵循统一接口协议接入 **Telegram、钉钉群、飞书群、Lark 群、企业微信、Bark、Chanify、PushPlus、PushMe、Server酱 Max、Showdoc、息知、WxPusher、Alertzy、ntfy、Matrix、Notify、聚合云推、Email、Webhook**，并支持第三方平台注册。

<a href="https://pypi.org/project/ipush" target="_blank">
    <img src="https://img.shields.io/pypi/v/ipush.svg" alt="Package version">
</a>

<a href="https://pypi.org/project/ipush" target="_blank">
    <img src="https://img.shields.io/pypi/pyversions/ipush.svg" alt="Supported Python versions">
</a>

**文档**：<https://pypush.gcli.cn/> —— 从「快速开始」「统一接口」「推送平台」读起即可上手；接入自己的平台、从 0.6.0 迁移与本地开发各有专页。

---

## 使用说明

1. 安装依赖

```bash
# pip
pip install -U ipush

# uv
uv add ipush

# 从 GitHub 安装
uv add git+https://github.com/jetsung/pypush.git
```

2. 创建 `notify` 对象，并发送消息

```python
from ipush import Dingtalk

notify = Dingtalk(token='token', secret='secret')
res = notify.send('iPush test')
print(res.ok)
```

## 统一接口

所有平台遵循同一套协议，构造与发送方式完全一致：

- **构造**：仅关键字参数。凭据按平台声明命名（如 `token`、`chat_id`、`service_id`），通用配置项：`base_url`（服务地址：自建服务或 SMTP 服务器）、`timeout`（秒，默认 10）、`proxies`（仅对 HTTP 平台生效）、`verify`、`headers`。
- **发送**：`send(message, *, title=None, format=None, **options)`
  - 平台不支持 `title` 时忽略该参数，不影响发送
  - `format` 取值 `text`、`markdown`、`html`、`json`（以平台声明为准），不支持时抛出 `UnsupportedFormatError`
- **结果**：返回统一的 `PushResult`：

| 字段/方法 | 说明 |
| :--- | :--- |
| `res.ok` | 是否发送成功（HTTP 2xx 且业务判据通过；邮件平台为服务器接受邮件） |
| `res.status_code` | HTTP 状态码；邮件平台为 SMTP 应答码（未取得应答时为 `None`） |
| `res.data` | 平台返回的 JSON 数据（邮件平台为 `None`） |
| `res.error` | 失败原因 |
| `res.response` | 原始响应（邮件平台为 SMTP 应答文本） |
| `bool(res)` | 与 `res.ok` 一致 |
| `res.raise_for_error()` | 失败时抛出 `PushError` |

网络失败、超时不抛出异常，返回 `ok=False` 的结果；缺少凭据、不支持的格式等调用错误在发送前抛出异常。

## 工厂与第三方平台

```python
from ipush import Pusher, push, list_providers, register_provider, Provider, Credential

# 按名称创建实例，配置可直接来自字典
config = {'token': 'token', 'secret': 'secret'}
notify = Pusher('dingtalk', **config)
notify.send('iPush test')

# 一次性发送
push('bark', 'iPush test', token='token', title='title')

# 邮件平台：base_url 是 SMTP 服务器地址
Pusher(
    'email',
    base_url='smtp://smtp.example.com',
    from_addr='alert@example.com',
    to='a@example.com',
).send('iPush test')

# 第三方平台：实现协议并注册，无需修改 ipush 源码
@register_provider('acme')
class Acme(Provider):
    name = 'acme'
    base_url = 'https://api.acme.example'
    path = '/push'
    credentials = (Credential('token'),)

    def build_body(self, message, title, format, options):
        return {'text': message, 'key': self.token}

# 注册后即可按名称使用
Pusher('acme', token='token').send('iPush test')
```

发行包也可以声明 `ipush.providers` 组的 entry point，安装后按需自动发现。

## 邮件

Email 平台通过标准 SMTP 发送邮件，服务器地址用 `base_url`，以协议前缀表示加密方式：

| 写法 | 加密方式 | 默认端口 |
| :--- | :--- | ---: |
| `smtps://主机[:端口]` | 隐式 TLS | 465 |
| `smtp+starttls://主机[:端口]` | 强制升级为 TLS，服务器不支持时发送失败 | 587 |
| `smtp://主机[:端口]` 或 `主机[:端口]` | 服务器支持 STARTTLS 时升级，否则明文 | 25 |

不写协议前缀时，端口 `465` 视同 `smtps://`，端口 `587` 视同 `smtp+starttls://`。

```python
from ipush import Email

notify = Email(
    base_url='smtps://smtp.example.com',
    from_addr='监控中心 <alert@example.com>',
    to='a@example.com, b@example.org',
    username='alert@example.com',
    password='password',
)
res = notify.send('iPush test', title='标题')
print(res.ok, res.status_code)  # True 250（SMTP 应答码，不是 HTTP 状态码）

# 支持 'text'、'html'
notify.send('<b>iPush</b> test', title='标题', format='html')
```

- `from_addr`：邮件地址，或 `显示名 <邮件地址>`
- `to`：以空格、逗号或分号分隔的地址字符串，或地址列表
- `username` 与 `password` 须成对提供；连接未能加密时不会发送凭据，`res.ok` 为 `False`
- `headers` 作为额外的邮件头；`proxies` 对邮件平台不生效

## 支持平台

| 状态     | **国内**平台         | 官网                                                                                                             | 备注                                                                             |
| :------- | :------------------- | :--------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------- |
| ✔ **荐** | **钉钉群机器人**     | [https://open.dingtalk.com/](https://open.dingtalk.com/document/robots/customize-robot-security-settings)        |
| ✔ **荐** | **飞书群机器人**     | [https://open.feishu.cn/](https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot)                     |                                                                                  |
| ✔ **荐** | **Lark 群机器人**    | [https://open.larksuite.com/](https://open.larksuite.com/document/client-docs/bot-v3/add-custom-bot)             |                                                                                  |
| ✔ **荐** | **Bark**             | [https://day.app/2021/06/barkfaq/](https://day.app/2021/06/barkfaq/)                                             | 仅支持 `iOS`                                                                     |
| ✔        | **Chanify**          | [https://www.chanify.net/](https://www.chanify.net/)                                                             | 仅支持 `iOS`                                                                     |
| ✔ **荐** | **企业微信群机器人** | [https://developer.work.weixin.qq.com](https://developer.work.weixin.qq.com/document/path/91770?notreplace=true) |                                                                                  |
| //       | //                   | **基于微信公众号**                                                                                               | \\\\                                                                             |
| ✔        | **PushPlus**         | [https://www.pushplus.plus/](https://www.pushplus.plus/doc)                                                      |                                                                                  |
| ✔        | **Showdoc**          | [https://push.showdoc.com.cn/](https://www.showdoc.com.cn/push)                                                  |                                                                                  |
| ✔        | **息知**             | [https://xz.qqoq.net/](https://xz.qqoq.net/)                                                                     |                                                                                  |
| ✔        | **WxPusher**         | [https://wxpusher.zjiecode.com/](https://wxpusher.zjiecode.com/docs/)                                            | 微信推送；个人脚本可用极简推送 `WxPusherSpt`，无需创建应用与订阅                 |
| ✔        | **聚合云推**         | [https://tui.juhe.cn/](https://tui.juhe.cn/docs)                                                                 | 聚合推送。支持 `邮箱`、`微信公众号`、`钉钉机器人`、`WebHook`、`企业微信`、`Bark` |
| ✔        | **Server酱 Max**     | [https://max.ft07.com/](https://doc.max.ft07.com/api/)                                                           | 新一代独立 App 推送：SendKey 格式 `scx-<uid>-…`，注册名 `scmax`                  |
| ✔        | **PushMe**           | [https://push.i-i.me/](https://push.i-i.me/docs/index)                                                           | 安卓 App 推送，无需登录注册；支持自建服务器，注册名 `pushme`                      |

| 状态     | **国外**平台 | 官网                                                                              | 备注                                                                                                                                                 |
| :------- | :----------- | :-------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------- |
| ✔ **荐** | **Telegram** | [https://core.telegram.org/bots/](https://core.telegram.org/bots/api#sendmessage) | 创建[Bot](https://t.me/BotFather)后，将 Bot 添加至群组或频道，再添加[获取 ChatId 的机器人进群组](https://t.me/getmyid_bot)(可移除)，即可获得`ChatId` |
| ✔        | **Alertzy**  | [https://alertzy.app/](https://alertzy.app/)                                      |                                                                                                                                                      |
| ✔        | **ntfy**     | [https://ntfy.sh/](https://ntfy.sh/)                                             | 开源推送服务，支持[自建服务器](https://docs.ntfy.sh/install/)：用 `base_url` 指定服务器地址，可选令牌认证                                                  |
| ✔        | **Matrix**   | [https://matrix.org/](https://matrix.org/)                                     | 开放协议的聊天网络，支持[自建服务器](https://spec.matrix.org/latest/client-server-api/)：用机器人的访问令牌向房间发送，`base_url` 指定服务器地址 |
| ✔        | **Notify**   | [https://notify.dev/](https://notify.dev/docs/quickstart)                         | 安装手机 APP，复制设备 ID（`Settings -> Device ID`），输入到 [`Playground`](https://notify.dev/playground)，获取二维码，再使用手机 APP 扫描          |

| 状态 | **通用**渠道 | 协议                                                  | 备注                                                              |
| :--- | :---------- | :-------------------------------------------------- | :---------------------------------------------------------------- |
| ✔    | **Email**    | [SMTP](https://datatracker.ietf.org/doc/html/rfc5321) | 标准 SMTP，支持隐式 TLS、STARTTLS 与明文中继；格式 `text`、`html` |
| ✔    | **Webhook**  | [HTTP](https://datatracker.ietf.org/doc/html/rfc9110) | 向任意地址投递：`webhook`、`webhook-form`、`webhook-get`          |

## 从 0.6.0 迁移

1.0.0 是破坏性版本，对照下表迁移：

| 0.6.0 | 1.0.0 |
| :--- | :--- |
| `Dingtalk(token, secret)` | `Dingtalk(token=..., secret=...)` |
| `Telegram(token, chatid)` | `Telegram(token=..., chat_id=...)` |
| `notify.send(msg)` 返回 `requests.Response` | 返回 `PushResult`：`res.ok`、`res.status_code`、`res.data` |
| `res.json()['errcode'] == 0` | `res.ok` |
| `notify.setmsgtype('markdown').send(msg, title)` | `notify.send(msg, title=title, format='markdown')` |
| `settype` / `settemplate` / `setdoctype` | `send(format=...)`；`txt` 统一写作 `text` |
| `notify.seturl('https://self-hosted')` | 创建实例时传 `base_url='https://self-hosted'` |
| `PushDeer` 平台已移除 | 用 `WebhookGet` 对接 PushDeer 的 HTTP 接口（见推送平台的 Webhook 小节） |
| `from ipush.utils.fetch import Fetch` | 已移除，直接使用 `requests` |

## 开发

### 1. 前置环境

| 工具 | 用途 |
| :--- | :--- |
| [uv](https://docs.astral.sh/uv/) | 管理依赖与运行命令 |
| [just](https://github.com/casey/just) | 统一的项目任务入口 |
| prek | 提交前钩子，配置见 `prek.toml` |
| [zensical](https://zensical.org/) | 构建与预览文档站，安装：`uv tool install zensical` |
| [direnv](https://direnv.net/)（可选） | 进入目录时自动加载 `.envrc` 与 `.env` |

Python 版本见 `.python-version`。这些工具都可以用 [mise](https://mise.jdx.dev/) 安装。

### 2. 常用任务

```bash
just                # 列出全部任务
just install        # 安装依赖（uv sync）
just update         # 更新依赖锁文件并同步
just hooks-install  # 安装提交前钩子，首次克隆后执行一次

just test           # 离线测试，不联网
just check          # 静态检查、格式检查与离线测试，不修改文件
just fix            # 自动修复可修复的问题并格式化
just prek           # 运行全部提交前钩子（会自动修改文件）

just docs-test      # 校验本文档与文档站各页面的 Python 示例
just docs-build     # 构建文档站到 site/
just docs-serve     # 本地预览文档站
just build          # 构建发行包到 dist/
just clean          # 清理构建产物与缓存
```

### 3. 集成测试

集成测试会向真实平台发送消息（包括真实发送邮件）。凭据写在仓库根目录的 `.env` 里，变量名参照 `.envrc` 模板；`.env` 已被 `.gitignore` 忽略。

```bash
just test-integration          # 全部平台，运行前会要求确认
just test-integration -k bark  # 只运行指定的平台
just --yes test-integration    # 跳过确认（--yes 必须放在配方名之前）
```

没有配置凭据的平台会自动跳过。`just test-integration` 会自己加载 `.env`，不依赖 direnv；使用 direnv 时，改完 `.envrc` 需要执行一次 `direnv allow`。

### 4. 底层命令

`just` 的每个配方都对应下面的命令，不装 just 也可以直接使用：

| 任务 | 底层命令 |
| :--- | :--- |
| `just install` | `uv sync` |
| `just test` | `uv run python -m pytest -m "not integration"` |
| `just test-integration` | `uv run python -m pytest -m integration`（需先加载 `.env` 中的环境变量） |
| `just check` | `uv run ruff check . --no-fix`、`uv run ruff format --check .`，以及离线测试 |
| `just fix` | `uv run ruff check . --fix`、`uv run ruff format .` |
| `just prek` | `prek run -a` |
| `just docs-test` | `uv run python -m pytest tests/test_docs.py` |
| `just docs-build` | `zensical build --clean` |
| `just docs-serve` | `zensical serve` |
| `just build` | `uv build` |

## 仓库镜像

[MyCode](https://git.jetsung.com/jetsung/pypush) ● [AtomGit](https://atomgit.com/jetsung/pypush) ● [GitHub](https://github.com/jetsung/pypush)
