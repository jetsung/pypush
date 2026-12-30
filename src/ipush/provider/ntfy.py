import base64
import re

from .._provider import Credential
from .._provider import Option
from .._provider import Provider
from ..errors import ProviderConfigError

TOPIC_PATTERN = re.compile(r'^[-_A-Za-z0-9]{1,64}$')


def _split_tags(value):
    """标签接受以逗号分隔的字符串或字符串序列, 统一为去空白、去空项的列表。"""
    if not value:
        return []
    items = value.split(',') if isinstance(value, str) else value
    return [str(item).strip() for item in items if str(item).strip()]


class Ntfy(Provider):
    """ntfy（含自建服务器）"""

    # 以 JSON 向服务器根地址发布; 省略 title 时服务器显示主题短地址
    name = 'ntfy'
    base_url = 'https://ntfy.sh'
    path = '/'
    credentials = (
        Credential('topic'),
        Credential('token', required=False),
        Credential('username', required=False),
        Credential('password', required=False),
    )
    formats = ('text', 'markdown')
    supports_title = True
    default_title = ''
    options = (
        Option('priority', default=3, choices=(1, 2, 3, 4, 5)),
        Option('tags'),
        Option('click'),
        Option('icon'),
        Option('attach'),
        Option('filename'),
        Option('delay'),
    )
    success = ('event', 'message')

    def __init__(self, **config) -> None:
        super().__init__(**config)
        # 主题名等同于密码: 错误信息只说明规则, 不回显取值
        if not isinstance(self.topic, str) or not TOPIC_PATTERN.match(self.topic):
            raise ProviderConfigError(
                '[ntfy] topic 须只含字母、数字、下划线与连字符, 且不超过 64 个字符'
            )
        if bool(self.username) != bool(self.password):
            missing = 'password' if self.username else 'username'
            raise ProviderConfigError(
                f'[ntfy] username 与 password 必须成对提供, 缺少 {missing}'
            )

    def build_headers(self):
        if self.token:
            return {'Authorization': f'Bearer {self.token}'}
        if self.username and self.password:
            # str.encode() 默认按 UTF-8 编码: 非 ASCII 的用户名与口令按 Latin-1 编码会出错
            pair = f'{self.username}:{self.password}'.encode()
            return {'Authorization': 'Basic ' + base64.b64encode(pair).decode('ascii')}
        return {}

    def build_body(self, message, title, format, options):
        body = {
            'topic': self.topic,
            'message': message,
            'priority': options['priority'],
        }
        if format == 'markdown':
            body['markdown'] = True
        if title:
            body['title'] = title
        tags = _split_tags(options['tags'])
        if tags:
            body['tags'] = tags
        # 未提供的选项不进入请求体
        for name in ('click', 'icon', 'attach', 'filename', 'delay'):
            if options[name]:
                body[name] = options[name]
        return body
