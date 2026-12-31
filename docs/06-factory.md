# 工厂与第三方平台接入

前几页直接用类名创建平台，例如 `Dingtalk(token='k')`。当平台来自配置文件、需要在运行时按名称选择，
或者想接入 ipush 之外的平台时，使用注册表提供的工厂函数。

## 按名称创建

`Pusher(name, **config)` 按注册名查找平台类，并以 `config` 创建实例。配置校验与直接实例化完全一致：

```python
from ipush import Pusher

# 名称来自配置文件时很有用: 字典直接展开即可
config = {'token': 'k', 'secret': 's'}
notify = Pusher('dingtalk', **config)
res = notify.send('iPush test')
print(res.ok)  # True

# 邮件平台: base_url 是 SMTP 服务器地址
Pusher(
    'email',
    base_url='smtp://smtp.example.com',
    from_addr='alert@example.com',
    to='a@example.com',
).send('iPush test')
```

名称不区分大小写，连字符与下划线等价：`Pusher('WxPusher')` 指向 `wxpusher`，注册名为 `my-push` 的平台
也可以用 `my_push` 查到。未注册的名称抛出 `UnknownProviderError`，信息中列出当前可用的平台：

```python
from ipush import Pusher, UnknownProviderError

try:
    Pusher('nonexistent')
except UnknownProviderError as exc:
    print(exc)  # 未注册的平台 'nonexistent', 可用平台: alertzy, bark, ...
```

## 一次性发送

`push(name, message, **kwargs)` 创建实例并立即发送，返回 `PushResult`。`kwargs` 中属于该平台构造配置的键
（凭据与通用配置项）用于创建实例，其余键作为 `send()` 的参数传递：

```python
from ipush import push

res = push('bark', 'iPush test', token='k', title='提醒')  # token 创建实例, title 传给 send()
res = push('dingtalk', '**iPush** test', token='k', secret='s', format='markdown')
res = push(
    'email',
    'iPush test',
    base_url='smtp://smtp.example.com',
    from_addr='alert@example.com',
    to='a@example.com',
)
print(res.ok)  # True
```

每次调用都会新建实例并发送一次；需要多次发送时，用 `Pusher` 创建实例后复用。

## 列出平台

`list_providers()` 返回全部已注册平台的名称，按字典序排序，包含内置平台与已加载的第三方平台：

```python
from ipush import list_providers

print(list_providers())
# ['alertzy', 'bark', 'chanify', 'dingtalk', 'email', 'feishu', 'juhe', 'lark',
#  'matrix', 'notify', 'ntfy', 'pushme', 'pushplus', 'scmax', 'showdoc', 'telegram',
#  'webhook', 'webhook-form', 'webhook-get', 'wecom', 'wxpusher', 'wxpusher-spt',
#  'xizhi']
```

## 注册第三方平台

`register_provider(name, cls=None, *, override=False)` 把平台类按名称登记到注册表，可以直接调用，也可以作为
类装饰器。被注册的类必须继承 `Provider`，否则抛出 `TypeError`，该名称不被注册。

```python
from ipush import Credential, Provider, Pusher, register_provider


@register_provider('acme')
class Acme(Provider):
    name = 'acme'
    base_url = 'https://push.example.com'
    path = '/push'
    credentials = (Credential('token'),)

    def build_body(self, message, title, format, options):
        return {'text': message, 'key': self.token}


# 注册后即可按名称使用
res = Pusher('acme', token='k').send('iPush test')
print(res.ok)  # True
```

类已经定义好时用函数形式注册：

```python
from ipush import Credential, Provider, Pusher, register_provider


class AcmeBackup(Provider):
    name = 'acme-backup'
    base_url = 'https://backup.example.com'
    path = '/push'
    credentials = (Credential('token'),)

    def build_body(self, message, title, format, options):
        return {'text': message, 'key': self.token}


register_provider('acme-backup', AcmeBackup)
res = Pusher('acme-backup', token='k').send('iPush test')
print(res.ok)  # True
```

以已占用的名称注册会抛出 `ValueError`，原注册保持不变；传入 `override=True` 才会替换，例如把内置平台指向
自建服务：

```python
from ipush import Bark, Pusher, register_provider

# 以已占用的名称注册: 抛出 ValueError, 原注册保持不变
try:
    register_provider('bark', Bark)
except ValueError as exc:
    print(exc)  # 平台名称 'bark' 已被注册


class SelfHostedBark(Bark):
    base_url = 'https://push.example.com'


# override=True 以新平台替换原有平台
register_provider('bark', SelfHostedBark, override=True)
res = Pusher('bark', token='k').send('iPush test')
print(res.ok)  # True
```

!!! warning "注册表是进程级的"
    注册与覆盖在当前进程内对所有代码生效，内置平台被覆盖后其他模块也会受影响。只在明确需要时使用
    `override=True`。

## 实现协议

接入一个平台只需要两件事：用类属性描述平台，实现 `build_body`。下面的示例用到了大部分声明项：

