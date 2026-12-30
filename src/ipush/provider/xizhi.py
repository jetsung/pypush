from .._provider import Credential
from .._provider import Provider


class Xizhi(Provider):
    """息知"""

    name = 'xizhi'
    base_url = 'https://xizhi.qqoq.net'
    path = '/{token}.send'
    credentials = (Credential('token'),)
    supports_title = True
    default_title = ''
    success = ('code', 200)

    def build_body(self, message, title, format, options):
        if title:
            return {'title': title, 'content': message}
        # 息知要求标题非空: 未提供标题时以消息作为标题、内容置空
        return {'title': message, 'content': ''}
