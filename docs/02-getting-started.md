# 快速开始

本页用最少的步骤发出第一条消息：安装、创建实例、发送，再看懂返回的结果。

## 安装

需要 Python 3.9 及以上。

```bash
# pip
pip install -U ipush

# uv
uv add ipush

# 直接从 GitHub 安装
uv add git+https://github.com/jetsung/pypush.git
```

## 发送第一条消息

以钉钉群机器人为例：在群设置里添加自定义机器人，记下 Webhook 地址中的 `access_token`；
启用了“加签”安全设置时，同时记下密钥。

```python
from ipush import Dingtalk

notify = Dingtalk(token='k', secret='s')  # 未启用加签时去掉 secret
res = notify.send('iPush test', title='部署完成')
print(res.ok)  # True
```

其他平台只是类名与凭据不同，发送方式完全一样：

```python
from ipush import Bark, Telegram

Bark(token='k').send('iPush test', title='部署完成')
Telegram(token='k', chat_id='c').send('iPush test')
```

全部平台的凭据见[推送平台](04-providers.md)。

## 标题与格式

`send()` 的签名对所有平台一致：`send(message, *, title=None, format=None, **options)`。

- `title`：可选。平台不支持标题时被忽略，不会报错。
- `format`：取值 `text`、`markdown`、`html`、`json`，以平台声明的为准；省略时用平台的默认格式。

```python
from ipush import PushPlus

notify = PushPlus(token='k')
# 未指定格式: PushPlus 默认按 html 渲染, 消息里可以直接写标签
notify.send('<b>iPush</b> test', title='部署完成')
# 同一实例可以换格式发送
notify.send('**iPush** markdown test', format='markdown')
```

向不支持 `markdown` 的平台请求 `markdown`，会在发送前抛出 `UnsupportedFormatError`。
各平台支持的格式见[推送平台](04-providers.md)。

## 读取结果

`send()` 返回 `PushResult`：

```python
from ipush import Dingtalk

res = Dingtalk(token='k').send('iPush test')
print(res.ok)           # True: HTTP 2xx 且平台的业务判据通过
print(res.provider)     # dingtalk
print(res.status_code)  # 200
print(res.data)         # 平台返回的 JSON, 例如 {'errcode': 0, 'errmsg': 'ok'}
```

结果可以直接用在条件判断里，与 `res.ok` 等价：

```python
from ipush import Dingtalk

res = Dingtalk(token='k').send('iPush test')
if res:
    print('已送达')
else:
    print('发送失败:', res.error)
```

## 出错时怎么办

错误分两类，处理方式不同：

- **调用错误**在发送前以异常抛出，改正代码即可：缺少必填凭据（`ProviderConfigError`）、
  不支持的格式（`UnsupportedFormatError`）、空消息（`ValueError`）、非字符串消息与未知参数
  （`TypeError`）。此时不会发起网络请求。
- **发送失败**不抛出异常：`send()` 返回 `ok` 为假的结果，`error` 说明原因，网络异常保留在
  `exception` 里。

```python
from ipush import Bark, UnsupportedFormatError

try:
    Bark(token='k').send('iPush test', format='markdown')  # Bark 只支持 text
except UnsupportedFormatError as exc:
    print(exc)  # [bark] 不支持格式 'markdown', 可用格式: text
```

```python
from ipush import Bark

res = Bark(token='k').send('iPush test')
if not res.ok:
    print(res.error)      # 例如 'HTTP 400' 或 '业务判据未满足: code 期望为 200'
    print(res.exception)  # 网络错误时为原始异常, 否则为 None
```

偏好异常风格时，用 `raise_for_error()` 把失败结果转成异常：

```python
from ipush import Bark, PushError

try:
    Bark(token='k').send('iPush test').raise_for_error()
except PushError as exc:
    print(exc)  # 只有发送失败才会执行到这里
```

## 下一步

- [统一接口](03-interface.md)：构造参数、发送选项、结果字段与异常边界的完整约定。
- [推送平台](04-providers.md)：各平台的凭据、格式与请求细节。
- [工厂与第三方平台接入](06-factory.md)：按名称创建平台，或接入自己的平台。
