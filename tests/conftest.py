import itertools
import smtplib
import uuid
from operator import itemgetter

import pytest

from ipush._transport import TransportResponse
from ipush._transport import UnencryptedConnectionError


class FakeSmtpTransport:
    """记录 SMTP 投递并按预设返回应答或抛出异常的假传输层。

    starttls 表示服务器是否通告 STARTTLS，用于模拟明文连接能否升级。
    """

    def __init__(
        self,
        seq=None,
        code=250,
        response=b'OK',
        exception=None,
        starttls=True,
    ):
        self._seq = seq if seq is not None else itertools.count()
        self.code = code
        self.response = response
        self.exception = exception
        self.starttls = starttls
        self.deliveries = []

    def send(
        self,
        message,
        *,
        host,
        port,
        security,
        from_addr,
        to,
        username=None,
        password=None,
        timeout=None,
        verify=True,
    ):
        self.deliveries.append(
            {
                'seq': next(self._seq),
                'message': message,
                'host': host,
                'port': port,
                'security': security,
                'from_addr': from_addr,
                'to': list(to),
                'username': username,
                'password': password,
                'timeout': timeout,
                'verify': verify,
            }
        )
        if self.exception is not None:
            raise self.exception
        if security == 'starttls' and not self.starttls:
            raise smtplib.SMTPNotSupportedError('服务器不支持 STARTTLS')
        if security == 'opportunistic' and not self.starttls:
            if username and password:
                raise UnencryptedConnectionError('连接未加密, 拒绝发送凭据')
        return self.code, self.response


class FakeTransport:
    """记录请求并按预设返回响应或抛出异常的假传输层。"""

    def __init__(self, status_code=200, content=b'{}', exception=None):
        self.status_code = status_code
        self.content = content
        self.exception = exception
        self.requests = []
        self._seq = itertools.count()
        self.smtp = FakeSmtpTransport(seq=self._seq)

    def request(
        self,
        method,
        url,
        *,
        headers=None,
        data=None,
        timeout=None,
        proxies=None,
        verify=True,
    ):
        self.requests.append(
            {
                'seq': next(self._seq),
                'method': method,
                'url': url,
                'headers': headers,
                'data': data,
                'timeout': timeout,
                'proxies': proxies,
                'verify': verify,
            }
        )
        if self.exception is not None:
            raise self.exception
        return TransportResponse(
            status_code=self.status_code, content=self.content, url=url
        )

    @property
    def deliveries(self):
        """HTTP 请求与 SMTP 投递的合并记录，按发生顺序排序。"""
        return sorted(self.requests + self.smtp.deliveries, key=itemgetter('seq'))


@pytest.fixture
def title():
    return 'iPush'


@pytest.fixture
def message():
    return 'iPush test'


@pytest.fixture
def custom_message():
    return 'iPush test custom url'


@pytest.fixture
def unique_message():
    """带唯一后缀的消息, 用于对重复内容限流的平台（如 Showdoc）。"""
    return f'iPush test {uuid.uuid4().hex[:8]}'


@pytest.fixture
def markdown_message():
    return '[**iPush**](https://git.jetsung.com/jetsung/pypush) test markdown'


@pytest.fixture
def fake_transport():
    """未接入协议的假传输层实例，可自定义响应或异常后手动接入。"""
    return FakeTransport()


@pytest.fixture
def patched_transport(fake_transport, monkeypatch):
    """以假传输层替换协议基类的默认传输（HTTP 与 SMTP），使发送不产生真实网络调用。"""
    monkeypatch.setattr('ipush._provider.Provider.http', fake_transport)
    monkeypatch.setattr('ipush._provider.Provider.smtp', fake_transport.smtp)
    return fake_transport
