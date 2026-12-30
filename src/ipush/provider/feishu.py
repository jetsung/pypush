import time

from .._provider import Credential
from .._provider import Provider
from ..utils.helper import signature


class Feishu(Provider):
    """飞书群机器人"""

    name = 'feishu'
    base_url = 'https://open.feishu.cn'
    path = '/open-apis/bot/v2/hook/{token}'
    credentials = (
        Credential('token'),
        Credential('secret', required=False),
    )
    success = ('code', 0)

    def build_body(self, message, title, format, options):
        body = {'msg_type': 'text', 'content': {'text': message}}
        if self.secret:
            body.update(self._sign())
        return body

    def _sign(self):
        timestamp = str(round(time.time()))
        return {
            'timestamp': timestamp,
            'sign': signature(self.secret, timestamp, 1),
        }


class Lark(Feishu):
    """Lark 群机器人"""

    name = 'lark'
    base_url = 'https://open.larksuite.com'
