# 邮件

`Email` 平台（注册名 `email`）通过标准 SMTP 发送邮件。它与其他平台遵循同一套[统一接口](03-interface.md)，
区别只有两点：服务器地址写在 `base_url` 里，投递走 SMTP 而不是 HTTP。

SMTP 协议的标准文档是 [RFC 5321](https://datatracker.ietf.org/doc/html/rfc5321)。

## 服务器地址与加密方式

服务器地址用通用配置项 `base_url` 提供，必填。协议前缀决定加密方式，不区分大小写：

| 写法 | 加密方式 | 默认端口 |
| :--- | :--- | ---: |
| `smtps://主机[:端口]` | 隐式 TLS | 465 |
| `smtp+starttls://主机[:端口]` | 连接后强制升级为 TLS，服务器不支持时发送失败 | 587 |
| `smtp://主机[:端口]` 或 `主机[:端口]` | 服务器支持 STARTTLS 时升级，否则保持明文 | 25 |

不写协议前缀时按端口推断加密方式：端口 `465` 视同 `smtps://`，端口 `587` 视同 `smtp+starttls://`，
其余端口视同 `smtp://`。

```python
from ipush import Email

# 隐式 TLS, 端口 465
Email(base_url='smtps://smtp.example.com', from_addr='alert@example.com', to='a@example.com')
# 强制 STARTTLS, 端口 587
Email(base_url='smtp+starttls://smtp.example.com', from_addr='alert@example.com', to='a@example.com')
# 无前缀: 端口 2525 视同 smtp://
Email(base_url='smtp.example.com:2525', from_addr='alert@example.com', to='a@example.com')
```

以下写法在创建实例时抛出 `ProviderConfigError`：

- 地址为空；
- 协议前缀不是上述三种，例如 `https://`；
- 不含主机名；
- 内嵌用户名或密码，例如 `smtp://user:pass@smtp.example.com`（认证信息请用 `username` 与 `password` 提供）；
- 端口不是 1 到 65535 的整数。

```python
from ipush import Email, ProviderConfigError

servers = (
    'https://smtp.example.com',
    'smtp://user:pass@smtp.example.com',
    'smtp.example.com:70000',
)
for server in servers:
    try:
        Email(base_url=server, from_addr='alert@example.com', to='a@example.com')
    except ProviderConfigError as exc:
        print(exc)
```

## 发件人与收件人

- `from_addr`（必填）：邮件地址，或 `显示名 <邮件地址>`。系统从中解析出地址作为 SMTP 信封的发件人，显示名
  保留在邮件头里；解析不出地址时抛出 `ProviderConfigError`。
- `to`（必填）：以空格、逗号或分号分隔的地址字符串，或地址列表。每个地址须形如 `用户名@域名`，否则创建实例时
  抛出 `ProviderConfigError` 并指明该片段。

```python
from ipush import Email

notify = Email(
    base_url='smtps://smtp.example.com',
    from_addr='监控中心 <alert@example.com>',
    to='a@example.com, b@example.org;c@example.net',
)
res = notify.send('iPush test')
print(res.ok)

# 列表形式也可以
notify = Email(
    base_url='smtps://smtp.example.com',
    from_addr='alert@example.com',
    to=['a@example.com', 'b@example.org'],
)
res = notify.send('iPush test')
```

## 认证

`username` 与 `password` 是可选凭据，必须成对提供：只提供其一时抛出 `ProviderConfigError`。两者都提供时在
投递前登录服务器；都不提供时不登录，适用于内网无需认证的中继。

```python
from ipush import Email

notify = Email(
    base_url='smtps://smtp.example.com',
    from_addr='alert@example.com',
    to='a@example.com',
    username='alert@example.com',
    password='p',
)
res = notify.send('iPush test', title='每日报告')
print(res.ok)
```

## 发送

发送签名与其他平台一致。支持 `text`（默认）与 `html` 两种格式；支持标题，标题即邮件主题，默认 `新消息`。

```python
from ipush import Email

notify = Email(
    base_url='smtps://smtp.example.com',
    from_addr='监控中心 <alert@example.com>',
    to='a@example.com, b@example.org',
)
res = notify.send('磁盘使用率超过 90%', title='服务告警')
print(res.ok, res.status_code)  # True 250: SMTP 应答码, 不是 HTTP 状态码

# HTML 邮件
notify.send('<b>iPush</b> html test', title='每日报告', format='html')
```

邮件以标题为 `Subject`、消息为正文，正文结尾带一个换行；主题、发件人、收件人与正文中的中文等非 ASCII 字符
会被正确编码。创建实例时的 `headers` 作为额外的邮件头，叠加在平台生成的邮件头之上：

```python
from ipush import Email

notify = Email(
    base_url='smtps://smtp.example.com',
    from_addr='alert@example.com',
    to='a@example.com',
    headers={'X-Priority': '1'},
)
notify.send('iPush test', title='紧急')
```

`markdown` 不受支持，请求时在建立连接之前抛出 `UnsupportedFormatError`：

```python
from ipush import Email, UnsupportedFormatError

notify = Email(base_url='smtp.example.com', from_addr='alert@example.com', to='a@example.com')
try:
    notify.send('**iPush** test', format='markdown')
except UnsupportedFormatError as exc:
    print(exc)  # [email] 不支持格式 'markdown', 可用格式: text, html
```

每次发送建立一个新的 SMTP 连接，投递结束即关闭；连接与交互的超时时间取 `timeout`（默认 10 秒）。同一实例
可以连续发送，每次都是相互独立的投递。

## 结果与失败

| 字段 | 邮件平台的取值 |
| :--- | :--- |
| `ok` | 服务器接受邮件数据时为 `True` |
| `status_code` | 服务器对邮件数据的 SMTP 应答码，例如 `250`；未取得应答时为 `None` |
| `data` | 恒为 `None` |
| `error` | 失败原因 |
| `exception` | 传输失败时的原始异常 |
| `response` | SMTP 应答文本 |

连接失败、超时、TLS 握手失败、认证失败、发件人或收件人被拒、邮件数据被拒，都返回 `ok=False` 的结果而不抛出
异常。其中收件人被拒时整封邮件不会发出，`exception` 指明被拒的收件人。空消息、不支持的格式等调用错误仍然以
异常抛出，且不会建立连接。

```python
from ipush import Email

notify = Email(
    base_url='smtps://smtp.example.com',
    from_addr='alert@example.com',
    to='a@example.com',
)
res = notify.send('iPush test', title='每日报告')
if not res.ok:
    print(res.error)       # 失败原因, 例如认证失败、收件人被拒
    print(res.exception)   # smtplib 的原始异常
```

## 安全规则

- **不在未加密的连接上发送凭据**。配置了 `username` 与 `password`，而连接未能升级为 TLS（例如 `smtp://`
  且服务器不支持 STARTTLS）时，不会登录，直接返回 `ok=False` 的结果，`error` 说明连接未加密。
- **证书校验默认开启**。`verify` 默认为 `True`，校验服务器证书与主机名；自签名证书等场景才设为 `False`。
- **凭据不写进地址**。`base_url` 内嵌的用户名与密码会被拒绝，认证信息只经 `username` 与 `password` 提供。
- **`proxies` 不生效**。传入不报错，连接始终直连服务器。

```python
from ipush import Email

# 自签名证书的服务器: 关闭证书校验
notify = Email(
    base_url='smtps://smtp.example.com',
    from_addr='alert@example.com',
    to='a@example.com',
    username='alert@example.com',
    password='p',
    verify=False,
)
notify.send('iPush test')
```
