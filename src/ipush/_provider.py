"""推送平台接入协议。

平台以类属性声明自身差异（注册名、地址、凭据、格式、标题支持、编码、
成功判据、选项），只需实现 build_body 完成字段映射；构造、校验、序列化
与发送流程由 Provider 统一承担。HTTP 以外的通道由平台声明 channel 并
实现 deliver() 自行投递。
"""

from __future__ import annotations

import json
import re
from abc import ABC
from abc import abstractmethod
from dataclasses import dataclass
from typing import Any
from typing import ClassVar
from urllib.parse import urlencode

import requests

from ._transport import RequestsTransport
from ._transport import SmtpTransport
from ._transport import TransportResponse
from ._version import __version__
from .errors import ProviderConfigError
from .errors import UnsupportedFormatError
from .result import PushResult

NAME_PATTERN = re.compile(r'^[a-z0-9_-]+$')
SNAKE_CASE_PATTERN = re.compile(r'^[a-z][a-z0-9_]*$')

GENERAL_CONFIG = ('base_url', 'timeout', 'proxies', 'verify', 'headers')
SEND_FIXED_PARAMS = ('message', 'title', 'format')
ENCODINGS = ('json', 'form')
DEFAULT_TIMEOUT = 10
# 不带请求体的 HTTP 方法: 请求体钩子返回的字段映射改为查询参数
BODYLESS_METHODS = ('GET', 'HEAD')

CONTENT_TYPES = {
    'json': 'application/json',
    'form': 'application/x-www-form-urlencoded',
}

_MISSING = object()


@dataclass(frozen=True)
class Credential:
    """平台凭据声明：名称与是否必填。"""

    name: str
    required: bool = True


@dataclass(frozen=True)
class Option:
    """平台特有发送选项：名称、默认值与可选的允许取值集合。"""

    name: str
    default: Any = None
    choices: tuple[Any, ...] | None = None


def _validate_declaration(cls) -> None:
    """在类定义时校验平台声明，错误在导入期暴露而不是发送时。"""
    name = getattr(cls, 'name', None)
    if name is None:
        raise TypeError(f'平台类 {cls.__name__} 未声明注册名 name')
    if not isinstance(name, str):
        raise TypeError(f'平台类 {cls.__name__} 的注册名 name 必须为字符串')
    if not NAME_PATTERN.match(name):
        raise ValueError(f'[{name}] 注册名非法: 只允许小写字母、数字、连字符与下划线')

    formats = getattr(cls, 'formats', None)
    if not formats:
        raise ValueError(f'[{name}] 消息格式集合 formats 不能为空')
    if 'default_format' in cls.__dict__:
        if cls.default_format not in cls.formats:
            raise ValueError(
                f'[{name}] 默认格式 {cls.default_format!r} 不在 formats {cls.formats} 中'
            )
    else:
        cls.default_format = formats[0]

    if cls.encoding not in ENCODINGS:
        raise ValueError(
            f'[{name}] 请求编码 {cls.encoding!r} 非法: 只允许 {", ".join(ENCODINGS)}'
        )

    if cls.supports_title and getattr(cls, 'default_title', _MISSING) is _MISSING:
        raise ValueError(f'[{name}] 声明 supports_title=True 时必须声明 default_title')

    reserved = set(GENERAL_CONFIG) | set(SEND_FIXED_PARAMS)
    credential_names = set()
    for credential in cls.credentials:
        if not SNAKE_CASE_PATTERN.match(credential.name):
            raise ValueError(
                f'[{name}] 凭据名 {credential.name!r} 非法: 必须为 snake_case'
            )
        if credential.name in reserved:
            raise ValueError(f'[{name}] 凭据名 {credential.name!r} 与保留名冲突')
        if credential.name in credential_names:
            raise ValueError(f'[{name}] 凭据名 {credential.name!r} 重复声明')
        credential_names.add(credential.name)

    option_names = set()
    for option in cls.options:
        if not SNAKE_CASE_PATTERN.match(option.name):
            raise ValueError(f'[{name}] 选项名 {option.name!r} 非法: 必须为 snake_case')
        if option.name in reserved:
            raise ValueError(f'[{name}] 选项名 {option.name!r} 与保留名冲突')
        if option.name in credential_names:
            raise ValueError(f'[{name}] 选项名 {option.name!r} 与凭据名冲突')
        if option.name in option_names:
            raise ValueError(f'[{name}] 选项名 {option.name!r} 重复声明')
        option_names.add(option.name)


