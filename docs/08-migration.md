# 从 0.6.0 迁移

1.0.0 是破坏性版本：所有平台改为[统一接口](03-interface.md)，发送结果从 `requests.Response` 变为
`PushResult`，各平台设置消息类型与地址的专有方法被移除。本页给出对照表与逐项说明。

## 变化概览

- **构造**：只接受关键字参数，凭据名以平台声明为准，例如 `Telegram` 的 `chat_id`。
- **发送**：统一为 `send(message, *, title=None, format=None, **options)`；`setmsgtype`、`settype`、
  `settemplate`、`setdoctype` 合并为 `format=`。
- **结果**：返回 `PushResult`，不再返回 `requests.Response`。
- **地址**：`seturl()` 改为创建实例时的 `base_url=`。
- **异常**：缺少凭据、不支持的格式等调用错误抛出异常；网络失败返回 `ok=False` 的结果。
- **移除**：`ipush.utils.fetch.Fetch`。

## 对照表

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

## 逐项说明

### 构造改为关键字参数

凭据按平台声明的名称提供，位置参数与写错的名称都会抛出 `TypeError`。全部平台的凭据见[推送平台](04-providers.md)。

```python
from ipush import Dingtalk, Telegram

notify = Dingtalk(token='k', secret='s')
res = notify.send('iPush test')

tg = Telegram(token='k', chat_id='c')  # 0.6.0 的 chatid 已更名为 chat_id
tg.send('iPush test')
```

### 发送与消息格式

消息类型不再用链式方法设置，改为 `send()` 的 `format=` 参数，`txt` 统一写作 `text`。各平台支持的格式以平台
声明为准：`Dingtalk`、`WeCom` 支持 `markdown`；`PushPlus`、`Juhe` 支持 `html`、`markdown`、`text`、
`json`；其余推送平台只支持 `text`，`Email` 支持 `text` 与 `html`。

```python
from ipush import Dingtalk, PushPlus

# 0.6.0: notify.setmsgtype('markdown').send(msg, title)
notify = Dingtalk(token='k')
notify.send('**iPush** test', title='提醒', format='markdown')

# 0.6.0: settemplate('txt'), 1.0.0 写作 text
PushPlus(token='k').send('iPush test', title='提醒', format='text')
```

### 结果处理

`send()` 不再返回 `requests.Response`。业务判据由 ipush 检查，`res.ok` 为真即表示 HTTP 2xx 且平台返回成功；
失败原因在 `res.error`，网络异常在 `res.exception`。

```python
from ipush import Dingtalk

res = Dingtalk(token='k').send('iPush test')
print(res.ok, res.status_code, res.data)  # 0.6.0: res.json()['errcode'] == 0

if not res.ok:
    print(res.error)
```

### 自建服务地址

`seturl()` 改为创建实例时的 `base_url=`，全部平台通用；邮件平台用一个 `base_url` 表示 SMTP 服务器地址与加密
方式，见[邮件](05-email.md)。

```python
from ipush import Bark, Email

# 0.6.0: notify.seturl('https://self-hosted')
self_hosted = Bark(token='k', base_url='https://push.example.com')
self_hosted.send('iPush test')

mail = Email(base_url='smtps://smtp.example.com', from_addr='alert@example.com', to='a@example.com')
mail.send('iPush test', title='提醒')
```

### 已移除的模块

`ipush.utils.fetch.Fetch` 已移除，需要直接发 HTTP 请求时使用 `requests`。
