import json

import pytest
import requests

from ipush._provider import Credential
from ipush._provider import Option
from ipush._provider import Provider
from ipush.errors import PushError
from ipush.errors import UnsupportedFormatError


class TitleProvider(Provider):
    name = 'titleprov'
    base_url = 'https://api.example.com'
    path = '/send'
    credentials = (Credential('token'),)
    formats = ('text', 'markdown')
    supports_title = True
    default_title = '新消息'

    def build_body(self, message, title, format, options):
        return {'title': title, 'text': message}


class TextOnlyProvider(Provider):
    name = 'textonly'
    base_url = 'https://api.example.com'
    path = '/send'

    def build_body(self, message, title, format, options):
        return {'text': message}


class OptionedProvider(Provider):
    name = 'optioned'
    base_url = 'https://api.example.com'
    path = '/send'
    options = (Option('level', default='low', choices=('low', 'high')),)

    def build_body(self, message, title, format, options):
        return {'text': message, 'level': options['level']}


class StrictProvider(Provider):
    name = 'strict'
    base_url = 'https://api.example.com'
    path = '/send'
    success = ('errcode', 0)

    def build_body(self, message, title, format, options):
        return {'text': message}


class TestSendSignature:
    def test_title_accepted_by_platform_without_title_support(self, patched_transport):
        result = TextOnlyProvider().send('你好', title='提醒')

        assert result.ok
        assert json.loads(patched_transport.requests[0]['data']) == {'text': '你好'}

    def test_message_only_uses_defaults(self, patched_transport):
        result = TitleProvider(token='k').send('你好')

        assert result.ok
        body = json.loads(patched_transport.requests[0]['data'])
        assert body['title'] == '新消息'
        assert body['text'] == '你好'


class TestInvalidMessage:
    def test_empty_message_rejected(self, patched_transport):
        with pytest.raises(ValueError):
            TitleProvider(token='k').send('')
        assert patched_transport.requests == []

    def test_blank_message_rejected(self, patched_transport):
        with pytest.raises(ValueError):
            TitleProvider(token='k').send('   ')
        assert patched_transport.requests == []

    def test_non_string_message_rejected(self, patched_transport):
        with pytest.raises(TypeError):
            TitleProvider(token='k').send(123)
        assert patched_transport.requests == []


class TestUnsupportedFormat:
    def test_unsupported_format_rejected(self, patched_transport):
        with pytest.raises(UnsupportedFormatError) as excinfo:
            TextOnlyProvider().send('你好', format='markdown')
        assert 'text' in str(excinfo.value)
        assert patched_transport.requests == []

    def test_omitted_format_uses_default(self, patched_transport):
        assert TitleProvider(token='k').send('你好').ok


class TestUndeclaredOption:
    def test_undeclared_option_rejected(self, patched_transport):
        with pytest.raises(TypeError) as excinfo:
            TextOnlyProvider().send('你好', sound='bell')
        assert 'sound' in str(excinfo.value)
        assert patched_transport.requests == []

    def test_option_value_out_of_choices_rejected(self, patched_transport):
        with pytest.raises(ValueError):
            OptionedProvider().send('你好', level='middle')
        assert patched_transport.requests == []

    def test_option_value_within_choices_accepted(self, patched_transport):
        result = OptionedProvider().send('你好', level='high')

        assert result.ok
        assert json.loads(patched_transport.requests[0]['data'])['level'] == 'high'


class TestTitleHandling:
    def test_title_ignored_when_unsupported(self, patched_transport):
        result = TextOnlyProvider().send('你好', title='提醒')

        assert result.ok
        assert json.loads(patched_transport.requests[0]['data']) == {'text': '你好'}

    def test_title_passed_when_supported(self, patched_transport):
        result = TitleProvider(token='k').send('你好', title='提醒')

        assert result.ok
        assert json.loads(patched_transport.requests[0]['data'])['title'] == '提醒'


