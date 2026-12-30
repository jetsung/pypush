from .._provider import Credential
from .._provider import Provider


class Showdoc(Provider):
    """Showdoc"""

    name = 'showdoc'
    base_url = 'https://push.showdoc.com.cn'
    path = '/server/api/push/{token}'
    credentials = (Credential('token'),)
    supports_title = True
    default_title = '新消息'
    success = ('error_code', 0)

    def build_body(self, message, title, format, options):
        return {
            'title': title,
            'content': message,
        }
