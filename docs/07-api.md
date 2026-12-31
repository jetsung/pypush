# API 参考

`ipush` 包顶层导出的全部对象。行为细节见[统一接口](03-interface.md)与[工厂与第三方平台接入](06-factory.md)。

## 平台类

23 个内置平台类，均可从 `ipush` 顶层导入。构造方式一致：只接受关键字参数，凭据按平台声明命名。

| 类 | 注册名 | 凭据（带 `?` 的为可选） | 格式（首项为默认） | 标题 | 说明 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `Alertzy` | `alertzy` | `token` | `text` | 支持 | |
| `Bark` | `bark` | `token` | `text` | 支持 | 仅 iOS |
| `Chanify` | `chanify` | `token` | `text` | 不支持 | 仅 iOS |
| `Dingtalk` | `dingtalk` | `token`、`secret?` | `text`、`markdown` | 支持 | 钉钉群机器人 |
| `Email` | `email` | `from_addr`、`to`、`username?`、`password?` | `text`、`html` | 支持 | 经 SMTP 投递，见[邮件](05-email.md) |
| `Feishu` | `feishu` | `token`、`secret?` | `text` | 不支持 | 飞书群机器人 |
| `Juhe` | `juhe` | `token`、`service_id` | `text`、`html`、`markdown`、`json` | 支持 | 聚合云推 |
| `Lark` | `lark` | `token`、`secret?` | `text` | 不支持 | Lark 群机器人，`Feishu` 的子类 |
| `Matrix` | `matrix` | `token`、`room_id` | `text`、`html` | 不支持 | 经 Matrix 客户端-服务端 API 发送到房间；`base_url` 必填 |
| `Notify` | `notify` | `token`、`user_id` | `text` | 支持 | |
| `Ntfy` | `ntfy` | `topic`、`token?`、`username?`、`password?` | `text`、`markdown` | 支持 | 默认标题为空；声明了发送选项，见[推送平台](04-providers.md) |
| `PushMe` | `pushme` | `push_key?`、`temp_key?` | `text`、`markdown`、`html`、`url` | 支持 | PushMe 安卓 App 推送；`push_key` 与 `temp_key` 至少提供其一，支持自建服务器；声明了发送选项，见[推送平台](04-providers.md) |
| `PushPlus` | `pushplus` | `token` | `html`、`markdown`、`text`、`json` | 支持 | 默认格式为 `html` |
| `SCMax` | `scmax` | `sendkey` | `text`、`markdown` | 支持 | Server酱 Max；地址由 SendKey 推导 |
| `Showdoc` | `showdoc` | `token` | `text` | 支持 | |
| `Telegram` | `telegram` | `token`、`chat_id` | `text` | 不支持 | |
| `Webhook` | `webhook` | `params?` | `text` | 支持 | 向任意地址 POST JSON；`base_url` 必填，默认标题为空 |
| `WebhookForm` | `webhook-form` | `params?` | `text` | 支持 | 向任意地址 POST 表单；`base_url` 必填，默认标题为空 |
| `WebhookGet` | `webhook-get` | `params?` | `text` | 支持 | 以 GET 向任意地址投递，参数进查询串；`base_url` 必填，默认标题为空 |
| `WeCom` | `wecom` | `token` | `text`、`markdown` | 不支持 | 企业微信群机器人 |
| `WxPusher` | `wxpusher` | `app_token`、`topic_ids?`、`uids?` | `text`、`html`、`markdown` | 支持 | 默认标题为空；`topic_ids` 与 `uids` 至少提供其一；声明了发送选项，见[推送平台](04-providers.md) |
| `WxPusherSpt` | `wxpusher-spt` | `spt`、`spt_list?` | `text`、`html`、`markdown` | 支持 | WxPusher 极简推送；默认标题为空 |
| `Xizhi` | `xizhi` | `token` | `text` | 支持 | 息知，默认标题为空 |

“标题：支持”的平台，未提供 `title` 时使用默认标题 `新消息`（`Xizhi`、`Ntfy`、`WxPusher`、`WxPusherSpt` 与 Webhook 三个平台的默认标题为空）。