```python
from ipush import Credential, Option, Provider


class Acme(Provider):
    # —— 声明 ——
    name = 'acme'  # 注册名: 小写字母、数字、连字符与下划线
    base_url = 'https://push.example.com'  # 默认服务地址, 调用方可用 base_url= 覆盖
    path = '/notify'  # 接口路径, 可写 {凭据名} 占位符
    encoding = 'json'  # 请求体编码: 'json' 或 'form'
    credentials = (Credential('token'), Credential('secret', required=False))
    formats = ('text', 'markdown')  # 支持的格式, 首项为默认
    supports_title = True
    default_title = '新消息'
    options = (Option('priority', default='normal', choices=('normal', 'high')),)
    success = ('code', 0)  # 业务成功判据: 响应 JSON 的 code 等于 0

    # —— 唯一必须实现的方法: 返回请求体的字段映射 ——
    def build_body(self, message, title, format, options):
        body = {'text': message, 'title': title, 'key': self.token, 'level': options['priority']}
        if self.secret:  # 可选凭据未提供时为 None
            body['secret'] = self.secret
        return body

    # —— 可选钩子, 按需覆盖 ——
    def build_headers(self):
        return {'X-Api-Version': '2'}  # 叠加在协议默认请求头与调用方 headers 之上

    def build_query(self, options):
        return {'priority': options['priority']}  # 查询参数


notify = Acme(token='k')
print(notify.send('iPush test', title='提醒', priority='high').ok)  # True
print(notify.send('**iPush** test', format='markdown').ok)  # True
```

各成员的分工：

| 成员 | 由谁负责 | 说明 |
| :--- | :--- | :--- |
| `build_body` | 平台，必须实现 | 把消息、标题、格式与选项映射为请求体字段 |
| `build_headers`、`build_query` | 平台，可选 | 鉴权头、查询参数、签名；默认返回空 |
| `is_success` | 平台，可选 | 默认按 `success` 声明判定；`success` 也未声明时以 HTTP 2xx 为成功 |
| `build_url` | 平台，可选 | 默认拼接 `base_url` 与 `path` |
| 凭据与选项的校验、默认值 | 协议 | 构造时校验凭据，发送时校验并补全选项 |
| 请求头、序列化、传输、结果判定 | 协议 | `User-Agent`、`Content-Type`、JSON 或表单编码、HTTP 状态与业务判据的检查 |

需要签名或摘要的平台在 `build_body`、`build_headers` 或 `build_query` 里自行计算，协议不要求实现任何签名
方法。类属性的含义见 [API 参考](07-api.md)，内置平台的写法见[架构设计](01-architecture.md)。

声明在类定义时校验，而不是等到发送：缺少注册名、注册名非法、格式集合为空、支持标题却没有默认标题、凭据名或
选项名不是 snake_case、与保留名冲突，都会在导入期抛出 `TypeError` 或 `ValueError`。

### 非 HTTP 的投递通道

平台可以声明 `channel` 并实现 `deliver(body)`，自行完成投递。协议在构造校验与发送参数校验之后，把
`build_body` 返回的字段映射原样交给 `deliver()`，不发起 HTTP 请求，也不做序列化；`deliver()` 的返回值就是
发送结果。

```python
import logging

from ipush import Credential, Provider, PushResult

logger = logging.getLogger('acme')


class LogOnly(Provider):
    name = 'log-only'
    channel = 'logging'  # 不是 'http' 即交给 deliver()
    credentials = (Credential('token'),)

    def build_body(self, message, title, format, options):
        return {'title': title, 'body': message}

    def deliver(self, body):
        try:
            logger.info('%s %s', body['title'], body['body'])
        except Exception as exc:  # 传输失败须转为失败结果, 不能抛出
            return PushResult(ok=False, provider=type(self).name, error=str(exc), exception=exc)
        return PushResult(ok=True, provider=type(self).name)


res = LogOnly(token='k').send('iPush test')
print(res.ok)  # True
```

`deliver()` 有两条约定：传输失败必须转换为 `ok=False` 的 `PushResult`，不能以异常抛出；声明了非 HTTP 通道
却没有实现 `deliver()` 的类，在类定义时抛出 `TypeError`。内置的 `Email` 平台就是这样一个通道，见[邮件](05-email.md)。

## 通过 entry point 自动发现

发行包不必调用 `register_provider`，在自身的 `pyproject.toml` 里声明 `ipush.providers` 组的 entry point，
安装后即可被 ipush 发现：

```toml
[project.entry-points."ipush.providers"]
acme = "acme_push:Acme"
```

发现是惰性的：仅在首次按名称查找或列举平台（`Pusher`、`push`、`get_provider`、`list_providers`）时扫描
一次，只导入 ipush 不会触发。加载规则：

- entry point 加载失败，或加载出的对象不是 `Provider` 的子类：发出 `UserWarning` 并跳过，其余平台不受影响。
- 名称已被显式注册占用：保留显式注册的平台，跳过该 entry point 并发出警告。
- 自动发现先完成了同名平台的加载，之后才显式注册同名平台：抛出 `ValueError`，除非传入 `override=True`。