class TestPushResult:
    def test_json_response_fields(self, patched_transport):
        patched_transport.content = b'{"code": 200}'
        result = TextOnlyProvider().send('你好')

        assert result.status_code == 200
        assert result.data == {'code': 200}
        assert result.exception is None
        assert result.response is not None

    def test_non_json_response_data_is_none(self, patched_transport):
        patched_transport.content = b'<html>ok</html>'
        result = TextOnlyProvider().send('你好')

        assert result.ok
        assert result.data is None
        assert result.status_code == 200

    def test_truthiness_matches_ok(self, patched_transport):
        assert TextOnlyProvider().send('你好')
        patched_transport.status_code = 500
        assert not TextOnlyProvider().send('你好')


class TestSuccessCriteria:
    def test_http_ok_and_business_ok(self, patched_transport):
        patched_transport.content = b'{"errcode": 0}'
        result = StrictProvider().send('你好')

        assert result.ok
        assert result.error is None

    def test_http_error(self, patched_transport):
        patched_transport.status_code = 404
        result = TextOnlyProvider().send('你好')

        assert not result
        assert '404' in result.error

    def test_http_ok_but_business_failed(self, patched_transport):
        patched_transport.content = b'{"errcode": 300001}'
        result = StrictProvider().send('你好')

        assert not result
        assert 'errcode' in result.error


class TestFailureModes:
    def test_timeout_returns_failure_result(self, patched_transport):
        patched_transport.exception = requests.exceptions.ConnectTimeout('超时')
        result = TextOnlyProvider().send('你好')

        assert not result
        assert result.status_code is None
        assert isinstance(result.exception, requests.exceptions.ConnectTimeout)
        assert 'ConnectTimeout' in result.error

    def test_connection_error_returns_failure_result(self, patched_transport):
        patched_transport.exception = requests.exceptions.ConnectionError('无法连接')
        result = TextOnlyProvider().send('你好')

        assert not result
        assert isinstance(result.exception, requests.exceptions.ConnectionError)

    def test_caller_error_raises_instead_of_result(self, patched_transport):
        with pytest.raises(UnsupportedFormatError):
            TextOnlyProvider().send('你好', format='markdown')


class TestRaiseForError:
    def test_failed_result_raises_with_provider_and_reason(self, patched_transport):
        patched_transport.status_code = 401
        result = TextOnlyProvider().send('你好')

        with pytest.raises(PushError) as excinfo:
            result.raise_for_error()
        assert 'textonly' in str(excinfo.value)
        assert '401' in str(excinfo.value)

    def test_successful_result_returns_itself(self, patched_transport):
        result = TextOnlyProvider().send('你好')
        assert result.raise_for_error() is result


class TestReusableInstance:
    def test_consecutive_sends_with_different_formats(self, patched_transport):
        notify = TitleProvider(token='k')
        notify.send('一', format='markdown')
        notify.send('二', format='text')

        bodies = [json.loads(r['data']) for r in patched_transport.requests]
        assert bodies[0]['text'] == '一'
        assert bodies[1]['text'] == '二'

    def test_omitted_title_falls_back_to_default(self, patched_transport):
        notify = TitleProvider(token='k')
        notify.send('一', title='提醒')
        notify.send('二')

        bodies = [json.loads(r['data']) for r in patched_transport.requests]
        assert bodies[0]['title'] == '提醒'
        assert bodies[1]['title'] == '新消息'


class TestRequestOptions:
    def test_default_timeout_applied(self, patched_transport):
        TextOnlyProvider().send('你好')

        assert patched_transport.requests[0]['timeout'] == 10

    def test_custom_timeout_applied(self, patched_transport):
        TextOnlyProvider(timeout=5).send('你好')

        assert patched_transport.requests[0]['timeout'] == 5

    def test_proxies_and_verify_applied(self, patched_transport):
        proxies = {'http': 'http://127.0.0.1:7890', 'https': 'http://127.0.0.1:7890'}
        notify = TextOnlyProvider(proxies=proxies, verify=False)
        notify.send('first')
        notify.send('second')

        for request in patched_transport.requests:
            assert request['proxies'] == proxies
            assert request['verify'] is False
