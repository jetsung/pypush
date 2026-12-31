# 推送平台

内置 23 个平台：22 个经 HTTP 调用的推送服务，加上 1 个经 SMTP 投递的邮件平台（注册名 `email`，
凭据与用法见[邮件](05-email.md)）。
全部平台遵循[统一接口](03-interface.md)，用法只在类名、凭据与支持的格式上有所不同。
本页先汇总差异，再逐个说明接入要点；请求字段仅供排查问题时参考，正常使用无需关心。

## 总览

**类、注册名与凭据**

| 类 | 注册名 | 必填凭据 | 可选凭据 |
| :--- | :--- | :--- | :--- |
| `Dingtalk` | `dingtalk` | `token` | `secret` |
| `Feishu` | `feishu` | `token` | `secret` |
| `Lark` | `lark` | `token` | `secret` |
| `Bark` | `bark` | `token` | |
| `Chanify` | `chanify` | `token` | |
| `WeCom` | `wecom` | `token` | |
| `PushMe` | `pushme` | `push_key` | `temp_key` |
| `PushPlus` | `pushplus` | `token` | |
| `SCMax` | `scmax` | `sendkey` | |
| `Showdoc` | `showdoc` | `token` | |
| `Xizhi` | `xizhi` | `token` | |
| `Juhe` | `juhe` | `token`、`service_id` | |
| `Telegram` | `telegram` | `token`、`chat_id` | |
| `Alertzy` | `alertzy` | `token` | |
| `Notify` | `notify` | `token`、`user_id` | |
| `Ntfy` | `ntfy` | `topic` | `token`、`username`、`password` |
| `Matrix` | `matrix` | `token`、`room_id` | |
| `WxPusher` | `wxpusher` | `app_token` | `topic_ids`、`uids`（至少提供其一） |
| `WxPusherSpt` | `wxpusher-spt` | `spt` | `spt_list` |
| `Webhook` | `webhook` | — | `params` |
| `WebhookForm` | `webhook-form` | — | `params` |
| `WebhookGet` | `webhook-get` | — | `params` |

**消息格式与标题**

| 类 | 格式（首项为默认） | 标题 |
| :--- | :--- | :--- |
| `Dingtalk` | `text`、`markdown` | 支持 |
| `Feishu` | `text` | 不支持 |
| `Lark` | `text` | 不支持 |
| `Bark` | `text` | 支持 |
| `Chanify` | `text` | 不支持 |
| `WeCom` | `text`、`markdown` | 不支持 |
| `PushMe` | `text`、`markdown`、`html`、`url` | 支持 |
| `PushPlus` | `html`、`markdown`、`text`、`json` | 支持 |
| `SCMax` | `text`、`markdown` | 支持 |
| `Showdoc` | `text` | 支持 |
| `Xizhi` | `text` | 支持，默认标题为空 |
| `Juhe` | `text`、`html`、`markdown`、`json` | 支持 |
| `Telegram` | `text` | 不支持 |
| `Alertzy` | `text` | 支持 |
| `Notify` | `text` | 支持 |
| `Ntfy` | `text`、`markdown` | 支持，默认标题为空 |
| `Matrix` | `text`、`html` | 不支持 |
| `WxPusher` | `text`、`html`、`markdown` | 支持，默认标题为空 |
| `WxPusherSpt` | `text`、`html`、`markdown` | 支持，默认标题为空 |
| `Webhook` | `text` | 支持，默认标题为空 |
| `WebhookForm` | `text` | 支持，默认标题为空 |
| `WebhookGet` | `text` | 支持，默认标题为空 |

“支持”表示未提供 `title` 时使用默认标题 `新消息`；不支持的平台会忽略 `title`，不报错。

**请求契约**

