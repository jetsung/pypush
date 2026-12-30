from .._provider import Credential
from .._provider import Provider


class Chanify(Provider):
    """Chanify（iOS）"""

    name = 'chanify'
    base_url = 'https://api.chanify.net'
    path = '/v1/sender/{token}'
    credentials = (Credential('token'),)

    def build_body(self, message, title, format, options):
        return {'text': message}
