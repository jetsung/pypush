from .._provider import Credential
from .._provider import Provider


class WeCom(Provider):
    """企业微信群机器人"""

    name = 'wecom'
    base_url = 'https://qyapi.weixin.qq.com'
    path = '/cgi-bin/webhook/send'
    credentials = (Credential('token'),)
    formats = ('text', 'markdown')
    success = ('errcode', 0)

    def build_query(self, options):
        return {'key': self.token}

    def build_body(self, message, title, format, options):
        if format == 'markdown':
            return {'msgtype': 'markdown', 'markdown': {'content': message}}
        return {'msgtype': 'text', 'text': {'content': message}}
