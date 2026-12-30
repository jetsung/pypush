import email.message
import smtplib
import ssl

import pytest

from ipush._transport import SmtpTransport
from ipush._transport import UnencryptedConnectionError


class FakeSmtpLib:
    """控制假 SMTP 服务器的行为，并记录创建的连接。

    refuse 让服务器拒收信封: 'mail' 对应 MAIL FROM 的应答,
    'rcpt' 对应各收件人的应答。
    """

    def __init__(self):
        self.starttls_supported = True
        self.reply = (250, b'OK queued')
        self.fail = {}
        self.refuse = {}
        self.plain = []
        self.secure = []


class FakeServer:
    """记录调用的假 SMTP 连接。"""

    lib = None

    def __init__(self, host, port, **kwargs):
        self.host = host
        self.port = port
        self.kwargs = kwargs
        self.calls = []

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.calls.append('quit')
        return False

    def _step(self, call, name):
        self.calls.append(call)
        if name in self.lib.fail:
            raise self.lib.fail[name]

    def ehlo(self):
        self._step('ehlo', 'ehlo')

    def has_extn(self, name):
        return name == 'starttls' and self.lib.starttls_supported

    def starttls(self, *, context=None):
        self.context = context
        self._step(('starttls', context), 'starttls')

    def login(self, username, password):
        self._step(('login', username, password), 'login')

    def mail(self, from_addr):
        self._step(('mail', from_addr), 'mail')
        return self.lib.refuse.get('mail', (250, b'OK'))

    def rcpt(self, recipient):
        self._step(('rcpt', recipient), 'rcpt')
        return self.lib.refuse.get('rcpt', {}).get(recipient, (250, b'OK'))

    def rset(self):
        self._step('rset', 'rset')
        return (250, b'OK')

    def data(self, content):
        self._step(('data', content), 'data')
        return self.lib.reply


class FakePlainServer(FakeServer):
    def __init__(self, host, port, **kwargs):
        super().__init__(host, port, **kwargs)
        self.lib.plain.append(self)


class FakeSslServer(FakeServer):
    def __init__(self, host, port, **kwargs):
        super().__init__(host, port, **kwargs)
        self.lib.secure.append(self)


@pytest.fixture
def mail():
    message = email.message.EmailMessage()
    message['Subject'] = '服务告警'
    message.set_content('磁盘使用率超过 90%', cte='base64')
    return message


@pytest.fixture
def fake_smtp_lib(monkeypatch):
    """替换 smtplib 的两个客户端类，返回控制假服务器行为的对象。"""
    lib = FakeSmtpLib()
    monkeypatch.setattr(FakeServer, 'lib', lib)
    monkeypatch.setattr(smtplib, 'SMTP', FakePlainServer)
    monkeypatch.setattr(smtplib, 'SMTP_SSL', FakeSslServer)
    return lib


def send(mail, **overrides):
    params = {
        'host': 'smtp.example.com',
        'port': 25,
        'security': 'opportunistic',
        'from_addr': 'alert@example.com',
        'to': ['a@example.com', 'b@example.org'],
        'username': None,
        'password': None,
    }
    params.update(overrides)
    return SmtpTransport().send(mail, **params)


def steps(server):
    """把调用记录简化为步骤名序列。"""
    return [call if isinstance(call, str) else call[0] for call in server.calls]


class TestConnection:
    def test_implicit_tls(self, fake_smtp_lib, mail):
        send(mail, port=465, security='ssl')

        assert fake_smtp_lib.plain == []
        server = fake_smtp_lib.secure[0]
        assert (server.host, server.port) == ('smtp.example.com', 465)
        assert 'starttls' not in steps(server)

    def test_opportunistic_upgrades_when_supported(self, fake_smtp_lib, mail):
        send(mail)

        assert fake_smtp_lib.secure == []
        assert steps(fake_smtp_lib.plain[0])[:3] == ['ehlo', 'starttls', 'ehlo']

    def test_required_starttls_upgrades(self, fake_smtp_lib, mail):
        send(mail, port=587, security='starttls')

        assert 'starttls' in steps(fake_smtp_lib.plain[0])

    def test_required_starttls_unsupported(self, fake_smtp_lib, mail):
        fake_smtp_lib.starttls_supported = False

        with pytest.raises(smtplib.SMTPNotSupportedError):
            send(mail, security='starttls', username='u', password='p')

        assert steps(fake_smtp_lib.plain[0]) == ['ehlo', 'quit']

    def test_opportunistic_sends_in_clear_without_credentials(
        self, fake_smtp_lib, mail
    ):
        fake_smtp_lib.starttls_supported = False

        code, response = send(mail)

        assert (code, response) == (250, b'OK queued')
        assert steps(fake_smtp_lib.plain[0]) == [
            'ehlo',
            'mail',
            'rcpt',
            'rcpt',
            'data',
            'quit',
        ]

    def test_opportunistic_refuses_credentials_on_plain_connection(
        self, fake_smtp_lib, mail
    ):
        fake_smtp_lib.starttls_supported = False

        with pytest.raises(UnencryptedConnectionError):
            send(mail, username='u', password='p')

        assert steps(fake_smtp_lib.plain[0]) == ['ehlo', 'quit']


