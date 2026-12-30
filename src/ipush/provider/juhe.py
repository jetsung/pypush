from .._provider import Credential
from .._provider import Provider


class Juhe(Provider):
    """聚合云推"""

    name = 'juhe'
    base_url = 'https://tui.juhe.cn'
    path = '/api/plus/pushApi'
    encoding = 'form'
    credentials = (
        Credential('token'),
        Credential('service_id'),
    )
    formats = ('text', 'html', 'markdown', 'json')
    supports_title = True
    default_title = '新消息'
    success = ('code', 200)

    def build_body(self, message, title, format, options):
        doc_type = 'txt' if format == 'text' else format
        return {
            'token': self.token,
            'service_id': self.service_id,
            'title': title,
            'content': message,
            'doc_type': doc_type,
        }
