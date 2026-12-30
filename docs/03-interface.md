# 统一接口

所有平台遵循同一套协议：构造方式、发送签名与结果对象完全一致。学会一个平台，其余平台只需更换类名与凭据。
本页说明这套约定的完整细节；各平台的具体差异见[推送平台](04-providers.md)，类与函数的完整签名见 [API 参考](07-api.md)。

## 创建实例

平台类只能以关键字参数创建，参数分为三类：

| 类别 | 说明 |
| :--- | :--- |
| 凭据 | 按平台声明命名，例如 `token`、`secret`、`chat_id`、`service_id`。必填凭据缺失或取值为空时抛出 `ProviderConfigError` |
| 服务地址 | `base_url`：覆盖平台的默认服务地址，用于自建服务或反向代理 |
| 请求选项 | `timeout`（秒，默认 10）、`proxies`、`verify`（默认 `True`）、`headers`，对该实例的每一次发送生效 |

```python
from ipush import Telegram

notify = Telegram(
    token='k',
    chat_id='c',
    base_url='https://tg.example.com',  # 自建反向代理
    timeout=5,
    proxies={'https': 'http://127.0.0.1:7890'},
)
res = notify.send('iPush test')
print(res.ok)  # True
```

创建实例只做校验与赋值，不建立任何连接，网络请求只在 `send()` 时发生。

!!! note "proxies 与邮件"
    `proxies` 仅对 HTTP 平台生效，对[邮件](05-email.md)平台不起作用（传入也不报错）。

凭据名或配置项写错，在创建时就会暴露，不会等到发送：

```python
from ipush import ProviderConfigError, Telegram

try:
    Telegram(token='k')  # 缺少必填凭据 chat_id
except ProviderConfigError as exc:
    print(exc)  # [telegram] 缺少必填凭据: chat_id

try:
    Telegram(token='k', chatid='c')  # 凭据名写错, 视为未知配置项
except TypeError as exc:
    print(exc)  # [telegram] 收到未知配置项: chatid
```

## 发送

所有平台的发送签名相同：

```
send(message, *, title=None, format=None, **options)
```

| 参数 | 说明 |
| :--- | :--- |
| `message` | 必填的位置参数，必须是非空字符串：不是字符串抛出 `TypeError`，空字符串或纯空白抛出 `ValueError` |
| `title` | 可选。平台支持标题时生效，省略时用平台的默认标题；平台不支持标题时被忽略，发送照常完成 |
| `format` | 可选。必须是平台声明的格式之一，否则抛出 `UnsupportedFormatError`；省略时用平台的默认格式 |
| `**options` | 平台声明的特有选项。传入未声明的选项抛出 `TypeError`，取值不在允许集合内抛出 `ValueError` |

```python
from ipush import WeCom

notify = WeCom(token='k')
notify.send('iPush test')                         # 默认格式 text
notify.send('**iPush** test', format='markdown')  # 企业微信支持 markdown
notify.send('iPush test', title='被忽略的标题')    # 企业微信不支持标题: title 被忽略, 不报错
```

内置平台中只有 `ntfy` 与 WxPusher 声明了特有选项，其余平台的 `**options` 为空；各平台的选项见[推送平台](04-providers.md)，平台如何声明选项见[第三方平台](06-factory.md)。

```python
from ipush import Ntfy

notify = Ntfy(topic='mytopic')
notify.send('iPush test', priority=4, tags='warning, skull')

try:
    notify.send('iPush test', priority=8)  # 超出 1 到 5 的范围
except ValueError as exc:
    print(exc)  # [ntfy] 选项 priority 取值 8 不在允许集合 (1, 2, 3, 4, 5) 中
```

参数校验全部发生在发送之前，校验不通过时不会发起网络请求：

```python
from ipush import WeCom

notify = WeCom(token='k')
bad_calls = (
    lambda: notify.send(''),                           # ValueError: 消息不能为空
    lambda: notify.send(123),                          # TypeError: message 必须为字符串
    lambda: notify.send('iPush test', format='html'),  # UnsupportedFormatError: 不支持的格式
    lambda: notify.send('iPush test', sound='bell'),   # TypeError: 未声明的选项
)
for bad_call in bad_calls:
    try:
        bad_call()
    except (TypeError, ValueError) as exc:
        print(type(exc).__name__, exc)
```

## 结果对象

`send()` 返回 `PushResult`，字段如下：

| 字段 | 说明 |
| :--- | :--- |
| `ok` | 是否成功：HTTP 状态为 2xx 且平台的业务成功判据成立；[邮件](05-email.md)平台为服务器接受邮件 |
| `provider` | 平台注册名，例如 `wecom` |
| `status_code` | HTTP 状态码；邮件平台为 SMTP 应答码；未取得响应时为 `None` |
| `data` | 平台返回的 JSON 对象；响应不是 JSON 对象时为 `None`，邮件平台恒为 `None` |
| `error` | 失败原因；成功时为 `None` |
| `exception` | 传输失败（网络错误、超时等）时的原始异常；其余情况为 `None` |
| `response` | 原始 HTTP 响应；邮件平台为 SMTP 应答文本；未取得响应时为 `None` |

结果的真值与 `ok` 一致。`raise_for_error()` 在失败时抛出 `PushError`，成功时返回结果自身：

```python
from ipush import WeCom

res = WeCom(token='k').send('iPush test')
print(bool(res), res.provider, res.status_code)  # True wecom 200
print(res.raise_for_error() is res)              # True: 成功时原样返回, 便于链式调用
```

## 异常与结果的边界

| 情形 | 表现 | 举例 |
| :--- | :--- | :--- |
| 调用错误 | 发送前抛出异常，不发起网络请求 | 缺少必填凭据、未知配置项、空消息、不支持的格式、未声明的选项 |
| 发送失败 | 返回 `ok=False` 的 `PushResult`，不抛出异常 | 连接失败、超时、HTTP 状态非 2xx、平台返回业务失败 |

网络错误时 `status_code` 与 `response` 为 `None`，`exception` 保留原始异常；HTTP 非 2xx 时 `error` 形如
`HTTP 404`；HTTP 成功但业务判据不成立时 `error` 指出未满足的判据。两类失败可以这样区分处理：

```python
from ipush import WeCom

res = WeCom(token='k').send('iPush test')
if not res.ok:
    if res.exception is not None:
        print('网络错误:', type(res.exception).__name__, res.error)
    else:
        print('平台拒绝:', res.status_code, res.error, res.data)
```

## 实例复用

实例可以反复使用，每次发送的标题、格式与选项互不影响，不会残留到后续发送：

```python
from ipush import Dingtalk

notify = Dingtalk(token='k', timeout=5)
notify.send('第一条', title='告警', format='markdown')
notify.send('第二条')  # 回到默认标题与默认格式 text
```

每次发送是一次独立的请求；创建实例时的 `timeout`、`proxies`、`verify` 与 `headers` 应用于该实例的每一次发送。
