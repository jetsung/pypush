"""Email 平台：离线行为测试，以及需要真实 SMTP 服务器的集成测试。"""

import os
import smtplib
import socket

import pytest

from ipush import Email
from ipush import Pusher
from ipush.errors import ProviderConfigError
from ipush.errors import UnsupportedFormatError

CONFIG = {
    'base_url': 'smtp://smtp.example.com',
    'from_addr': 'alert@example.com',
    'to': 'a@example.com',
}


def delivered(patched_transport, index=0):
    """第 index 次 SMTP 投递的记录。"""
    return patched_transport.smtp.deliveries[index]


def mail_of(patched_transport, index=0):
    return delivered(patched_transport, index)['message']


class TestRegistrationAndFormat:
    def test_registered_and_importable(self, patched_transport):
        assert Email.name == 'email'
        assert Pusher('email', **CONFIG).send('hello').ok

    def test_default_format_and_subject(self, patched_transport):
        Email(**CONFIG).send('hello')

        mail = mail_of(patched_transport)
        assert mail.get_content_type() == 'text/plain'
        # email 标准库保证正文以换行结尾
        assert mail.get_content() == 'hello\n'
        assert mail['Subject'] == '新消息'

    def test_html_format(self, patched_transport):
        Email(**CONFIG).send('<b>hello</b>', format='html')

        mail = mail_of(patched_transport)
        assert mail.get_content_type() == 'text/html'
        assert mail.get_content() == '<b>hello</b>\n'

    def test_unsupported_format_opens_no_connection(self, patched_transport):
        with pytest.raises(UnsupportedFormatError):
            Email(**CONFIG).send('hello', format='markdown')
        assert patched_transport.smtp.deliveries == []


class TestRequiredConfig:
    def test_missing_server_address(self, patched_transport):
        config = {k: v for k, v in CONFIG.items() if k != 'base_url'}

        with pytest.raises(ProviderConfigError) as excinfo:
            Email(**config)

        assert '服务器地址' in str(excinfo.value)
        assert patched_transport.smtp.deliveries == []

    def test_missing_from_addr(self):
        config = {k: v for k, v in CONFIG.items() if k != 'from_addr'}

        with pytest.raises(ProviderConfigError) as excinfo:
            Email(**config)

        assert 'from_addr' in str(excinfo.value)

    def test_missing_to(self):
        config = {k: v for k, v in CONFIG.items() if k != 'to'}

        with pytest.raises(ProviderConfigError) as excinfo:
            Email(**config)

        assert 'to' in str(excinfo.value)


class TestServerAddress:
    @pytest.mark.parametrize(
        'base_url, host, port',
        [
            ('smtp.example.com:2525', 'smtp.example.com', 2525),
            ('smtp.example.com', 'smtp.example.com', 25),
            ('SMTPS://smtp.example.com', 'smtp.example.com', 465),
        ],
    )
    def test_address_forms(self, patched_transport, base_url, host, port):
        Email(**{**CONFIG, 'base_url': base_url}).send('hello')

        record = delivered(patched_transport)
        assert (record['host'], record['port']) == (host, port)
        assert record['security'] == (
            'ssl' if base_url.lower().startswith('smtps:') else 'opportunistic'
        )


class TestSchemeSecurity:
    def test_implicit_tls(self, patched_transport):
        Email(**{**CONFIG, 'base_url': 'smtps://smtp.example.com'}).send('hello')

        assert delivered(patched_transport)['security'] == 'ssl'

    def test_required_starttls_unsupported(self, patched_transport):
        patched_transport.smtp.starttls = False
        notify = Email(**{**CONFIG, 'base_url': 'smtp+starttls://smtp.example.com'})

        result = notify.send('hello')

        assert not result
        assert '不支持 STARTTLS' in result.error

    def test_opportunistic_with_starttls_supported(self, patched_transport):
        Email(**CONFIG).send('hello')

        assert delivered(patched_transport)['security'] == 'opportunistic'
        assert patched_transport.smtp.starttls is True

    def test_opportunistic_without_starttls_and_without_credentials(
        self, patched_transport
    ):
        patched_transport.smtp.starttls = False

        assert Email(**CONFIG).send('hello')


