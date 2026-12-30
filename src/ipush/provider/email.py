"""Email 平台：通过 SMTP 发送邮件通知。"""

from __future__ import annotations

import email.policy
import email.utils
import re
from email.message import EmailMessage
from typing import Any
from urllib.parse import urlsplit

from .._provider import Credential
from .._provider import Provider
from .._version import __version__
from ..errors import ProviderConfigError
from ..result import PushResult

# 协议前缀 -> 安全模式
SCHEME_SECURITY = {
    'smtp': 'opportunistic',
    'smtps': 'ssl',
    'smtp+starttls': 'starttls',
}
# 无协议前缀时, 端口 -> 安全模式
PORT_SECURITY = {465: 'ssl', 587: 'starttls'}
DEFAULT_PORTS = {'ssl': 465, 'starttls': 587, 'opportunistic': 25}
# 用户名@域名: 用户名不含空白与地址中的分隔符, 域名的各标签由字母、数字、下划线或连字符组成。
# 用白名单而不是只排除 @ 与空白, 否则 "地址:标签" 这类写法会整段被当作地址, 直到服务器才拒收。
ADDRESS_PATTERN = re.compile(r'^[^\s<>@,;:"\[\]()\\]+@[\w-]+(\.[\w-]+)*$')
HOSTNAME_PATTERN = re.compile(r'^[\w-]+(\.[\w-]+)*$')
RECIPIENT_SEPARATORS = re.compile(r'[\s,;]+')


def _parse_server(base_url: str) -> tuple[str, int, str]:
    """解析服务器地址，返回 (主机, 端口, 安全模式)。"""
    scheme, separator, remainder = base_url.strip().partition('://')
    if separator:
        security = SCHEME_SECURITY.get(scheme.lower())
        if security is None:
            raise ProviderConfigError(
                f'[email] 不支持的服务器地址协议 {scheme.lower()!r}, '
                f'可用: {", ".join(SCHEME_SECURITY)}'
            )
    else:
        security = None
        remainder = scheme

    parts = urlsplit('//' + remainder)
    try:
        port = parts.port
    except ValueError:
        raise ProviderConfigError('[email] 服务器地址中的端口无效') from None
    if not parts.hostname:
        raise ProviderConfigError('[email] 服务器地址缺少主机名')
    if not HOSTNAME_PATTERN.fullmatch(parts.hostname):
        raise ProviderConfigError('[email] 服务器地址中的主机名无效')
    if parts.username is not None or parts.password is not None:
        raise ProviderConfigError(
            '[email] 服务器地址不能内嵌用户名或密码, 请改用认证参数提供'
        )
    if port is not None and not 1 <= port <= 65535:
        raise ProviderConfigError('[email] 服务器地址中的端口无效')

    if port is None:
        port = DEFAULT_PORTS[security or 'opportunistic']
    elif security is None:
        security = PORT_SECURITY.get(port, 'opportunistic')
    return parts.hostname, port, security or 'opportunistic'


def _parse_recipients(value: Any) -> list[str]:
    """把字符串或列表形式的收件人解析为地址列表。"""
    if isinstance(value, str):
        pieces = [value]
    elif isinstance(value, (list, tuple, set, frozenset)):
        pieces = list(value)
    else:
        raise ProviderConfigError('[email] to 必须是邮件地址字符串或邮件地址列表')

    addresses = []
    for piece in pieces:
        addresses.extend(a for a in RECIPIENT_SEPARATORS.split(str(piece)) if a)
    if not addresses:
        raise ProviderConfigError('[email] to 中没有可用的收件人')
    for address in addresses:
        if not ADDRESS_PATTERN.match(address):
            raise ProviderConfigError(f'[email] to 中含有非邮件地址的片段: {address!r}')
    return addresses


class Email(Provider):
    """Email（SMTP）"""

    name = 'email'
    channel = 'smtp'
    credentials = (
        Credential('from_addr'),
        Credential('to'),
        Credential('username', required=False),
        Credential('password', required=False),
    )
    formats = ('text', 'html')
    supports_title = True
    default_title = '新消息'

    def __init__(self, **config) -> None:
        super().__init__(**config)
        if not self.base_url.strip():
            raise ProviderConfigError('[email] 缺少 SMTP 服务器地址 base_url')
        self._host, self._port, self._security = _parse_server(self.base_url)

        # 信封只接受地址, 邮件头保留显示名
        display_name, address = email.utils.parseaddr(self.from_addr)
        if not ADDRESS_PATTERN.match(address):
            raise ProviderConfigError('[email] from_addr 中无法解析出发件人地址')
        self._from_name = display_name
        self._from_address = address

        self._to = _parse_recipients(self.to)

        if bool(self.username) != bool(self.password):
            missing = 'password' if self.username else 'username'
            raise ProviderConfigError(
                f'[email] username 与 password 必须成对提供, 缺少 {missing}'
            )

    def build_body(self, message, title, format, options):
        return {
            'subject': title,
            'content': message,
            'subtype': 'html' if format == 'html' else 'plain',
        }

    def deliver(self, body: dict[str, Any]) -> PushResult:
        mail = self._build_message(body)
        try:
            code, response = type(self).smtp.send(
                mail,
                host=self._host,
                port=self._port,
                security=self._security,
                from_addr=self._from_address,
                to=self._to,
                username=self.username,
                password=self.password,
                timeout=self.timeout,
                verify=self.verify,
            )
        except OSError as exc:
            return PushResult(
                ok=False,
                provider=type(self).name,
                error=f'{type(exc).__name__}: {exc}',
                exception=exc,
            )
        return PushResult(
            ok=True,
            provider=type(self).name,
            status_code=code,
            response=response,
        )

    def _build_message(self, body: dict[str, Any]) -> EmailMessage:
        mail = EmailMessage()
        mail['From'] = email.utils.formataddr((self._from_name, self._from_address))
        mail['To'] = ', '.join(self._to)
        mail['Subject'] = body['subject']
        mail['Date'] = email.utils.formatdate(localtime=True)
        mail['Message-ID'] = email.utils.make_msgid(
            domain=self._from_address.rpartition('@')[2]
        )
        mail['User-Agent'] = f'ipush/{__version__}'
        for name, value in self.extra_headers.items():
            mail[name] = value
        # 纯 ASCII 用 7bit; 含非 ASCII 字符时用 base64, 兼容不接纳 8BITMIME 的服务器
        mail.set_content(
            body['content'],
            subtype=body['subtype'],
            cte=None if body['content'].isascii() else 'base64',
        )
        return mail
