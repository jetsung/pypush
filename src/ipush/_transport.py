"""传输层。

协议经传输层发出请求；测试可替换为记录请求的假实现，避免真实网络调用。
HTTP 传输用于 Webhook 类平台，SMTP 传输用于邮件平台。
"""

from __future__ import annotations

import email.message
import email.policy
import smtplib
import ssl
from dataclasses import dataclass
from dataclasses import field

import requests


class UnencryptedConnectionError(OSError):
    """连接未能升级为 TLS，拒绝在明文连接上发送凭据。"""


@dataclass
class TransportResponse:
    """与具体 HTTP 库无关的响应快照。"""

    status_code: int
    content: bytes
    headers: dict[str, str] = field(default_factory=dict)
    url: str = ''


class RequestsTransport:
    """基于 requests 的默认传输实现。"""

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        data: bytes | None = None,
        timeout: float | None = None,
        proxies: dict[str, str] | None = None,
        verify: bool = True,
    ) -> TransportResponse:
        with requests.Session() as session:
            response = session.request(
                method,
                url,
                headers=headers,
                data=data,
                timeout=timeout,
                proxies=proxies,
                verify=verify,
            )
        return TransportResponse(
            status_code=response.status_code,
            content=response.content,
            headers=dict(response.headers),
            url=response.url,
        )


class SmtpTransport:
    """基于 smtplib 的 SMTP 传输实现。

    security 取值: 'ssl' 为隐式 TLS, 'starttls' 为强制升级,
    'opportunistic' 为服务器支持则升级、否则保持明文。
    """

    def send(
        self,
        message: email.message.EmailMessage,
        *,
        host: str,
        port: int,
        security: str,
        from_addr: str,
        to: list[str],
        username: str | None = None,
        password: str | None = None,
        timeout: float | None = None,
        verify: bool = True,
    ) -> tuple[int, bytes]:
        """投递一封邮件，返回服务器对邮件数据的应答码与应答文本。"""
        context = ssl.create_default_context()
        if not verify:
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE

        if security == 'ssl':
            server = smtplib.SMTP_SSL(host, port, timeout=timeout, context=context)
        else:
            server = smtplib.SMTP(host, port, timeout=timeout)
        with server:
            server.ehlo()
            if security == 'starttls' and not server.has_extn('starttls'):
                raise smtplib.SMTPNotSupportedError('服务器不支持 STARTTLS')
            if security != 'ssl' and server.has_extn('starttls'):
                server.starttls(context=context)
                server.ehlo()
            elif security == 'opportunistic' and username and password:
                # 未能升级为 TLS: 拒绝在明文连接上发送凭据
                raise UnencryptedConnectionError('连接未加密, 拒绝发送凭据')

            if username and password:
                server.login(username, password)
            # mail() / rcpt() 只返回应答码而不抛异常, 须自行检查
            code, response = server.mail(from_addr)
            if code != 250:
                raise smtplib.SMTPSenderRefused(code, response, from_addr)
            refused = {}
            for recipient in to:
                code, response = server.rcpt(recipient)
                # 251 表示用户非本地, 服务器将转发
                if code not in (250, 251):
                    refused[recipient] = (code, response)
            if refused:
                server.rset()
                raise smtplib.SMTPRecipientsRefused(refused)
            # data() 对 str 按 ASCII 编码, 非 ASCII 正文必须以 bytes 传入
            return server.data(message.as_bytes(policy=email.policy.SMTP))