| 类 | 服务地址 | 凭据位置 | 请求字段 | 成功判据 |
| :--- | :--- | :--- | :--- | :--- |
| `Dingtalk` | `https://oapi.dingtalk.com/robot/send` | 查询参数 `access_token` | `msgtype`、`text` 或 `markdown` | `errcode` 等于 `0` |
| `Feishu` | `https://open.feishu.cn/open-apis/bot/v2/hook/{token}` | 路径 | `msg_type`、`content.text` | `code` 等于 `0` |
| `Lark` | `https://open.larksuite.com/open-apis/bot/v2/hook/{token}` | 路径 | 同飞书 | `code` 等于 `0` |
| `Bark` | `https://api.day.app/push` | 请求体 `device_key` | `title`、`body` | `code` 等于 `200` |
| `Chanify` | `https://api.chanify.net/v1/sender/{token}` | 路径 | `text` | 未声明，HTTP 2xx 即成功 |
| `WeCom` | `https://qyapi.weixin.qq.com/cgi-bin/webhook/send` | 查询参数 `key` | `msgtype`、`text` 或 `markdown` | `errcode` 等于 `0` |
| `PushMe` | `https://push.i-i.me/` | 表单字段 `push_key` | `push_key`、`title`、`content`、`type`、`date` | 响应文本为 `success` |
| `PushPlus` | `https://www.pushplus.plus/send` | 请求体 `token` | `title`、`content`、`template` | `code` 等于 `200` |
| `SCMax` | `https://<uid>.max.ft07.com/v1/send` | 请求头 `Authorization` | `title`、`desp`、`short`、`tags`、`noip` | `pushid` 非空 |
| `Showdoc` | `https://push.showdoc.com.cn/server/api/push/{token}` | 路径 | `title`、`content` | `error_code` 等于 `0` |
| `Xizhi` | `https://xizhi.qqoq.net/{token}.send` | 路径 | `title`、`content` | `code` 等于 `200` |
| `Juhe` | `https://tui.juhe.cn/api/plus/pushApi` | 表单字段 `token` | `service_id`、`title`、`content`、`doc_type` | `code` 等于 `200` |
| `Telegram` | `https://api.telegram.org/bot{token}/sendMessage` | 路径 | `chat_id`、`text` | `ok` 为 `true` |
| `Alertzy` | `https://alertzy.app/send` | 表单字段 `accountKey` | `title`、`message` | `response` 等于 `"success"` |
| `Notify` | `https://notify.dev/api/v1/notify` | 请求头 `Authorization` | `user_id`、`title`、`body` | `notification_id` 非空 |
| `Ntfy` | `https://ntfy.sh/` | 请求头 `Authorization` | `topic`、`message`、`priority` | `event` 等于 `"message"` |
| `Matrix` | `{base_url}/_matrix/client/v3/rooms/{room_id}/send/m.room.message/{事务 ID}` | 请求头 `Authorization` | `msgtype`、`body` | `event_id` 非空 |
| `WxPusher` | `https://wxpusher.zjiecode.com/api/send/message` | 请求体 `appToken` | `content`、`contentType`、`topicIds` 或 `uids`、`verifyPayType` | 顶层与每个目标的 `code` 等于 `1000` |
| `WxPusherSpt` | `https://wxpusher.zjiecode.com/api/send/message/simple-push` | 请求体 `spt` | `content`、`contentType`、`spt`、`sptList` | 同 `WxPusher` |
| `Webhook` | `{base_url}`（调用方给定的完整地址） | 请求体 | 参数映射，默认 `title`、`text` | 未声明，HTTP 2xx 即成功 |
| `WebhookForm` | `{base_url}`（调用方给定的完整地址） | 请求体 | 同 `Webhook` | 同 `Webhook` |
| `WebhookGet` | `{base_url}`（调用方给定的完整地址） | 查询参数 | 同 `Webhook` | 同 `Webhook` |

**官网与文档**

各平台的官方网址与文档、教程地址，便于查看接入教程与平台动态：