每个平台类还接受通用配置项 `base_url`、`timeout`、`proxies`、`verify`、`headers`，并提供统一的发送方法：

```
send(message, *, title=None, format=None, **options) -> PushResult
```

```python
from ipush import Bark

res = Bark(token='k').send('iPush test', title='提醒')
print(res.ok)
```

各平台的凭据获取方式与请求细节见[推送平台](04-providers.md)。

## 协议

### `Provider`

所有平台类的抽象基类。第三方平台继承它接入，步骤见[实现协议](06-factory.md)。

由平台声明的类属性：

| 属性 | 类型 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- |
| `name` | `str` | 必填 | 注册名，只允许小写字母、数字、连字符与下划线 |
| `base_url` | `str` | `''` | 默认服务地址 |
| `path` | `str` | `''` | 接口路径，可含 `{凭据名}` 占位符 |
| `method` | `str` | `'POST'` | HTTP 方法，不区分大小写；为 `GET` 或 `HEAD` 时不发送请求体，请求体钩子返回的字段映射改为查询参数 |
| `encoding` | `str` | `'json'` | 请求体编码：`'json'` 或 `'form'` |
| `credentials` | `tuple[Credential, ...]` | `()` | 凭据声明 |
| `formats` | `tuple[str, ...]` | `('text',)` | 支持的消息格式，首项为默认格式，不能为空 |
| `default_format` | `str` | `formats[0]` | 默认格式 |
| `supports_title` | `bool` | `False` | 是否支持标题 |
| `default_title` | `str` 或 `None` | 无 | 默认标题；声明 `supports_title = True` 时必须声明，允许为空 |
| `options` | `tuple[Option, ...]` | `()` | 特有发送选项的声明 |
| `success` | `tuple[str, Any]` 或 `None` | `None` | 业务成功判据 `(响应字段, 期望值)`；为 `None` 时以 HTTP 2xx 为成功 |
| `channel` | `str` | `'http'` | 投递通道 |

实例成员：

| 成员 | 说明 |
| :--- | :--- |
| `send(message, *, title=None, format=None, **options)` | 发送消息，返回 `PushResult` |
| `build_body(message, title, format, options)` | **唯一必须实现的方法**：返回请求体的字段映射 |
| `build_url()` | 默认拼接 `base_url` 与 `path`，可覆盖 |
| `build_headers()` | 平台自定义请求头，默认返回 `{}`，可覆盖 |
| `build_query(options)` | 查询参数，默认返回 `{}`，可覆盖 |
| `is_success(data)` | 业务成功判定，默认按 `success` 声明，可覆盖 |
| `deliver(body)` | 非 HTTP 通道的投递钩子，返回 `PushResult` |

声明在类定义时校验，错误在导入期暴露。以下情况抛出 `ValueError`：注册名非法、格式集合为空、默认格式不在格式集合内、
编码非法、支持标题却没有声明默认标题、凭据名或选项名不是 snake_case、与保留名冲突或重复声明。以下情况抛出
`TypeError`：缺少注册名、注册名不是字符串、非 HTTP 通道却未实现 `deliver()`、HTTP 通道却覆盖了 `deliver()`。

### `Credential`

```
Credential(name: str, required: bool = True)
```

凭据声明。`name` 须为 snake_case；`required=False` 表示可选凭据，未提供时平台读取到 `None`。

### `Option`

```
Option(name: str, default=None, choices=None)
```

发送选项声明。`default` 为默认值；`choices` 给出允许取值的集合，`None` 表示不限制。
选项名不能与凭据名、通用配置项或 `send()` 的固定参数重名。

```python
from ipush import Credential, Option

credentials = (Credential('token'), Credential('secret', required=False))
options = (Option('sound', default='bell', choices=('bell', 'none')),)
print(credentials[1].required, options[0].default)  # False bell
```

## 工厂与注册