class TestSession:
    def test_login_only_with_credentials(self, fake_smtp_lib, mail):
        send(mail, username='u', password='p')
        send(mail)

        with_login, without_login = fake_smtp_lib.plain
        assert ('login', 'u', 'p') in with_login.calls
        assert 'login' not in steps(without_login)

    def test_envelope_order_and_arguments(self, fake_smtp_lib, mail):
        send(mail, username='u', password='p')

        server = fake_smtp_lib.plain[0]
        assert server.calls == [
            'ehlo',
            ('starttls', server.context),
            'ehlo',
            ('login', 'u', 'p'),
            ('mail', 'alert@example.com'),
            ('rcpt', 'a@example.com'),
            ('rcpt', 'b@example.org'),
            ('data', server.calls[7][1]),
            'quit',
        ]

    def test_data_payload_is_bytes_with_crlf(self, fake_smtp_lib, mail):
        send(mail)

        payload = fake_smtp_lib.plain[0].calls[-2][1]
        assert isinstance(payload, bytes)
        assert b'\r\n' in payload
        assert b'\n' not in payload.replace(b'\r\n', b'')

    def test_connection_closed_after_failure(self, fake_smtp_lib, mail):
        fake_smtp_lib.fail['login'] = smtplib.SMTPAuthenticationError(
            535, b'auth failed'
        )

        with pytest.raises(smtplib.SMTPAuthenticationError):
            send(mail, username='u', password='p')

        assert steps(fake_smtp_lib.plain[0])[-1] == 'quit'
        assert 'mail' not in steps(fake_smtp_lib.plain[0])

    def test_sender_refused(self, fake_smtp_lib, mail):
        fake_smtp_lib.refuse['mail'] = (550, b'mail from must equal authorized user')

        with pytest.raises(smtplib.SMTPSenderRefused) as excinfo:
            send(mail)

        assert excinfo.value.smtp_code == 550
        assert excinfo.value.sender == 'alert@example.com'
        assert steps(fake_smtp_lib.plain[0]) == [
            'ehlo',
            'starttls',
            'ehlo',
            'mail',
            'quit',
        ]

    def test_recipient_refused(self, fake_smtp_lib, mail):
        fake_smtp_lib.refuse['rcpt'] = {'b@example.org': (550, b'no such user')}

        with pytest.raises(smtplib.SMTPRecipientsRefused) as excinfo:
            send(mail)

        assert excinfo.value.recipients == {'b@example.org': (550, b'no such user')}
        assert steps(fake_smtp_lib.plain[0]) == [
            'ehlo',
            'starttls',
            'ehlo',
            'mail',
            'rcpt',
            'rcpt',
            'rset',
            'quit',
        ]

    def test_forwarded_recipient_accepted(self, fake_smtp_lib, mail):
        # 251: 用户非本地, 服务器将转发, 视为成功
        fake_smtp_lib.refuse['rcpt'] = {'b@example.org': (251, b'forwarding')}

        assert send(mail) == (250, b'OK queued')
        assert steps(fake_smtp_lib.plain[0])[-2:] == ['data', 'quit']

    def test_returns_data_reply(self, fake_smtp_lib, mail):
        fake_smtp_lib.reply = (250, b'queued as 123')

        assert send(mail) == (250, b'queued as 123')


class TestOptions:
    def test_timeout_is_passed(self, fake_smtp_lib, mail):
        send(mail, timeout=7)

        assert fake_smtp_lib.plain[0].kwargs['timeout'] == 7

    def test_verify_default_checks_certificate(self, fake_smtp_lib, mail):
        send(mail, security='ssl')

        context = fake_smtp_lib.secure[0].kwargs['context']
        assert context.check_hostname is True
        assert context.verify_mode == ssl.CERT_REQUIRED

    def test_verify_false_disables_certificate_check(self, fake_smtp_lib, mail):
        send(mail, security='ssl', verify=False)

        context = fake_smtp_lib.secure[0].kwargs['context']
        assert context.check_hostname is False
        assert context.verify_mode == ssl.CERT_NONE