def _validate_channel(cls) -> None:
    """投递通道与投递钩子必须匹配，错误在类定义时暴露。"""
    implements_deliver = cls.deliver is not Provider.deliver
    if cls.channel != 'http' and not implements_deliver:
        raise TypeError(
            f'平台类 {cls.__name__} 声明了 {cls.channel!r} 通道, 必须实现 deliver()'
        )
    if cls.channel == 'http' and implements_deliver:
        raise TypeError(f'平台类 {cls.__name__} 使用 http 通道, 不得覆盖 deliver()')


class Provider(ABC):
    """推送平台协议基类。

    平台通过类属性声明差异::

        class Bark(Provider):
            name = 'bark'
            base_url = 'https://api.day.app'
            path = '/push'
            credentials = (Credential('token'),)
            supports_title = True
            default_title = '新消息'
            success = ('code', 200)

            def build_body(self, message, title, format, options):
                return {'title': title, 'body': message, 'device_key': self.token}

    HTTP 以外的通道另外声明 channel 并实现 deliver()，协议在参数校验之后
    把请求体交给它投递。
    """

    # —— 平台声明 ——
    name: ClassVar[str]
    base_url: ClassVar[str] = ''
    path: ClassVar[str] = ''
    method: ClassVar[str] = 'POST'
    encoding: ClassVar[str] = 'json'
    credentials: ClassVar[tuple[Credential, ...]] = ()
    formats: ClassVar[tuple[str, ...]] = ('text',)
    default_format: ClassVar[str]
    supports_title: ClassVar[bool] = False
    default_title: ClassVar[str | None]
    options: ClassVar[tuple[Option, ...]] = ()
    success: ClassVar[tuple[str, Any] | None] = None
    channel: ClassVar[str] = 'http'

    # —— 传输层（测试可替换）——
    http: ClassVar[RequestsTransport] = RequestsTransport()
    smtp: ClassVar[SmtpTransport] = SmtpTransport()

    def __init_subclass__(cls, abstract: bool = False, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        if not abstract:
            _validate_declaration(cls)
            _validate_channel(cls)

    def __init__(self, **config) -> None:
        declared = {credential.name for credential in type(self).credentials}
        values = dict(config)
        self.timeout = values.pop('timeout', DEFAULT_TIMEOUT)
        self.proxies = values.pop('proxies', None)
        self.verify = values.pop('verify', True)
        self.extra_headers = dict(values.pop('headers', None) or {})
        base_url = values.pop('base_url', None)
        self.base_url = base_url if base_url else type(self).base_url

        unknown = sorted(set(values) - declared)
        if unknown:
            raise TypeError(f'[{type(self).name}] 收到未知配置项: {", ".join(unknown)}')

        for credential in type(self).credentials:
            value = values.get(credential.name)
            if credential.required and not value:
                raise ProviderConfigError(
                    f'[{type(self).name}] 缺少必填凭据: {credential.name}'
                )
            setattr(self, credential.name, value)

    # —— 发送 ——
    def send(self, message, *, title=None, format=None, **options) -> PushResult:
        """发送通知。

        调用错误（空消息、不支持的格式、未声明或非法的选项）以异常抛出，
        不发起请求；发送失败（网络错误、HTTP 非 2xx、业务判据不成立）
        返回 ok 为假的 PushResult。
        """
        if not isinstance(message, str):
            raise TypeError(f'[{type(self).name}] message 必须为字符串')
        if not message.strip():
            raise ValueError(f'[{type(self).name}] message 不能为空')

        resolved_format = format if format is not None else type(self).default_format
        if resolved_format not in type(self).formats:
            raise UnsupportedFormatError(
                f'[{type(self).name}] 不支持格式 {resolved_format!r}, '
                f'可用格式: {", ".join(type(self).formats)}'
            )

        resolved_options = self._resolve_options(options)

        resolved_title = ''
        if type(self).supports_title:
            resolved_title = type(self).default_title or '' if title is None else title

        body = self.build_body(
            message, resolved_title, resolved_format, resolved_options
        )
        if type(self).channel != 'http':
            return self.deliver(body)

        url = self.build_url()
        bodyless = type(self).method.upper() in BODYLESS_METHODS
        headers = self._build_headers(has_body=not bodyless)
        query = self.build_query(resolved_options)
        if bodyless:
            # 字段映射与查询参数一并编码为查询参数, 同名的以查询参数钩子为准
            query = {**body, **query}
            data = None
        else:
            data = self._encode(body)
        if query:
            separator = '&' if '?' in url else '?'
            url = f'{url}{separator}{urlencode(query)}'

        response = self._dispatch(url, headers, data)
        if isinstance(response, PushResult):
            return response

        parsed = self._parse_json(response)
        if not 200 <= response.status_code < 300:
            return PushResult(
                ok=False,
                provider=type(self).name,
                status_code=response.status_code,
                data=parsed,
                error=f'HTTP {response.status_code}',
                response=response,
            )
        if not self.is_success(parsed):
            return PushResult(
                ok=False,
                provider=type(self).name,
                status_code=response.status_code,
                data=parsed,
                error=self._failure_reason(),
                response=response,
            )
        return PushResult(
            ok=True,
            provider=type(self).name,
            status_code=response.status_code,
            data=parsed,
            response=response,
        )

    def _resolve_options(self, options: dict[str, Any]) -> dict[str, Any]:
        declared = {option.name: option for option in type(self).options}
        unknown = sorted(set(options) - set(declared))
        if unknown:
            raise TypeError(
                f'[{type(self).name}] 收到未声明的选项: {", ".join(unknown)}'
            )
        resolved = {}
        for option in type(self).options:
            value = options.get(option.name, option.default)
            if option.choices is not None and value not in option.choices:
                raise ValueError(
                    f'[{type(self).name}] 选项 {option.name} 取值 {value!r} '
                    f'不在允许集合 {option.choices} 中'
                )
            resolved[option.name] = value
        return resolved

    def _build_headers(self, *, has_body: bool) -> dict[str, str]:
        headers = {'user-agent': f'ipush/{__version__}'}
        # 没有请求体的请求不附带 Content-Type
        if has_body:
            headers['content-type'] = CONTENT_TYPES[type(self).encoding]
        headers.update(self.extra_headers)
        headers.update(self.build_headers())
        return headers

    def _encode(self, body: dict[str, Any]) -> bytes:
        if type(self).encoding == 'json':
            return json.dumps(body, ensure_ascii=False).encode('utf-8')
        return urlencode(body).encode('utf-8')

    def _dispatch(self, url, headers, data):
        """经 HTTP 传输层发送；网络错误转换为失败结果而不是异常。"""
        try:
            # HTTP 方法名按约定大写, 不随声明时的大小写
            return type(self).http.request(
                type(self).method.upper(),
                url,
                headers=headers,
                data=data,
                timeout=self.timeout,
                proxies=self.proxies,
                verify=self.verify,
            )
        except requests.RequestException as exc:
            return PushResult(
                ok=False,
                provider=type(self).name,
                error=type(exc).__name__,
                exception=exc,
            )

    @staticmethod
    def _parse_json(response: TransportResponse) -> dict[str, Any] | None:
        try:
            data = json.loads(response.content.decode('utf-8'))
        except (ValueError, UnicodeDecodeError):
            return None
        return data if isinstance(data, dict) else None

    def _failure_reason(self) -> str:
        if type(self).success is not None:
            field, expected = type(self).success
            return f'业务判据未满足: {field} 期望为 {expected!r}'
        return '业务判据未满足'

    # —— 可选钩子 ——
    def build_url(self) -> str:
        """默认地址拼接: base_url 与 path（可含 {凭据名} 占位符）。"""
        base = self.base_url.rstrip('/')
        path = type(self).path
        if path:
            values = {
                credential.name: getattr(self, credential.name, None) or ''
                for credential in type(self).credentials
            }
            path = path.format(**values)
        return base + path

    def build_headers(self) -> dict[str, str]:
        """平台自定义请求头，叠加在协议默认头与调用方 headers 之上。"""
        return {}

    def build_query(self, options: dict[str, Any]) -> dict[str, Any]:
        """平台查询参数（如 access_token、签名）。"""
        return {}

    def is_success(self, data: dict[str, Any] | None) -> bool:
        """按 success 声明判定业务成功；判据为空时依赖 HTTP 2xx。"""
        if type(self).success is None:
            return True
        field, expected = type(self).success
        if not isinstance(data, dict):
            return False
        return data.get(field) == expected

    def deliver(self, body: dict[str, Any]) -> PushResult:
        """非 HTTP 通道的投递钩子，由平台实现。

        协议在参数校验之后调用；实现须把传输失败转换为 ok 为假的 PushResult，
        而不是抛出异常。
        """
        raise NotImplementedError(
            f'平台 {type(self).name} 声明了 {type(self).channel!r} 通道, 但未实现 deliver()'
        )

    # —— 平台必须实现的唯一钩子 ——
    @abstractmethod
    def build_body(self, message, title, format, options) -> dict[str, Any]:
        """把消息、标题、格式与选项映射为平台请求体。"""
