# 架构设计

iPush 是一个单包库，分层很薄：平台只描述自己的差异，通用流程集中在协议基类里，网络 I/O 全部收口在传输层。
本页说明各层的职责、一次发送经过的步骤，以及代码的位置。

## 分层

| 层 | 模块 | 职责 |
| :--- | :--- | :--- |
| 协议 | `ipush/_provider.py` | `Provider` 基类与 `Credential`、`Option` 声明：类定义时校验声明，负责构造校验、发送参数校验、序列化与结果判定 |
| 注册表 | `ipush/_registry.py` | 按名称查找与创建平台：`Pusher`、`push`、`register_provider`、`get_provider`、`list_providers`，以及 entry point 的惰性发现 |
| 传输 | `ipush/_transport.py` | 与协议解耦的网络 I/O：`RequestsTransport`（HTTP）与 `SmtpTransport`（SMTP），返回与具体库无关的响应快照 |
| 结果与异常 | `ipush/result.py`、`ipush/errors.py` | `PushResult` 与异常层次 |
| 内置平台 | `ipush/provider/` | 22 个平台类，以类属性声明与 `build_body` 为主（`Email`、`Matrix`、`Ntfy`、`Webhook`、`WxPusher` 另有少量平台特有的校验与钩子）；`ipush/provider/__init__.py` 集中注册 |
| 包入口 | `ipush/__init__.py` | 导出公共 API |

依赖方向是单向的：内置平台 → 协议 → 传输，注册表只认识协议。平台模块不导入 `requests` 或 `smtplib`，
更换传输实现不影响任何平台代码。

## 一次发送的流程

以 `Dingtalk(token='k').send('你好', title='提醒')` 为例：

1. **创建实例**。`Provider.__init__` 拆出通用配置项（`base_url`、`timeout`、`proxies`、`verify`、`headers`），
   拒绝未知配置项，检查必填凭据后把凭据存为同名实例属性。此步不产生网络 I/O。
2. **校验发送参数**。`send()` 检查消息的类型与空白、格式是否在 `formats` 中、选项是否已声明且取值合法；
   不通过时抛出异常，不发起请求。
3. **解析默认值**。确定实际生效的格式、标题与选项；不支持标题的平台得到空标题。
4. **构建请求体**。调用平台的 `build_body(message, title, format, options)`，得到请求体的字段映射。
5. **分流**。`channel` 不是 `http` 的平台在此把字段映射交给 `deliver(body)`，由平台自行投递并返回结果；
   内置平台中只有 `Email` 走这条路。
6. **构建请求**。拼接地址（`base_url` 与 `path`，路径中的 `{凭据名}` 占位符以凭据值填充）；叠加请求头
   （协议默认的 `User-Agent` 与 `Content-Type`，然后是调用方的 `headers`，最后是平台的 `build_headers()`）；
   追加 `build_query()` 给出的查询参数；按 `encoding` 把请求体序列化为 JSON 或表单。HTTP 方法为 `GET` 或
   `HEAD` 时不序列化请求体，请求头也不带 `Content-Type`，请求体的字段映射改为查询参数。
7. **传输**。经 HTTP 传输层发出请求；网络异常在这里被转换为 `ok=False` 的结果。
8. **判定结果**。HTTP 状态非 2xx 记为失败（`error` 形如 `HTTP 404`）；否则调用 `is_success(data)` 检查
   业务判据，不满足同样记为失败；全部通过才返回 `ok=True`。

## 投递通道

平台用类属性 `channel` 声明投递方式，默认为 `'http'`：

- **HTTP**：协议完成从构建请求到判定结果的全部步骤，平台只需返回请求体的字段映射。
- **其他通道**：协议在构造校验与发送参数校验之后，把 `build_body` 返回的字段映射原样交给平台的
  `deliver(body)`，不发起 HTTP 请求，也不做序列化；`deliver()` 的返回值就是发送结果。

`deliver()` 有两条约定：声明了非 HTTP 通道却没有实现它的类，在类定义时抛出 `TypeError`；传输失败必须
转换为 `ok=False` 的 `PushResult`，不能以异常抛出。内置的 `Email` 平台声明 `channel = 'smtp'`，在
`deliver()` 中把消息封装成 MIME 邮件后交给 SMTP 传输层，详见[邮件](05-email.md)。

