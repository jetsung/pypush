import uuid
from html.parser import HTMLParser
from urllib.parse import quote

from .._provider import Credential
from .._provider import Provider
from ..errors import ProviderConfigError


class _PlainText(HTMLParser):
    """收集 HTML 中的文本节点, 作为富文本消息的纯文本回退。"""

    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def _plain_text(html_message):
    parser = _PlainText()
    parser.feed(html_message)
    parser.close()
    return ''.join(parser.parts).strip()


class Matrix(Provider):
    """Matrix（含自建服务器）"""

    # Matrix 是去中心化协议, 没有默认服务器: 令牌只能发往调用方指定的地址
    # 消息没有标题字段; 经事务端点以 PUT 发送, 事务 ID 由 build_url 生成
    name = 'matrix'
    method = 'PUT'
    credentials = (
        Credential('token'),
        Credential('room_id'),
    )
    formats = ('text', 'html')
    success = None

    def __init__(self, **config) -> None:
        super().__init__(**config)
        if not str(self.base_url).strip():
            raise ProviderConfigError('[matrix] 缺少服务器地址 base_url')
        if not str(self.room_id).startswith(('!', '#')):
            raise ProviderConfigError(
                '[matrix] room_id 须为以 ! 开头的房间 ID 或以 # 开头的房间别名'
            )

    def build_url(self):
        room = quote(self.room_id, safe='!:')  # 别名中的 # 必须编码
        return (
            f'{self.base_url.rstrip("/")}/_matrix/client/v3'
            f'/rooms/{room}/send/m.room.message/{uuid.uuid4().hex}'
        )

    def build_headers(self):
        return {'Authorization': f'Bearer {self.token}'}

    def build_body(self, message, title, format, options):
        if format == 'html':
            return {
                'msgtype': 'm.text',
                'body': _plain_text(message) or message,
                'format': 'org.matrix.custom.html',
                'formatted_body': message,
            }
        return {'msgtype': 'm.text', 'body': message}

    def is_success(self, data):
        """服务器以事件 ID 确认消息已入库。"""
        return isinstance(data, dict) and bool(data.get('event_id'))