| 类 | 官方网址 | 官方文档 / 教程 |
| :--- | :--- | :--- |
| `Dingtalk` | [open.dingtalk.com](https://open.dingtalk.com/) | [自定义机器人安全设置](https://open.dingtalk.com/document/robots/customize-robot-security-settings) |
| `Feishu` | [open.feishu.cn](https://open.feishu.cn/) | [自定义机器人使用指南](https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot)、[在群组中使用机器人](https://www.feishu.cn/hc/zh-CN/articles/360024984973) |
| `Lark` | [open.larksuite.com](https://open.larksuite.com/) | [自定义机器人使用指南](https://open.larksuite.com/document/client-docs/bot-v3/add-custom-bot) |
| `Bark` | [bark.day.app](https://bark.day.app/) | [使用文档](https://bark.day.app/)、[常见问题](https://day.app/2021/06/barkfaq/) |
| `Chanify` | [www.chanify.net](https://www.chanify.net/) | [安装与 HTTP API](https://github.com/chanify/chanify) |
| `WeCom` | [developer.work.weixin.qq.com](https://developer.work.weixin.qq.com/) | [群机器人消息推送配置说明](https://developer.work.weixin.qq.com/document/path/91770) |
| `PushMe` | [push.i-i.me](https://push.i-i.me/) | [接口文档](https://push.i-i.me/docs/index)、[使用文档](https://push.i-i.me/docs/guide) |
| `PushPlus` | [www.pushplus.plus](https://www.pushplus.plus/) | [文档中心](https://www.pushplus.plus/doc/) |
| `SCMax` | [max.ft07.com](https://max.ft07.com/) | [API 接入总览](https://doc.max.ft07.com/api.md)、[新版推送接口](https://doc.max.ft07.com/api/send.md) |
| `Showdoc` | [www.showdoc.com.cn](https://www.showdoc.com.cn/) | [消息推送](https://www.showdoc.com.cn/push) |
| `Xizhi` | [xz.qqoq.net](https://xz.qqoq.net/) | 官网即文档 |
| `Juhe` | [tui.juhe.cn](https://tui.juhe.cn/) | [使用文档](https://tui.juhe.cn/docs) |
| `Telegram` | [telegram.org](https://telegram.org/) | [Bot 开发入门](https://core.telegram.org/bots)、[Bot API](https://core.telegram.org/bots/api) |
| `Alertzy` | [alertzy.app](https://alertzy.app/) | 首页的 API 说明、[文章](https://alertzy.app/articles/) |
| `Notify` | [notify.dev](https://notify.dev/) | [快速开始](https://notify.dev/docs/quickstart) |
| `Ntfy` | [ntfy.sh](https://ntfy.sh/) | [docs.ntfy.sh](https://docs.ntfy.sh/) |
| `Matrix` | [matrix.org](https://matrix.org/) | [客户端-服务端 API 规范](https://spec.matrix.org/latest/client-server-api/) |
| `WxPusher` | [wxpusher.zjiecode.com](https://wxpusher.zjiecode.com/) | [使用文档](https://wxpusher.zjiecode.com/docs/) |
| `WxPusherSpt` | 同上 | 同上 |
| `Webhook` | — | — |
| `WebhookForm` | 同上 | 同上 |
| `WebhookGet` | 同上 | 同上 |

邮件平台走标准 SMTP，协议标准见[邮件](05-email.md)。

除 `Alertzy`、`Juhe`、`PushMe` 与 `WebhookForm` 使用表单编码外，其余平台均使用 JSON 编码。`Email`、`Matrix` 与 Webhook 三个平台没有默认服务地址，创建时必须提供 `base_url`。所有平台都可以用 `base_url` 把服务地址换成
自建服务或反向代理，并接受 `timeout`、`proxies`、`verify`、`headers` 这几个请求选项。

## 钉钉群机器人 `Dingtalk`

- 官方网址：<https://open.dingtalk.com/>
- 官方文档：<https://open.dingtalk.com/document/robots/customize-robot-security-settings>（自定义机器人安全设置）

在群设置里添加自定义机器人，
`token` 取 Webhook 地址中的 `access_token`；安全设置选择“加签”时，把密钥作为 `secret` 提供。

- 凭据：`token`（必填）、`secret`（可选，加签密钥）
- 格式：`text`（默认）、`markdown`；支持标题，默认 `新消息`
- 请求：`POST https://oapi.dingtalk.com/robot/send`，`token` 作为查询参数 `access_token`；启用加签时查询参数
  附带毫秒时间戳 `timestamp` 与 `sign`
- 成功判据：响应的 `errcode` 等于 `0`

```python
from ipush import Dingtalk

notify = Dingtalk(token='k', secret='s')  # 未启用加签时去掉 secret
notify.send('iPush test', title='告警')
notify.send('**iPush** markdown test', title='告警', format='markdown')
```

## 飞书群机器人 `Feishu`

- 官方网址：<https://open.feishu.cn/>
- 官方文档：<https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot>（自定义机器人使用指南）
- 相关教程：<https://www.feishu.cn/hc/zh-CN/articles/360024984973>（帮助中心：在群组中使用机器人）

在群设置里添加自定义机器人，`token` 取
Webhook 地址末尾的值；开启“签名校验”时，把密钥作为 `secret` 提供。

- 凭据：`token`（必填）、`secret`（可选，签名密钥）
- 格式：仅 `text`；不支持标题
- 请求：`POST https://open.feishu.cn/open-apis/bot/v2/hook/{token}`；启用签名时请求体附带秒级时间戳
  `timestamp` 与 `sign`
- 成功判据：响应的 `code` 等于 `0`

```python
from ipush import Feishu

notify = Feishu(token='k', secret='s')
res = notify.send('iPush test')
print(res.ok)
```

## Lark 群机器人 `Lark`

- 官方网址：<https://open.larksuite.com/>
- 官方文档：<https://open.larksuite.com/document/client-docs/bot-v3/add-custom-bot>（自定义机器人使用指南）

声明与请求契约和飞书群机器人相同，
只是注册名与服务地址不同：`POST https://open.larksuite.com/open-apis/bot/v2/hook/{token}`。`Lark` 是 `Feishu`
的子类。

```python
from ipush import Lark

notify = Lark(token='k', secret='s')
res = notify.send('iPush test')
print(res.ok)
```

## Bark `Bark`

- 官方网址：<https://bark.day.app/>
- 官方文档：<https://bark.day.app/>（使用教程与进阶用法）
- 相关教程：<https://day.app/2021/06/barkfaq/>（常见问题）

仅支持 iOS；在 App 内注册设备后得到设备密钥，作为 `token`。

- 格式：仅 `text`；支持标题，默认 `新消息`
- 请求：`POST https://api.day.app/push`，JSON 字段 `device_key`、`title`、`body`
- 成功判据：响应的 `code` 等于 `200`
- 自建服务：`base_url='https://push.example.com'` 时请求发往 `https://push.example.com/push`

```python
from ipush import Bark

notify = Bark(token='k')
notify.send('iPush test', title='提醒')

# 自建服务
self_hosted = Bark(token='k', base_url='https://push.example.com')
self_hosted.send('iPush test')
```

## Chanify `Chanify`

- 官方网址：<https://www.chanify.net/>
- 官方文档：<https://github.com/chanify/chanify>（README 中的安装与 HTTP API 说明）

仅支持 iOS；`token` 为 App 中生成的发送令牌。

- 格式：仅 `text`；不支持标题
- 请求：`POST https://api.chanify.net/v1/sender/{token}`，JSON 字段 `text`
- 成功判据：未声明，HTTP 2xx 即成功
- 自建服务：`base_url='https://chanify.example.com'` 时请求发往 `https://chanify.example.com/v1/sender/{token}`

```python
from ipush import Chanify

notify = Chanify(token='k')
notify.send('iPush test')

# 自建服务
Chanify(token='k', base_url='https://chanify.example.com').send('iPush test')
```

## 企业微信群机器人 `WeCom`

- 官方网址：<https://developer.work.weixin.qq.com/>
- 官方文档：<https://developer.work.weixin.qq.com/document/path/91770>（群机器人的消息推送配置说明）

在群设置里添加群机器人，`token` 取 Webhook
地址中的 `key`。

- 格式：`text`（默认）、`markdown`；不支持标题
- 请求：`POST https://qyapi.weixin.qq.com/cgi-bin/webhook/send`，`token` 作为查询参数 `key`；JSON 字段
  `msgtype` 与 `text.content`（或 `markdown.content`）
- 成功判据：响应的 `errcode` 等于 `0`

```python
from ipush import WeCom

notify = WeCom(token='k')
notify.send('iPush test')
notify.send('**iPush** markdown test', format='markdown')
```

## PushPlus `PushPlus`

- 官方网址：<https://www.pushplus.plus/>
- 官方文档：<https://www.pushplus.plus/doc/>（文档中心）

登录官网后获取 `token`。

- 格式：`html`（默认）、`markdown`、`text`、`json`；支持标题，默认 `新消息`
- 请求：`POST https://www.pushplus.plus/send`，JSON 字段 `token`、`title`、`content`、`template`
  （`text` 写作 `txt`）
- 成功判据：响应的 `code` 等于 `200`

!!! note "默认格式是 html"
    PushPlus 默认按 `html` 渲染，消息里的尖括号会被当作标签。发送纯文本请显式写 `format='text'`。

```python
from ipush import PushPlus

notify = PushPlus(token='k')
notify.send('<b>iPush</b> html test', title='提醒')
notify.send('iPush text test', title='提醒', format='text')
notify.send('**iPush** markdown test', title='提醒', format='markdown')
```

## Showdoc `Showdoc`

- 官方网址：<https://www.showdoc.com.cn/>
- 官方文档：<https://www.showdoc.com.cn/push>（消息推送）

在 Showdoc 的推送设置里获取 `token`。

- 格式：仅 `text`；支持标题，默认 `新消息`
- 请求：`POST https://push.showdoc.com.cn/server/api/push/{token}`，JSON 字段 `title`、`content`
- 成功判据：响应的 `error_code` 等于 `0`

```python
from ipush import Showdoc

notify = Showdoc(token='k')
notify.send('iPush test', title='提醒')
```

## 息知 `Xizhi`

- 官方网址：<https://xz.qqoq.net/>
- 官方文档：官网即文档，使用说明见 <https://xz.qqoq.net/>

在官网创建渠道后获取 `token`。

- 格式：仅 `text`；支持标题，默认标题为空
- 请求：`POST https://xizhi.qqoq.net/{token}.send`，JSON 字段 `title`、`content`
- 成功判据：响应的 `code` 等于 `200`

未提供 `title` 时，消息作为标题发送、内容为空；需要“标题 + 正文”的效果时请显式传 `title`。

```python
from ipush import Xizhi

notify = Xizhi(token='k')
notify.send('只有一行, 作为标题显示')
notify.send('正文内容', title='提醒')
```

## 聚合云推 `Juhe`

- 官方网址：<https://tui.juhe.cn/>
- 官方文档：<https://tui.juhe.cn/docs>（使用文档）

`token` 在聚合云推的账号信息中，`service_id` 对应一个推送场景。
聚合云推把消息转发到邮箱、微信公众号、钉钉机器人、WebHook、企业微信、Bark 等渠道。

- 格式：`text`（默认）、`html`、`markdown`、`json`；支持标题，默认 `新消息`
- 请求：`POST https://tui.juhe.cn/api/plus/pushApi`，**表单编码**，字段 `token`、`service_id`、`title`、
  `content`、`doc_type`（`text` 写作 `txt`）
- 成功判据：响应的 `code` 等于 `200`

```python
from ipush import Juhe

notify = Juhe(token='k', service_id='sid')
notify.send('iPush test', title='提醒')
notify.send('**iPush** markdown test', title='提醒', format='markdown')
```

## Telegram `Telegram`

- 官方网址：<https://telegram.org/>
- 官方文档：<https://core.telegram.org/bots/api>（Bot API，发送消息见 `sendMessage`）
- 相关教程：<https://core.telegram.org/bots>（Bot 开发入门）

通过 [@BotFather](https://t.me/BotFather) 创建 Bot 获得
`token`；把 Bot 加入群组或频道后获取 `chat_id`（可以临时把 [@getmyid_bot](https://t.me/getmyid_bot) 加入群组
读取，之后移除）。

- 凭据：`token`、`chat_id`（均必填）。凭据名是 `chat_id`，写成 `chatid` 会在创建实例时抛出 `TypeError`
- 格式：仅 `text`；不支持标题
- 请求：`POST https://api.telegram.org/bot{token}/sendMessage`，JSON 字段 `chat_id`、`text`
- 成功判据：响应的 `ok` 为 `true`
- 自建反代：`base_url='https://tg.example.com'` 时请求发往 `https://tg.example.com/bot{token}/sendMessage`

```python
from ipush import Telegram

notify = Telegram(token='k', chat_id='c')
notify.send('iPush test')

# 自建反向代理
proxied = Telegram(token='k', chat_id='c', base_url='https://tg.example.com')
proxied.send('iPush test')
```

## Alertzy `Alertzy`

- 官方网址：<https://alertzy.app/>
- 官方文档：API 说明见官网首页 <https://alertzy.app/>，文章见 <https://alertzy.app/articles/>

`token` 为 Alertzy 账号的 Account Key。

- 格式：仅 `text`；支持标题，默认 `新消息`
- 请求：`POST https://alertzy.app/send`，**表单编码**，字段 `accountKey`、`title`、`message`
- 成功判据：响应的 `response` 等于 `"success"`

```python
from ipush import Alertzy

notify = Alertzy(token='k')
notify.send('iPush test', title='提醒')
```

## Notify `Notify`

- 官方网址：<https://notify.dev/>
- 官方文档：<https://notify.dev/docs/quickstart>（快速开始）

`token` 为 API Key，`user_id` 为用户 ID。首次使用按官网引导完成
设备配对：安装手机 App，复制设备 ID（`Settings -> Device ID`），填入 [Playground](https://notify.dev/playground)
生成二维码，再用 App 扫描。

- 凭据：`token`、`user_id`（均必填）
- 格式：仅 `text`；支持标题，默认 `新消息`
- 请求：`POST https://notify.dev/api/v1/notify`；`token` 放在请求头 `Authorization`，不出现在请求体中；
  JSON 字段 `user_id`、`title`、`body`
- 成功判据：响应的 `notification_id` 非空

```python
from ipush import Notify

notify = Notify(token='k', user_id='u')
res = notify.send('iPush test', title='提醒')
print(res.ok, res.data)  # True {'notification_id': ...}
```

## ntfy `Ntfy`

- 官方网址：<https://ntfy.sh/>
- 官方文档：<https://docs.ntfy.sh/> · <https://docs.ntfy.sh/install/>（自建服务器）

开源的发布/订阅推送服务，既可以用公共服务器 `ntfy.sh`，
也可以[自建](https://docs.ntfy.sh/install/)。在手机 App 或网页端订阅一个主题后，向该主题发布消息即可收到通知。

- 凭据：`topic`（必填，主题名，只允许字母、数字、下划线与连字符，最长 64 个字符）。认证有三种情形：
    - 都不提供：用于公共服务器上的公开主题；
    - `token`：访问令牌，以 `Authorization: Bearer` 发送；
    - `username` 与 `password`：成对提供，以 Basic 认证发送；同时提供 `token` 时以 `token` 为准。
- 格式：`text`（默认）、`markdown`；支持标题，默认标题为空，未提供 `title` 时显示主题短地址
- 请求：`POST https://ntfy.sh/`，JSON 字段 `topic`、`message`、`priority`，以及按需附带的 `title`、`markdown` 等
- 成功判据：响应的 `event` 等于 `"message"`
- 自建服务器：`base_url` 指定服务器根地址，例如 `https://ntfy.example.com`

!!! note "`base_url` 只填服务器根地址"
    ntfy 的主题地址形如 `https://ntfy.example.com/mytopic`，但 `base_url` 里不要带主题路径：服务器只接受发往根地址
    的 JSON 发布请求，主题由 `topic=` 单独提供。

主题名在公共服务器上等同于密码（知道主题名的人都能订阅），不要把它写进日志；认证信息只经请求头发送，
不会进入请求体或地址。

```python
from ipush import Ntfy

# 公共服务器上的公开主题
notify = Ntfy(topic='mytopic')
notify.send('iPush test', title='提醒')
notify.send('**iPush** markdown test', title='提醒', format='markdown')

# 自建服务器 + 访问令牌
self_hosted = Ntfy(topic='mytopic', token='k', base_url='https://ntfy.example.com')
self_hosted.send('iPush test', title='提醒')

# 自建服务器 + 用户名与密码
Ntfy(
    topic='mytopic',
    username='u',
    password='p',
    base_url='https://ntfy.example.com',
).send('iPush test')
```

### 发送选项

`ntfy` 与 WxPusher 声明了特有选项，WxPusher 的选项见本页末尾的 WxPusher 小节。选项在 `send()` 中以关键字参数提供，未提供的选项不会进入请求体：

| 选项 | 取值 | 说明 |
| :--- | :--- | :--- |
| `priority` | 1–5 的整数，默认 3 | `1` 最低、`3` 默认、`5` 最高；高优先级会弹出横幅并长时间震动。取值必须是整数，`'4'` 这样的字符串会被拒绝 |
| `tags` | 以逗号分隔的字符串或字符串列表 | 标签，部分标签会显示为表情，例如 `warning`、`skull` |
| `click` | URL | 点击通知时打开的地址 |
| `icon` | URL | 通知图标 |
| `attach` | URL | 附件的地址 |
| `filename` | 字符串 | 附件的文件名，与 `attach` 搭配使用 |
| `delay` | 字符串 | 延迟投递，例如 `30min`、`9am`，写法见[定时投递](https://docs.ntfy.sh/publish/#scheduled-delivery) |

```python
from ipush import Ntfy

notify = Ntfy(topic='mytopic')
notify.send('磁盘使用率超过 90%', title='告警', priority=5, tags='warning,skull')
notify.send('详情见监控面板', click='https://example.com/dashboard')
notify.send('截图见附件', attach='https://example.com/a.jpg', filename='a.jpg')
notify.send('30 分钟后提醒我', delay='30min')
```

## Matrix `Matrix`

- 官方网址：<https://matrix.org/>
- 官方文档：<https://spec.matrix.org/latest/client-server-api/>（客户端-服务端 API 规范，发送消息见 “Sending events to a room” 一节）

Matrix 是开放协议的去中心化聊天网络，没有唯一的服务器：既可以使用公共服务器，也可以自建（Synapse、Conduit、Tuwunel 等）。
用机器人的访问令牌向房间发送消息。

- 凭据：`token`（必填，访问令牌）、`room_id`（必填，以 `!` 开头的房间 ID，或以 `#` 开头的房间别名）
- 服务器地址：`base_url` **必填**，Matrix 没有默认服务器
- 格式：`text`（默认）与 `html`；不支持标题，传入 `title` 会被忽略
- 请求：`PUT {base_url}/_matrix/client/v3/rooms/{room_id}/send/m.room.message/{事务 ID}`，请求头
  `Authorization: Bearer <token>`；纯文本发送 `msgtype` 与 `body`，HTML 另带 `format` 与 `formatted_body`，
  其中 `body` 是去掉标签后的纯文本，供不支持富文本的客户端显示
- 成功判据：响应含 `event_id`

每次 `send()` 都生成一个新的事务 ID，所以调用方自己重试时会发出一条新消息，不会被服务器去重掉。

!!! note "访问令牌怎么来"
    在客户端登录后于账号设置中创建，或调用登录接口：`POST {base_url}/_matrix/client/v3/login`，请求体为
    `{"type": "m.login.password", "identifier": {"type": "m.id.user", "user": "机器人用户名"}, "password": "密码"}`，
    响应中的 `access_token` 就是令牌。令牌等同于账号凭据，不要写进日志。

```python
from ipush import Matrix

# 自建服务器: base_url 必填
notify = Matrix(
    base_url='https://chat.example.com',
    token='k',
    room_id='!room:chat.example.com',
)
notify.send('iPush test')
notify.send('<b>iPush</b> html test', format='html')

# 房间别名也可以
alias = Matrix(
    base_url='https://chat.example.com',
    token='k',
    room_id='#work:chat.example.com',
)
alias.send('iPush test')
```

## WxPusher `WxPusher`

- 官方网址：<https://wxpusher.zjiecode.com/>
- 官方文档：<https://wxpusher.zjiecode.com/docs/>

通过微信接收消息的推送服务。它有两套接口，对应两个注册名，按发送对象选择：

- `WxPusher`（注册名 `wxpusher`）：标准推送。用应用的 appToken 给订阅了主题或应用的用户发送，适合群发。
- `WxPusherSpt`（注册名 `wxpusher-spt`）：极简推送（SPT）。用一个 `SPT_` 开头的令牌直接发给自己，不必创建应用、
  主题与订阅，个人脚本与服务器告警用它最省事。

- 凭据：
    - 标准推送：`app_token`（必填，应用的 appToken，`AT_` 开头）。收件人 `topic_ids`（主题 ID）与 `uids`
        （用户 UID）都是可选的，但至少提供其一；两者都提供时一并发送
    - 极简推送：`spt`（必填，`SPT_` 开头的令牌）。`spt_list` 可选，用于给多个账号发送，与 `spt` 合并后最多 10 个
- 格式：`text`（默认）、`html`（只写 `body` 内部的内容）、`markdown`
- 请求：标准推送 `POST https://wxpusher.zjiecode.com/api/send/message`，极简推送
    `POST https://wxpusher.zjiecode.com/api/send/message/simple-push`；凭据只出现在 JSON 请求体中
- 成功判据：响应顶层与每个目标的 `code` 都等于 `1000`

`topic_ids`、`uids` 与 `spt_list` 都接受以逗号分隔的字符串或列表，可以直接使用配置文件里的值；`topic_ids` 的
每一项必须是整数。

WxPusher 没有标题字段：`title` 作为消息摘要 `summary` 发送，显示在通知栏里，超过 100 个字符时截断；
不提供 `title` 时不发送摘要，由服务器截取正文开头。

!!! note "`ok` 为真只表示任务已受理"
    响应顶层的 `code` 等于 `1000` 表示发送任务已创建，不代表消息已经送达微信。某个目标被拒绝时，顶层的
    `code` 仍可能是 `1000`，所以 ipush 会逐个检查每个目标的 `code`，全部通过才返回 `ok=True`。每个目标的
    受理详情（含 `messageContentId`）保留在 `res.data['data']` 中。官方已经停用发送状态查询，无法进一步
    确认送达。

!!! warning "凭据等同于账号"
    appToken 能给该应用的所有用户发消息，SPT 能直接给对应的账号发消息。不要把它们写进日志、公开仓库或
    截图。发送接口限流约为每 10 秒 20 次调用，ipush 不做重试。

```python
from ipush import WxPusher, WxPusherSpt

# 标准推送: 按主题群发, 或按 UID 发给指定用户
pusher = WxPusher(app_token='AT_xxx', topic_ids='123, 456')
pusher.send('iPush test', title='提醒')
pusher.send('<b>iPush</b> html test', title='提醒', format='html')
pusher.send('**iPush** markdown test', title='提醒', format='markdown')

# 主题与 UID 可以同时提供; 也可以只用 UID
WxPusher(app_token='AT_xxx', topic_ids=123, uids=['UID_xxx']).send('iPush test')

# 极简推送: 给自己发消息
WxPusherSpt(spt='SPT_xxx').send('iPush test', title='提醒')
```

### 发送选项

选项在 `send()` 中以关键字参数提供：

| 选项 | 取值 | 说明 |
| :--- | :--- | :--- |
| `url` | URL，默认不发送 | 点击通知时打开的原文地址，最长 1000 个字符 |
| `verify_pay_type` | `0`、`1`、`2`，默认 `0` | 仅标准推送：`0` 不验证付费，`1` 只发给付费用户，`2` 只发给未订阅或已过期的用户 |

```python
from ipush import WxPusher

pusher = WxPusher(app_token='AT_xxx', uids='UID_xxx')
pusher.send('详情见监控面板', url='https://example.com/detail')
pusher.send('仅付费用户可见', verify_pay_type=1)
```

## Webhook `Webhook`

- 官方网址：无（通用渠道，不对应具体的平台）
- 相关标准：[RFC 9110（HTTP 语义）](https://datatracker.ietf.org/doc/html/rfc9110)

向任意 HTTP 地址投递消息的通用渠道。接收 Webhook 的服务各不相同，期望的字段名也不一样，所以除了地址，还可以指定
发哪些字段。按请求方式分为三个注册名：

| 注册名 | 请求方式 | 适合的接收端 |
| :--- | :--- | :--- |
| `Webhook`（`webhook`） | POST，JSON 请求体 | 接收 JSON 的接口，例如各类机器人与自建服务 |
| `WebhookForm`（`webhook-form`） | POST，表单请求体 | 只接受表单的接口 |
| `WebhookGet`（`webhook-get`） | GET，参数进查询串 | 只接受 GET 的接口，例如以 `?key=…` 的形式调用的服务 |

- 地址：`base_url` **必填**，是完整的请求地址，原样使用：不去掉末尾的斜杠，也不拼接路径。GET 方式下地址里
    已有的查询参数会保留，消息字段以 `&` 追加
- 字段：默认发送 `title`（标题）与 `text`（消息）两个字段，标题为空时不发该字段；可选凭据 `params` 可以整体
    替换字段
- 请求头：用通用配置项 `headers` 附带认证头等，例如 `headers={'Authorization': 'Bearer k'}`
- 成功判据：只看 HTTP 状态，2xx 即成功。接收端返回的 JSON 保留在 `res.data` 中，业务码由调用方自己判断

`params` 是一个映射。字符串取值里的 `{message}`、`{title}` 与 `{message_b64}` 在发送时替换，其余内容原样保留；
非字符串取值（数字、布尔、嵌套结构）原样发送；渲染后为空的字段不发送。`{message_b64}` 是消息的 URL-safe Base64
（按 UTF-8 编码，保留填充的 `=`），由接收端自行解码；标题没有对应的 Base64 占位符。`params` 必须至少有一个取值
引用 `{message}` 或 `{message_b64}`，否则创建实例时抛出 `ProviderConfigError`，避免消息因为映射写错而丢失。

!!! warning "GET 的地址会带上参数与凭据"
    查询串会出现在服务端的访问日志、代理与浏览器历史里；地址里如果带着 `key` 之类的凭据，也会一并留下。在意时
    改用 POST 方式。另外 GET 的参数值按文本编码，嵌套的结构会被转成字符串，只适合扁平的参数。

```python
from ipush import Webhook, WebhookForm, WebhookGet

# 默认字段: title 与 text
Webhook(base_url='https://example.com/hook').send('iPush test', title='提醒')

# 自定义字段: 接收端要求的是 content 而不是 text, 另外还需要 token 与认证头
Webhook(
    base_url='https://example.com/hook',
    params={'token': 'k', 'title': '{title}', 'content': '{message}'},
    headers={'Authorization': 'Bearer k'},
).send('iPush test', title='提醒')

# 以 URL-safe Base64 传送消息: 接收端自行解码, 保留填充的 =
b64 = Webhook(base_url='https://example.com/hook', params={'data': '{message_b64}'})
b64.send('iPush test')

# 表单方式; 不带标题时只有 text 一个字段
WebhookForm(base_url='https://example.com/hook').send('iPush test')

# GET 方式: 地址里已有的查询参数保留, 消息字段以 & 追加
WebhookGet(base_url='https://example.com/hook?key=k').send('iPush test')

res = Webhook(base_url='https://example.com/hook').send('iPush test')
if not res.ok:
    print(res.status_code, res.error)  # 非 2xx 时查看状态码与原因
```

## Server酱 Max `SCMax`

- 官方网址：<https://max.ft07.com/>
- 官方文档：<https://doc.max.ft07.com/api.md>（API 接入总览）、<https://doc.max.ft07.com/api/send.md>（新版推送接口）

Server酱 Max（SCMax）是新一代独立 App 推送服务：一次 HTTP 请求即可把通知推送到手机（iOS APNs 与小米、华为、
荣耀、OPPO、vivo 系统推送通道），消息在 App 本地长期保存。与 Server酱 Turbo（`SERVERCHAN_TOKEN`）不是同一个
服务。

- 凭据：`sendkey`（必填，格式 `scx-<uid>-<24位base62>`）。创建实例时用 `^scx-(\d+)-` 解析其中的 `<uid>`，
  推导专属推送域名 `https://<uid>.max.ft07.com`；格式非法时抛出 `ProviderConfigError`。地址由 SendKey 推导，
  不接受 `base_url` 覆盖（服务端校验域名归属，不匹配返回 `host_mismatch`）。
- 鉴权：请求头 `Authorization: Bearer <sendkey>`；SendKey 不进入 URL、请求体、错误信息或日志。
- 格式：`text`（默认）、`markdown`；`desp` 由服务端按 GFM 渲染
- 选项：`short`（通知栏摘要，服务端超 200 字自动截断）、`tags`（`|` 分隔字符串或列表，服务端去空去重、最多
  10 个）、`noip`（在推送记录中隐藏来源 IP）
- 成功判据：HTTP 200 且响应 JSON 的 `pushid` 非空（受理成功，投递链路可在控制台按 `pushid` 查询）
- 限流：账号每分钟 50 条；收到 429 时读取 `Retry-After`（最多等待 60 秒）重试一次
- 排障：每个响应都带 `X-Request-ID` 响应头，可从 `res.response.headers` 读取

```python
from ipush import SCMax

notify = SCMax(sendkey='scx-13132-abcdefghijklmnopqrstuvwx')
notify.send('iPush test', title='提醒')

# 通知栏摘要与标签
notify.send('**iPush** markdown test', title='提醒', format='markdown', short='摘要', tags='生产|备份')

# 隐藏推送记录中的来源 IP
notify.send('iPush test', noip=True)

res = notify.send('iPush test')
print(res.data)                                  # 服务端返回的 JSON (受理成功时含 pushid)
print(res.response.headers.get('X-Request-ID'))  # 排障时提供给服务方
```

## PushMe `PushMe`

- 官方网址：<https://push.i-i.me/>
- 官方文档：<https://push.i-i.me/docs/index>（接口文档）、<https://push.i-i.me/docs/guide>（使用文档）

PushMe 是一款安卓消息推送 App：无需登录注册、安装即用，通过 HTTP 接口即可向手机推送消息，接口兼容
企业微信 / 钉钉 / 飞书群机器人的 webhook 格式。

- 凭据：`push_key`（APP 侧边栏 → `push_key` → `获取`，是接收消息的唯一标识）与 `temp_key`（临时密钥，
  过期自动失效）至少提供其一；使用 `temp_key` 时可不填 `push_key`，两者都缺失时抛出 `ProviderConfigError`。
- 请求：POST 表单到 `https://push.i-i.me/`，字段为 `push_key`（或 `temp_key`）、`title`（默认标题
  `新消息`）、`content`（消息正文）与 `type`（消息类型）；可选 `date`（消息时间，`YYYY-mm-dd HH:ii:ss`）。
- 格式：`text`（默认）、`markdown`、`html`、`url`，映射到接口的 `type` 参数。
- 成功判据：响应纯文本为 `success`；非 `success` 文本为失败原因，即使 HTTP 状态码为 2xx 也判定为失败，
  失败原因保留在 `res.error` 中。
- 自建服务器：以 `base_url` 指定自建服务地址（如 `https://<服务器地址>:3010`），部署见 PushMeServer 文档。
- 标题语法：主题标记（`[i]`/`[s]`/`[w]`/`[f]`）、通道标记（`[~通道名]`）与分组标记（`[#分组!头像]`）
  写在 `title` 内，调用方自行拼接，客户端不解析。

```python
from ipush import PushMe

notify = PushMe(push_key='your_push_key')
notify.send('iPush test', title='提醒')

# markdown 消息与消息时间
notify.send('**iPush** markdown test', title='提醒', format='markdown', date='2026-12-31 12:00:00')

# 自建服务器
custom = PushMe(push_key='your_push_key', base_url='https://192.168.1.100:3010')
custom.send('iPush test', title='提醒')

res = notify.send('iPush test')
print(res.ok)     # True (响应文本为 success)
print(res.error)  # 失败时的原因文本
```
