import re
import time

from .._provider import Credential
from .._provider import Option
from .._provider import Provider
from ..errors import ProviderConfigError
from ..result import PushResult

# SendKey 的格式: scx-<uid>-<24位base62>, 第一段数字即专属推送域名的 <uid>
SENDKEY_PATTERN = re.compile(r'^scx-(\d+)-([A-Za-z0-9]{24})$')
# 429 时按 Retry-After 退避的上限 (秒); 防火墙窗口为滚动 24 小时, 超过上限不等待
RETRY_AFTER_LIMIT = 60


class SCMax(Provider):
    """Server酱 Max"""

    name = 'scmax'

    # 没有默认地址: 请求地址由 SendKey 推导 (见 build_url), 不接受 base_url 覆盖
    base_url = ''
    path = '/v1/send'
    credentials = (Credential('sendkey'),)
    formats = ('text', 'markdown')
    supports_title = True
    default_title = '新消息'
    # 接收端没有统一的业务成功码: 以响应 JSON 的 pushid 非空为准
    success = None
    options = (
        Option('short'),
        Option('tags'),
        Option('noip'),
    )

    def __init__(self, **config) -> None:
        super().__init__(**config)
        match = SENDKEY_PATTERN.match(str(self.sendkey))
        if not match:
            # 凭据等同于账号: 错误信息不回显取值
            raise ProviderConfigError(
                f'[{type(self).name}] sendkey 须为 scx-<uid>-<24位base62> 格式'
            )
        self.uid = match[1]

    def build_url(self):
        # 专属域名由 SendKey 推导; 服务端校验 Host 归属, 覆盖地址只会得到 host_mismatch
        return f'https://{self.uid}.max.ft07.com{type(self).path}'

    def build_headers(self):
        return {'Authorization': f'Bearer {self.sendkey}'}

    def build_body(self, message, title, format, options):
        body = {'title': title, 'desp': message}
        # 未提供的可选字段不进入请求体 (截断与去重由服务端处理)
        if options['short']:
            body['short'] = options['short']
        if options['tags']:
            body['tags'] = options['tags']
        if options['noip']:
            body['noip'] = options['noip']
        return body

    def is_success(self, data):
        """服务端受理后返回 pushid (与 message_id 相同)。"""
        return isinstance(data, dict) and bool(data.get('pushid'))

    def send(self, message, *, title=None, format=None, **options):
        result = super().send(message, title=title, format=format, **options)
        if result.status_code != 429:
            return result
        retry_after = ''
        if result.response is not None:
            retry_after = result.response.headers.get('Retry-After') or ''
        if (
            not str(retry_after).isdigit()
            or not 0 < int(retry_after) <= RETRY_AFTER_LIMIT
        ):
            # 缺失、非法或超过退避上限 (防火墙窗口可达 24 小时): 不等待、不重试
            return self._with_retry_note(result)
        # 只重试一次, 绝不死循环
        time.sleep(int(retry_after))
        return super().send(message, title=title, format=format, **options)

    def _with_retry_note(self, result):
        """把 429 的 Retry-After 秒数写进失败结果, 便于调用方排查。"""
        retry_after = ''
        if result.response is not None:
            retry_after = result.response.headers.get('Retry-After') or ''
        note = f'HTTP 429 (Retry-After={retry_after or "缺失"}, 上限 {RETRY_AFTER_LIMIT} 秒, 未重试)'
        return PushResult(
            ok=False,
            provider=result.provider,
            status_code=result.status_code,
            data=result.data,
            error=note,
            exception=result.exception,
            response=result.response,
        )
