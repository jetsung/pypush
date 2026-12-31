from .._provider import Credential
from .._provider import Option
from .._provider import Provider
from ..errors import ProviderConfigError
from ..result import PushResult


class PushMe(Provider):
    """PushMe"""

    name = 'pushme'
    base_url = 'https://push.i-i.me'
    path = '/'
    encoding = 'form'
    # 使用 temp_key 时可以不填 push_key, 但两者不能都缺
    credentials = (
        Credential('push_key', required=False),
        Credential('temp_key', required=False),
    )
    formats = ('text', 'markdown', 'html', 'url')
    supports_title = True
    default_title = '新消息'
    # 响应是纯文本 success 或失败原因, 不是 JSON: 覆盖 send() 按文本判定
    success = None
    options = (Option('date'),)

    def __init__(self, **config) -> None:
        super().__init__(**config)
        if not self.push_key and not self.temp_key:
            # 凭据等同于收件地址: 错误信息不回显取值
            raise ProviderConfigError(
                f'[{type(self).name}] push_key 与 temp_key 至少提供其一'
            )

    def build_body(self, message, title, format, options):
        body = {'title': title, 'content': message, 'type': format}
        if self.push_key:
            body['push_key'] = self.push_key
        if self.temp_key:
            body['temp_key'] = self.temp_key
        if options['date']:
            body['date'] = options['date']
        return body

    def send(self, message, *, title=None, format=None, **options):
        result = super().send(message, title=title, format=format, **options)
        if result.response is None:
            # 网络异常等没有响应的情形, 原样返回
            return result
        text = result.response.content.decode('utf-8', errors='replace').strip()
        if text == 'success':
            if result.ok:
                return result
            return PushResult(
                ok=True,
                provider=result.provider,
                status_code=result.status_code,
                data=result.data,
                response=result.response,
            )
        if result.ok:
            # HTTP 2xx 但文本不是 success: 业务失败, 失败原因即响应文本
            return PushResult(
                ok=False,
                provider=result.provider,
                status_code=result.status_code,
                data=result.data,
                error=text,
                response=result.response,
            )
        # HTTP 非 2xx: 以响应文本作为更具体的失败原因
        return PushResult(
            ok=False,
            provider=result.provider,
            status_code=result.status_code,
            data=result.data,
            error=text or result.error,
            exception=result.exception,
            response=result.response,
        )
