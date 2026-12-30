import smtplib

import requests
from tests.conftest import FakeSmtpTransport
from tests.conftest import FakeTransport

from ipush._transport import UnencryptedConnectionError


class TestFakeTransport:
    def test_records_every_request(self):
        transport = FakeTransport()
        transport.request(
            'POST', 'https://api.day.app/push', headers={'a': 'b'}, data=b'x'
        )
        transport.request('GET', 'https://api.day.app/other')

        assert len(transport.requests) == 2
        assert transport.requests[0]['method'] == 'POST'
        assert transport.requests[0]['url'] == 'https://api.day.app/push'
        assert transport.requests[0]['headers'] == {'a': 'b'}
        assert transport.requests[0]['data'] == b'x'
        assert transport.requests[1]['method'] == 'GET'

    def test_default_response(self):
        transport = FakeTransport()
        response = transport.request('POST', 'https://api.day.app/push')
        assert response.status_code == 200
        assert response.content == b'{}'

    def test_custom_response(self):
        transport = FakeTransport(status_code=500, content=b'{"code": 500}')
        response = transport.request('POST', 'https://api.day.app/push')
        assert response.status_code == 500
        assert response.content == b'{"code": 500}'

    def test_raises_preset_exception(self):
        transport = FakeTransport(exception=requests.exceptions.ConnectTimeout('超时'))
        try:
            transport.request('POST', 'https://api.day.app/push')
        except requests.exceptions.ConnectTimeout:
            pass
        else:
            raise AssertionError('应抛出预设异常')
        assert len(transport.requests) == 1


def deliver(transport, **overrides):
    params = {
        'host': 'smtp.example.com',
        'port': 25,
        'security': 'opportunistic',
        'from_addr': 'alert@example.com',
        'to': ['a@example.com'],
    }
    params.update(overrides)
    return transport.send(object(), **params)


class TestFakeSmtpTransport:
    def test_records_every_delivery(self):
        transport = FakeSmtpTransport()

        deliver(transport, port=465, security='ssl', timeout=3, verify=False)

        record = transport.deliveries[0]
        assert record['host'] == 'smtp.example.com'
        assert record['port'] == 465
        assert record['security'] == 'ssl'
        assert record['from_addr'] == 'alert@example.com'
        assert record['to'] == ['a@example.com']
        assert record['timeout'] == 3
        assert record['verify'] is False

    def test_default_reply(self):
        assert deliver(FakeSmtpTransport()) == (250, b'OK')

    def test_custom_reply(self):
        transport = FakeSmtpTransport(code=252, response=b'queued')
        assert deliver(transport) == (252, b'queued')

    def test_raises_preset_exception(self):
        failure = smtplib.SMTPAuthenticationError(535, b'auth failed')
        transport = FakeSmtpTransport(exception=failure)

        try:
            deliver(transport)
        except smtplib.SMTPAuthenticationError:
            pass
        else:
            raise AssertionError('应抛出预设异常')
        assert len(transport.deliveries) == 1

    def test_refuses_required_starttls_when_unsupported(self):
        transport = FakeSmtpTransport(starttls=False)

        try:
            deliver(transport, security='starttls')
        except smtplib.SMTPNotSupportedError:
            pass
        else:
            raise AssertionError('应抛出 SMTPNotSupportedError')

    def test_refuses_credentials_on_plain_connection(self):
        transport = FakeSmtpTransport(starttls=False)

        try:
            deliver(transport, username='u', password='p')
        except UnencryptedConnectionError:
            pass
        else:
            raise AssertionError('应抛出 UnencryptedConnectionError')

    def test_sends_in_clear_without_credentials_when_unsupported(self):
        transport = FakeSmtpTransport(starttls=False)

        assert deliver(transport) == (250, b'OK')


class TestDeliveries:
    def test_merges_http_and_smtp_in_order(self):
        transport = FakeTransport()
        transport.request('POST', 'https://api.example.com/send')
        deliver(transport.smtp)
        transport.request('GET', 'https://api.example.com/other')

        kinds = [
            'http' if 'method' in item else 'smtp' for item in transport.deliveries
        ]
        assert kinds == ['http', 'smtp', 'http']
        assert len(transport.requests) == 2
        assert len(transport.smtp.deliveries) == 1

    def test_patched_fixture_intercepts_both_transports(self, patched_transport):
        from ipush._provider import Provider

        assert Provider.http is patched_transport
        assert Provider.smtp is patched_transport.smtp
