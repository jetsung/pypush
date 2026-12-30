from .._provider import Credential
from .._provider import Provider


class Bark(Provider):
    """Bark（iOS）"""

    name = 'bark'
    base_url = 'https://api.day.app'
    path = '/push'
    credentials = (Credential('token'),)
    supports_title = True
    default_title = '新消息'
    success = ('code', 200)

    def build_body(self, message, title, format, options):
        return {
            'title': title,
            'body': message,
            'device_key': self.token,
        }
