# iPush

iPush 是一个 Python 推送通知库：用同一套接口向 APP、即时通讯群机器人和邮箱发送消息。
内置 Telegram、钉钉群、飞书群、Lark 群、企业微信群、Bark、Chanify、PushPlus、
PushMe、Showdoc、息知、WxPusher、Alertzy、ntfy、Matrix、Notify、聚合云推、Webhook 与 Email 共 23 个平台，并支持接入第三方平台。

```python
from ipush import Dingtalk

notify = Dingtalk(token='k', secret='s')
res = notify.send('Hello from iPush', title='部署完成')
print(res.ok)  # True
```

## 能力一览

- **统一接口**：所有平台的构造与发送方式完全一致。凭据按名称以关键字参数提供，
  `send(message, *, title=None, format=None, **options)` 一次调用完成发送，返回统一的
  `PushResult`。
- **声明式接入**：平台以类属性声明注册名、服务地址、凭据、消息格式、标题支持、请求编码与
  成功判据，只需实现请求体构建钩子 `build_body`；序列化、请求头与结果判定由协议统一承担。
- **工厂与注册表**：按名称创建平台（`Pusher`）、一次性发送（`push`）、列出平台
  （`list_providers`）、注册第三方平台（`register_provider`），也支持通过 entry point
  自动发现。
- **清晰的错误边界**：调用错误（缺少凭据、不支持的格式）在发送前以异常抛出；网络失败与
  平台返回的业务失败返回 `ok` 为假的结果，不抛出异常。
- **不止 HTTP**：Email 平台经标准 SMTP 投递，支持隐式 TLS、STARTTLS 与明文中继。

## 支持的平台

| 分类 | 平台 |
| :--- | :--- |
| 国内 | 钉钉群机器人、飞书群机器人、Lark 群机器人、企业微信群机器人、PushPlus、PushMe、Server酱 Max、Showdoc、息知、WxPusher、聚合云推 |
| 国外 | Telegram、Bark、Chanify、Alertzy、ntfy、Matrix、Notify |
| 通用 | Webhook（HTTP）、Email（SMTP） |

各平台的凭据、消息格式与请求细节见[推送平台](04-providers.md)与[邮件](05-email.md)。

## 阅读路径

| 我想…… | 看这里 |
| :--- | :--- |
| 尽快发出第一条消息 | [快速开始](02-getting-started.md) |
| 了解构造、发送、结果与异常的约定 | [统一接口](03-interface.md) |
| 查某个平台的凭据与格式 | [推送平台](04-providers.md)、[邮件](05-email.md) |
| 按名称创建平台，或接入自己的平台 | [工厂与第三方平台接入](06-factory.md) |
| 查类、函数与字段的完整签名 | [API 参考](07-api.md) |
| 从 0.6.0 升级到 1.0.0 | [从 0.6.0 迁移](08-migration.md) |
| 了解代码结构与一次发送的流程 | [架构设计](01-architecture.md) |
| 搭建开发环境、运行测试与构建文档 | [本地开发](09-development.md) |