| 名称 | 签名 | 说明 |
| :--- | :--- | :--- |
| `Pusher` | `Pusher(name, **config) -> Provider` | 按名称创建平台实例，配置校验与直接实例化一致 |
| `push` | `push(name, message, **kwargs) -> PushResult` | 创建实例并立即发送；`kwargs` 中属于构造配置的键用于创建实例，其余键传给 `send()` |
| `get_provider` | `get_provider(name) -> type[Provider]` | 按名称返回平台类；名称未注册时抛出 `UnknownProviderError` |
| `list_providers` | `list_providers() -> list[str]` | 返回全部已注册平台的名称，按字典序排序 |
| `register_provider` | `register_provider(name, cls=None, *, override=False)` | 注册平台类，可直接调用或作为类装饰器；名称已占用时抛出 `ValueError`，传入 `override=True` 则替换 |

平台名称不区分大小写，连字符与下划线等价：`'WxPusher'` 指向 `wxpusher`，注册名为 `my-push` 的第三方平台也可以用 `my_push` 查到。

```python
from ipush import Pusher, get_provider, list_providers, push

print(len(list_providers()))  # 17: 内置平台
print(get_provider('WxPusher') is get_provider('wxpusher'))  # True: 名称不区分大小写

notify = Pusher('bark', token='k')
res = push('bark', 'iPush test', token='k', title='提醒')  # token 创建实例, title 传给 send()
print(res.ok)  # True
```

## 结果

### `PushResult`

`send()` 与 `push()` 的返回值。

| 字段 | 类型 | 说明 |
| :--- | :--- | :--- |
| `ok` | `bool` | 是否成功，默认 `False` |
| `provider` | `str` | 平台注册名 |
| `status_code` | `int` 或 `None` | HTTP 状态码或 SMTP 应答码；未取得响应时为 `None` |
| `data` | `Any` | 平台返回的 JSON 对象；不是 JSON 对象时为 `None` |
| `error` | `str` 或 `None` | 失败原因 |
| `exception` | `Exception` 或 `None` | 传输失败时的原始异常 |
| `response` | `Any` | 原始 HTTP 响应；邮件平台为 SMTP 应答文本 |

| 成员 | 说明 |
| :--- | :--- |
| `bool(res)` | 与 `res.ok` 一致 |
| `res.raise_for_error() -> PushResult` | 失败时抛出 `PushError`，成功时返回结果自身 |

```python
from ipush import PushResult

res = PushResult(ok=True, provider='bark', status_code=200)
print(res)                            # PushResult(provider='bark', ok=True, status_code=200, error=None)
print(bool(res))                      # True
print(res.raise_for_error() is res)   # True
```

## 异常

全部继承自 `PushError`。调用错误以异常抛出，发送失败以结果返回。

| 异常 | 同时继承 | 何时抛出 |
| :--- | :--- | :--- |
| `PushError` | `Exception` | 全部 ipush 异常的基类；`raise_for_error()` 在发送失败时抛出 |
| `ProviderConfigError` | `ValueError` | 创建实例时缺少必填凭据、凭据取值为空；[邮件](05-email.md)平台的服务器地址、发件人、收件人或认证参数不合法 |
| `UnsupportedFormatError` | `ValueError` | 请求了平台未声明的消息格式，信息中列出可用格式 |
| `UnknownProviderError` | `LookupError` | 按名称查找的平台未注册，信息中列出可用平台 |

```python
from ipush import PushError, UnknownProviderError, get_provider

try:
    get_provider('nonexistent')
except UnknownProviderError as exc:
    print(exc)  # 未注册的平台 'nonexistent', 可用平台: alertzy, bark, ...
    print(isinstance(exc, PushError))  # True
```

空消息、非字符串消息、未知配置项与未声明的选项抛出 Python 内置的 `TypeError` 或 `ValueError`，不属于上表。

## 版本

`__version__` 是当前安装的 ipush 版本号（字符串），与平台类的 `name` 一样从包顶层导入。

```python
import ipush

print(ipush.__version__)  # 例如 1.0.0
```
