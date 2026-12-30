from .._provider import Credential
from .._provider import Provider


class Notify(Provider):
    """Notify"""

    name = 'notify'
    base_url = 'https://notify.dev'
    path = '/api/v1/notify'
    credentials = (
        Credential('token'),
        Credential('user_id'),
    )
    supports_title = True
    default_title = '新消息'

    def build_headers(self):
        return {'Authorization': self.token}

    def build_body(self, message, title, format, options):
        return {
            'user_id': self.user_id,
            'title': title,
            'body': message,
        }

    def is_success(self, data):
        return bool(isinstance(data, dict) and data.get('notification_id'))
