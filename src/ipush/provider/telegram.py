from .._provider import Credential
from .._provider import Provider


class Telegram(Provider):
    """Telegram Bot"""

    name = 'telegram'
    base_url = 'https://api.telegram.org'
    path = '/bot{token}/sendMessage'
    credentials = (
        Credential('token'),
        Credential('chat_id'),
    )
    success = ('ok', True)

    def build_body(self, message, title, format, options):
        return {
            'chat_id': self.chat_id,
            'text': message,
        }
