from .._provider import Credential
from .._provider import Provider


class PushPlus(Provider):
    """PushPlus（微信公众号）"""

    name = 'pushplus'
    base_url = 'https://www.pushplus.plus'
    path = '/send'
    credentials = (Credential('token'),)
    formats = ('html', 'markdown', 'text', 'json')
    supports_title = True
    default_title = '新消息'
    success = ('code', 200)

    def build_body(self, message, title, format, options):
        template = 'txt' if format == 'text' else format
        return {
            'token': self.token,
            'title': title,
            'content': message,
            'template': template,
        }
