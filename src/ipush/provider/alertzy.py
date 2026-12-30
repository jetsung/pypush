from .._provider import Credential
from .._provider import Provider


class Alertzy(Provider):
    """Alertzy（iOS）"""

    name = 'alertzy'
    base_url = 'https://alertzy.app'
    path = '/send'
    encoding = 'form'
    credentials = (Credential('token'),)
    supports_title = True
    default_title = '新消息'
    success = ('response', 'success')

    def build_body(self, message, title, format, options):
        return {
            'accountKey': self.token,
            'title': title,
            'message': message,
        }