class TestPortInference:
    @pytest.mark.parametrize(
        'port, security', [(465, 'ssl'), (587, 'starttls'), (2525, 'opportunistic')]
    )
    def test_port_implies_security(self, patched_transport, port, security):
        patched_transport.smtp.starttls = False
        Email(**{**CONFIG, 'base_url': f'smtp.example.com:{port}'}).send('hello')

        record = delivered(patched_transport)
        assert record['security'] == security
        assert record['port'] == port

    def test_explicit_scheme_wins_over_port(self, patched_transport):
        Email(**{**CONFIG, 'base_url': 'smtp://smtp.example.com:465'}).send('hello')

        assert delivered(patched_transport)['security'] == 'opportunistic'


class TestDefaultPorts:
    @pytest.mark.parametrize(
        'base_url, port',
        [
            ('smtps://smtp.example.com', 465),
            ('smtp+starttls://smtp.example.com', 587),
            ('smtp://smtp.example.com', 25),
        ],
    )
    def test_default_port_per_scheme(self, patched_transport, base_url, port):
        Email(**{**CONFIG, 'base_url': base_url}).send('hello')

        assert delivered(patched_transport)['port'] == port


class TestInvalidServerAddress:
    @pytest.mark.parametrize(
        'base_url, fragment',
        [
            ('https://smtp.example.com', 'https'),
            ('smtp.example.com:70000', '端口'),
            ('smtp.example.com:abc', '端口'),
            ('smtp.example.com:0', '端口'),
            ('smtp://:465', '主机名'),
            ('smtp.example.com;backup.example.com', '主机名'),
            ('smtp.example.com backup.example.com', '主机名'),
        ],
    )
    def test_rejected(self, base_url, fragment):
        with pytest.raises(ProviderConfigError) as excinfo:
            Email(**{**CONFIG, 'base_url': base_url})

        assert fragment in str(excinfo.value)

    @pytest.mark.parametrize('secret', ['pass', 'S3cret-Token-9f2e'])
    def test_embedded_credentials_are_rejected_without_leaking(self, secret):
        with pytest.raises(ProviderConfigError) as excinfo:
            Email(**{**CONFIG, 'base_url': f'smtp://user:{secret}@smtp.example.com'})

        assert secret not in str(excinfo.value)

    def test_blank_address_rejected(self):
        with pytest.raises(ProviderConfigError):
            Email(**{**CONFIG, 'base_url': '   '})


