import time

from .._provider import Credential
from .._provider import Provider
from ..utils.helper import signature


class Dingtalk(Provider):
    """钉钉群机器人"""

    name = 'dingtalk'
    base_url = 'https://oapi.dingtalk.com'
    path = '/robot/send'
    credentials = (
        Credential('token'),
        Credential('secret', required=False),
    )
    formats = ('text', 'markdown')
    supports_title = True
    default_title = '新消息'
    success = ('errcode', 0)

    def build_query(self, options):
        query = {'access_token': self.token}
        if self.secret:
            timestamp = str(round(time.time() * 1000))
            query['timestamp'] = timestamp
            query['sign'] = signature(self.secret, timestamp, 0)
        return query

    def build_body(self, message, title, format, options):
        if format == 'markdown':
            return {
                'msgtype': 'markdown',
                'markdown': {'title': title, 'text': message},
            }
        return {'msgtype': 'text', 'text': {'title': title, 'content': message}}
