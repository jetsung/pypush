import base64
import re

from .._provider import Credential
from .._provider import Provider
from ..errors import ProviderConfigError

# 参数映射字符串取值里的占位符 (较长的名字放前面)
PLACEHOLDER = re.compile(r'\{(message_b64|message|title)\}')
# 未提供 params 时的参数映射
DEFAULT_PARAMS = {'title': '{title}', 'text': '{message}'}


def _references_message(value):
    """params 的字符串取值是否引用了消息 ({message} 或 {message_b64})。"""
    return '{message}' in value or '{message_b64}' in value


def _render(value, message, title):
    """替换字符串取值里的占位符; 其他花括号与其他类型的取值原样保留。"""
    if not isinstance(value, str):
        return value

    def replace(match):
        name = match[1]
        if name == 'message':
            return message
        if name == 'title':
            return title
        # {message_b64}: 消息的 URL-safe Base64, 保留填充的 =
        return base64.urlsafe_b64encode(message.encode()).decode('ascii')

    # 一次扫描完成替换, 消息里出现的占位符不会被再次替换
    return PLACEHOLDER.sub(replace, value)


class _WebhookBase(Provider, abstract=True):
    """三种投递方式的公共部分: 地址、参数映射与成功判定。"""

    # 没有默认地址: base_url 是调用方给定的完整请求地址
    base_url = ''
    path = ''
    formats = ('text',)
    supports_title = True
    # 接收端没有统一的标题字段: 未提供时不发送
    default_title = ''
    credentials = (Credential('params', required=False),)
    # 接收端的业务码各不相同: 只看 HTTP 状态
    success = None

    def __init__(self, **config) -> None:
        super().__init__(**config)
        if not str(self.base_url).strip():
            raise ProviderConfigError(f'[{type(self).name}] 缺少请求地址 base_url')
        if self.params is None:
            self.params = DEFAULT_PARAMS
        elif not isinstance(self.params, dict) or not any(
            isinstance(value, str) and _references_message(value)
            for value in self.params.values()
        ):
            # 消息不能因为映射写错而丢失
            raise ProviderConfigError(
                f'[{type(self).name}] params 须为映射, '
                '且至少有一个字符串取值包含 {message} 或 {message_b64}'
            )

    def build_url(self):
        # 原样使用: 不去掉末尾的斜杠, 地址里已有的查询参数保留
        return self.base_url

    def build_body(self, message, title, format, options):
        body = {}
        for name, value in self.params.items():
            value = _render(value, message, title)
            # 取值为空的字段不进入请求
            if value is None or value == '':
                continue
            body[name] = value
        return body


class Webhook(_WebhookBase):
    """Webhook（POST JSON）"""

    name = 'webhook'


class WebhookForm(_WebhookBase):
    """Webhook（POST 表单）"""

    name = 'webhook-form'
    encoding = 'form'


class WebhookGet(_WebhookBase):
    """Webhook（GET，参数进查询串）"""

    name = 'webhook-get'
    method = 'GET'