class TestFromAddress:
    def test_plain_address(self, patched_transport):
        Email(**CONFIG).send('hello')

        assert delivered(patched_transport)['from_addr'] == 'alert@example.com'
        assert mail_of(patched_transport)['From'] == 'alert@example.com'

    def test_non_ascii_display_name(self, patched_transport):
        Email(**{**CONFIG, 'from_addr': '监控中心 <alert@example.com>'}).send('你好')

        assert delivered(patched_transport)['from_addr'] == 'alert@example.com'
        from_header = str(mail_of(patched_transport)['From'])
        assert '监控中心' in from_header and 'alert@example.com' in from_header

    def test_unparseable_from_addr(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            Email(**{**CONFIG, 'from_addr': '监控中心'})

        assert 'from_addr' in str(excinfo.value)

    def test_label_attached_to_address_rejected(self):
        # ":标签" 不是地址的一部分, 不能等到服务器以 501 拒收才发现
        with pytest.raises(ProviderConfigError) as excinfo:
            Email(**{**CONFIG, 'from_addr': 'alert@example.com:Jetsung'})

        assert 'from_addr' in str(excinfo.value)


class TestRecipients:
    def test_mixed_separators(self, patched_transport):
        Email(**{**CONFIG, 'to': 'a@example.com, b@example.org;c@example.net'}).send(
            'hello'
        )

        record = delivered(patched_transport)
        assert record['to'] == ['a@example.com', 'b@example.org', 'c@example.net']
        to_header = str(mail_of(patched_transport)['To'])
        assert all(address in to_header for address in record['to'])

    def test_list_form(self, patched_transport):
        Email(**{**CONFIG, 'to': ['a@example.com', 'b@example.org']}).send('hello')

        assert delivered(patched_transport)['to'] == ['a@example.com', 'b@example.org']

    def test_non_address_fragment_rejected(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            Email(**{**CONFIG, 'to': 'a@example.com note;b@example.org'})

        assert 'note' in str(excinfo.value)

    @pytest.mark.parametrize(
        'to', ['a@example.com:Jetsung;b@example.org:Chan', 'a@example.com: Jetsung']
    )
    def test_label_attached_to_address_rejected(self, to):
        with pytest.raises(ProviderConfigError) as excinfo:
            Email(**{**CONFIG, 'to': to})

        assert 'a@example.com:' in str(excinfo.value)

    def test_common_local_parts_accepted(self, patched_transport):
        to = ['first.last+tag_1@example.com', "o'brien@sub.example-server.com"]

        Email(**{**CONFIG, 'to': to}).send('hello')

        assert delivered(patched_transport)['to'] == to

    @pytest.mark.parametrize('to', ['', '  ', ', ;', []])
    def test_no_usable_recipient_rejected(self, to):
        with pytest.raises(ProviderConfigError):
            Email(**{**CONFIG, 'to': to})

    def test_unsupported_type_rejected(self):
        with pytest.raises(ProviderConfigError):
            Email(**{**CONFIG, 'to': 42})


class TestAuthentication:
    def test_credentials_passed_for_login(self, patched_transport):
        Email(**{**CONFIG, 'username': 'u', 'password': 'p'}).send('hello')

        record = delivered(patched_transport)
        assert (record['username'], record['password']) == ('u', 'p')

    def test_username_without_password_rejected(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            Email(**{**CONFIG, 'username': 'u'})

        assert 'password' in str(excinfo.value)

    def test_password_without_username_rejected(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            Email(**{**CONFIG, 'password': 'p'})

        assert 'username' in str(excinfo.value)

    def test_no_credentials_means_no_login(self, patched_transport):
        Email(**CONFIG).send('hello')

        record = delivered(patched_transport)
        assert record['username'] is None and record['password'] is None


class TestRefusePlaintextCredentials:
    def test_unsupported_starttls_with_credentials(self, patched_transport):
        patched_transport.smtp.starttls = False
        notify = Email(**CONFIG, username='u', password='p')

        result = notify.send('hello')

        assert not result
        assert '未加密' in result.error

    def test_implicit_tls_unaffected(self, patched_transport):
        patched_transport.smtp.starttls = False
        notify = Email(
            **{**CONFIG, 'base_url': 'smtps://smtp.example.com'},
            username='u',
            password='p',
        )

        assert notify.send('hello')

    @pytest.mark.parametrize('starttls', [True, False])
    def test_no_real_socket_connection(self, patched_transport, monkeypatch, starttls):
        def forbidden(*args, **kwargs):
            raise AssertionError('夹具下不应产生真实的套接字连接')

        monkeypatch.setattr(socket, 'create_connection', forbidden)
        monkeypatch.setattr(socket, 'getaddrinfo', forbidden)
        patched_transport.smtp.starttls = starttls

        assert Email(**CONFIG).send('hello')


class TestMessageContent:
    def test_non_ascii_subject_and_body(self, patched_transport):
        Email(**CONFIG).send('磁盘使用率超过 90%', title='服务告警')

        mail = mail_of(patched_transport)
        assert mail['Subject'] == '服务告警'
        assert mail.get_content() == '磁盘使用率超过 90%\n'

    def test_custom_title(self, patched_transport):
        Email(**CONFIG).send('hello', title='每日报告')

        assert mail_of(patched_transport)['Subject'] == '每日报告'

    def test_body_is_7bit_safe(self, patched_transport):
        Email(**CONFIG).send('磁盘使用率超过 90%')

        mail = mail_of(patched_transport)
        assert mail['Content-Transfer-Encoding'] == 'base64'
        assert mail.as_bytes().isascii()


class TestCustomHeaders:
    def test_headers_added_to_mail(self, patched_transport):
        Email(**CONFIG, headers={'X-Priority': '1'}).send('hello')

        assert mail_of(patched_transport)['X-Priority'] == '1'


class TestDelivery:
    def test_consecutive_sends_are_independent(self, patched_transport):
        notify = Email(**CONFIG)
        notify.send('first')
        notify.send('second')

        first, second = delivered(patched_transport, 0), delivered(patched_transport, 1)
        assert first['message'] is not second['message']
        assert [r['message'].get_content() for r in (first, second)] == [
            'first\n',
            'second\n',
        ]
        assert patched_transport.requests == []

    def test_default_timeout(self, patched_transport):
        Email(**CONFIG).send('hello')

        assert delivered(patched_transport)['timeout'] == 10


class TestSuccess:
    def test_accepted_by_server(self, patched_transport):
        result = Email(**CONFIG).send('hello')

        assert result.ok
        assert result.provider == 'email'
        assert result.status_code == 250
        assert result.data is None


class TestFailure:
    def test_connection_refused(self, patched_transport):
        patched_transport.smtp.exception = ConnectionRefusedError('连接被拒绝')

        result = Email(**CONFIG).send('hello')

        assert not result
        assert result.status_code is None
        assert isinstance(result.exception, ConnectionRefusedError)

    def test_authentication_failed(self, patched_transport):
        patched_transport.smtp.exception = smtplib.SMTPAuthenticationError(
            535, b'auth failed'
        )

        result = Email(**CONFIG, username='u', password='p').send('hello')

        assert not result
        assert isinstance(result.exception, smtplib.SMTPAuthenticationError)

    def test_recipient_refused(self, patched_transport):
        patched_transport.smtp.exception = smtplib.SMTPRecipientsRefused(
            {'a@example.com': (550, b'user unknown')}
        )

        result = Email(**CONFIG).send('hello')

        assert not result
        assert 'a@example.com' in str(result.exception)

    def test_sender_refused(self, patched_transport):
        patched_transport.smtp.exception = smtplib.SMTPSenderRefused(
            550, b'mail from must equal authorized user', 'alert@example.com'
        )

        result = Email(**CONFIG).send('hello')

        assert not result
        assert result.status_code is None
        assert isinstance(result.exception, smtplib.SMTPSenderRefused)

    def test_data_rejected(self, patched_transport):
        patched_transport.smtp.exception = smtplib.SMTPDataError(554, b'spam')

        result = Email(**CONFIG).send('hello')

        assert not result
        assert isinstance(result.exception, smtplib.SMTPDataError)

    def test_empty_message_raises_without_connection(self, patched_transport):
        with pytest.raises(ValueError):
            Email(**CONFIG).send('')

        assert patched_transport.smtp.deliveries == []


class TestTlsVerification:
    def test_verify_by_default(self, patched_transport):
        Email(**CONFIG).send('hello')

        assert delivered(patched_transport)['verify'] is True

    def test_verify_disabled(self, patched_transport):
        Email(**CONFIG, verify=False).send('hello')

        assert delivered(patched_transport)['verify'] is False


class TestProxies:
    def test_proxies_accepted_but_not_applied(self, patched_transport):
        proxies = {'https': 'http://127.0.0.1:7890'}
        notify = Email(**CONFIG, proxies=proxies)

        assert notify.send('hello')
        assert delivered(patched_transport)['host'] == 'smtp.example.com'


# ---- 集成测试: 需要真实的 SMTP 服务器与收件人 ----


def _smtp_config():
    return (
        os.environ.get('SMTP_HOST_PORT'),
        os.environ.get('SMTP_FROM'),
        os.environ.get('SMTP_TO'),
        os.environ.get('SMTP_USER'),
        os.environ.get('SMTP_PASSWORD'),
    )


def _skip_reason():
    host_port, from_addr, to, username, password = _smtp_config()
    if not (host_port and from_addr and to):
        return 'SMTP_HOST_PORT / SMTP_FROM / SMTP_TO not provided'
    if bool(username) != bool(password):
        return 'SMTP_USER 与 SMTP_PASSWORD 须同时提供'
    return None


requires_smtp = pytest.mark.skipif(
    _skip_reason() is not None, reason=_skip_reason() or ''
)


def _real_email():
    host_port, from_addr, to, username, password = _smtp_config()
    config = {'base_url': host_port, 'from_addr': from_addr, 'to': to}
    if username:
        config.update(username=username, password=password)
    return Email(**config)


@pytest.mark.integration
@requires_smtp
def test_email(unique_message, title):
    res = _real_email().send(unique_message, title=title)

    assert res.ok, res.error


@pytest.mark.integration
@requires_smtp
def test_email_html(unique_message, title):
    res = _real_email().send(f'<p>{unique_message}</p>', title=title, format='html')

    assert res.ok, res.error