HTTP 通道的平台不得覆盖 `deliver()`，否则类定义时抛出 `TypeError`。

## 内置平台的声明

内置平台集中在 `ipush/provider/` 下，一个平台一个模块。下面是 `ipush/provider/bark.py` 的全部内容——
一个平台类就是“一组类属性声明”加“一个 `build_body`”：

```python
from ipush import Credential, Provider


class Bark(Provider):
    name = 'bark'
    base_url = 'https://api.day.app'
    path = '/push'
    credentials = (Credential('token'),)
    supports_title = True
    default_title = '新消息'
    success = ('code', 200)

    def build_body(self, message, title, format, options):
        return {'title': title, 'body': message, 'device_key': self.token}


print(Bark(token='k').send('你好', title='提醒'))
```

各声明的含义：

| 声明 | 作用 |
| :--- | :--- |
| `name` | 注册名，`Pusher(name)` 按它查找平台 |
| `base_url`、`path`、`method` | 请求地址与方法（默认 `POST`；`GET` 与 `HEAD` 时字段映射改为查询参数）；`path` 可含 `{凭据名}` 占位符 |
| `encoding` | 请求体编码为 JSON 或表单，`Content-Type` 随之确定 |
| `credentials` | 凭据的名称与是否必填，构造时按它校验并存为实例属性 |
| `formats`、`default_format` | 支持的消息格式与默认格式，发送时校验 `format` |
| `supports_title`、`default_title` | 是否支持标题与默认标题 |
| `options` | 特有发送选项的名称、默认值与允许取值；内置平台中 `ntfy` 与 WxPusher 声明了选项 |
| `success` | 业务成功判据 `(响应字段, 期望值)`；为空时只看 HTTP 2xx |
| `channel` | 投递通道 |

声明在类定义时（`__init_subclass__`）校验：注册名缺失或非法、格式集合为空、默认格式不在集合内、编码非法、
支持标题却没有默认标题、凭据名或选项名不是 snake_case、与保留名冲突或重复声明、通道与 `deliver()` 不匹配。
错误在导入期暴露，而不是等到实例化或发送。

内置平台在 `ipush/provider/__init__.py` 的 `BUILTIN_PROVIDERS` 清单里集中注册，不采用“定义即注册”的隐式机制。

## 扩展点

| 想定制什么 | 怎么做 |
| :--- | :--- |
| 接入新平台 | 继承 `Provider`，声明类属性并实现 `build_body`，用 `register_provider` 注册，见[工厂与第三方平台接入](06-factory.md) |
| 凭据放在请求头或查询参数 | 覆盖 `build_headers()` 或 `build_query()`：Notify 把凭据放进 `Authorization` 请求头，钉钉把 `token` 作为 `access_token` 查询参数 |
| 需要签名 | 在钩子内自行计算，协议不要求实现任何签名方法：钉钉的加签在 `build_query()` 里计算，飞书与 Lark 的 `timestamp` 与 `sign` 写进请求体 |
| 地址规则特殊 | 默认 `build_url()` 拼接 `base_url` 与 `path`；Chanify、Telegram、Showdoc、息知在 `path` 里用 `{token}` 占位符把凭据放进路径，更特殊的规则覆盖 `build_url()` |
| 成功判定不是“字段等于某值” | 覆盖 `is_success(data)`：Notify 检查 `notification_id` 非空 |
| 非 HTTP 的投递方式 | 声明 `channel` 并实现 `deliver(body)` |
| 替换网络实现 | `Provider.http` 与 `Provider.smtp` 是类属性；测试套件以假的传输实现替换它们，发送不产生真实网络调用 |

## 模块速览

```text
src/ipush/
├── __init__.py        # 公共 API 导出
├── _provider.py       # Provider 协议、Credential、Option
├── _registry.py       # 注册表与工厂
├── _transport.py      # HTTP 与 SMTP 传输
├── result.py          # PushResult
├── errors.py          # 异常层次
├── _version.py        # 版本号
├── utils/
│   └── helper.py      # 钉钉、飞书、Lark 共用的签名函数
└── provider/          # 内置平台，一个平台一个模块
    ├── __init__.py    # 集中注册内置平台
    ├── alertzy.py
    ├── …
    └── xizhi.py
```

带下划线前缀的模块（`_provider`、`_registry`、`_transport`）是内部实现，公共 API 一律从 `ipush` 顶层导入。
