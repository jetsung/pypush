import json
from urllib.parse import parse_qs
from urllib.parse import urlsplit

import pytest

from ipush._provider import Credential
from ipush._provider import Option
from ipush._provider import Provider
from ipush.errors import ProviderConfigError
from ipush.errors import UnsupportedFormatError
from ipush.result import PushResult


class Minimal(Provider):
    """最小接入平台：仅声明必要项并实现 build_body。"""

    name = 'minimal'
    base_url = 'https://api.example.com'
    path = '/send'

    def build_body(self, message, title, format, options):
        return {'text': message}


class CredentialProvider(Provider):
    name = 'credprov'
    base_url = 'https://api.example.com'
    path = '/send'
    credentials = (
        Credential('token'),
        Credential('chat_id'),
        Credential('secret', required=False),
    )

    def build_body(self, message, title, format, options):
        return {'text': message}


class HeaderProvider(Provider):
    name = 'headerprov'
    base_url = 'https://api.example.com'
    path = '/send'
    credentials = (Credential('token'),)

    def build_headers(self):
        return {'Authorization': self.token}

    def build_body(self, message, title, format, options):
        return {'text': message}


class QueryProvider(Provider):
    name = 'queryprov'
    base_url = 'https://api.example.com'
    path = '/send'

    def build_query(self, options):
        return {'source': 'ipush'}

    def build_body(self, message, title, format, options):
        return {'text': message}


class PathTokenProvider(Provider):
    name = 'pathtoken'
    base_url = 'https://api.example.com'
    path = '/v1/sender/{token}'
    credentials = (Credential('token'),)

    def build_body(self, message, title, format, options):
        return {'text': message}


class FormProvider(Provider):
    name = 'formprov'
    base_url = 'https://api.example.com'
    path = '/send'
    encoding = 'form'
    supports_title = True
    default_title = '新消息'

    def build_body(self, message, title, format, options):
        return {'title': title, 'text': message}


class CriteriaProvider(Provider):
    name = 'criteriaprov'
    base_url = 'https://api.example.com'
    path = '/send'
    success = ('errcode', 0)

    def build_body(self, message, title, format, options):
        return {'text': message}


class CustomSuccessProvider(Provider):
    name = 'customsuccess'
    base_url = 'https://api.example.com'
    path = '/send'
    credentials = (Credential('token'),)

    def build_body(self, message, title, format, options):
        return {'text': message}

    def is_success(self, data):
        return bool(isinstance(data, dict) and data.get('notification_id'))


class MultiFormatProvider(Provider):
    name = 'multifmt'
    base_url = 'https://api.example.com'
    path = '/send'
    formats = ('text', 'markdown')

    def build_body(self, message, title, format, options):
        return {'text': message, 'format': format}


class OptionProvider(Provider):
    name = 'optionprov'
    base_url = 'https://api.example.com'
    path = '/send'
    options = (Option('bell', default='bell'),)

    def build_body(self, message, title, format, options):
        return {'text': message, 'bell': options['bell']}


class PutProvider(Provider):
    name = 'putprov'
    base_url = 'https://api.example.com/send'
    path = ''
    method = 'PUT'

    def build_body(self, message, title, format, options):
        return {'text': message}


class GetProvider(Provider):
    """GET 方法的测试平台：字段映射应进入查询参数，不发送请求体。"""

    name = 'getprov'
    base_url = 'https://api.example.com/send'
    path = ''
    method = 'GET'

    def build_body(self, message, title, format, options):
        return {'text': message}


class HeadProvider(GetProvider):
    name = 'headprov'
    method = 'HEAD'


class LowerGetProvider(GetProvider):
    name = 'lowerget'
    method = 'get'


class GetFormProvider(GetProvider):
    """声明了编码的 GET 平台：编码不适用，字段仍进入查询参数。"""

    name = 'getform'
    encoding = 'form'


class GetQueryProvider(GetProvider):
    name = 'getquery'
    credentials = (Credential('token'),)

    def build_query(self, options):
        return {'token': self.token, 'text': 'from-query'}


class TestDeclaration:
    def test_provider_cannot_be_instantiated(self):
        with pytest.raises(TypeError):
            Provider()

    def test_minimal_provider_sends(self, patched_transport, message):
        notify = Minimal()
        result = notify.send(message)

        assert result.ok
        assert patched_transport.requests[0]['url'] == 'https://api.example.com/send'
        assert json.loads(patched_transport.requests[0]['data']) == {'text': message}

    def test_missing_name_raises_type_error(self):
        with pytest.raises(TypeError):

            class NoName(Provider):
                def build_body(self, message, title, format, options):
                    return {}

    def test_invalid_name_raises_value_error(self):
        with pytest.raises(ValueError):

            class BadName(Provider):
                name = 'Bad Name'

                def build_body(self, message, title, format, options):
                    return {}

    def test_empty_formats_raises_value_error(self):
        with pytest.raises(ValueError):

            class NoFormats(Provider):
                name = 'noformats'
                formats = ()

                def build_body(self, message, title, format, options):
                    return {}

    def test_supports_title_without_default_title_raises_value_error(self):
        with pytest.raises(ValueError):

            class NoDefaultTitle(Provider):
                name = 'nodefaulttitle'
                supports_title = True

                def build_body(self, message, title, format, options):
                    return {}

    def test_option_name_clashing_with_fixed_param_raises_value_error(self):
        with pytest.raises(ValueError):

            class ClashingOption(Provider):
                name = 'clashingoption'
                options = (Option('title'),)

                def build_body(self, message, title, format, options):
                    return {}

    def test_default_format_is_first_format(self, patched_transport):
        assert MultiFormatProvider.default_format == 'text'
        assert MultiFormatProvider().send('x').ok


class TestCredentials:
    def test_credential_by_declared_keyword(self):
        notify = CredentialProvider(token='t', chat_id='c', secret='s')
        assert notify.token == 't'
        assert notify.chat_id == 'c'
        assert notify.secret == 's'

    def test_positional_credential_rejected(self):
        with pytest.raises(TypeError):
            CredentialProvider('t', 'c')

    def test_missing_required_credential(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            CredentialProvider(token='t')
        assert 'chat_id' in str(excinfo.value)

    def test_optional_credential_defaults_to_none(self):
        notify = CredentialProvider(token='t', chat_id='c')
        assert notify.secret is None

    def test_unknown_config_rejected(self):
        with pytest.raises(TypeError) as excinfo:
            CredentialProvider(token='t', chatid='c')
        assert 'chatid' in str(excinfo.value)

    def test_general_config_accepted(self):
        notify = CredentialProvider(
            token='t',
            chat_id='c',
            timeout=5,
            proxies={'http': 'http://127.0.0.1:7890'},
            verify=False,
            headers={'X-Tenant': 't1'},
        )
        assert notify.timeout == 5
        assert notify.verify is False

    def test_request_option_defaults(self):
        notify = CredentialProvider(token='t', chat_id='c')
        assert notify.timeout == 10
        assert notify.verify is True
        assert notify.proxies is None
        assert notify.extra_headers == {}


class TestHooks:
    def test_default_hooks_send_without_extra_headers(self, patched_transport):
        result = Minimal().send('hello')

        assert result.ok
        headers = patched_transport.requests[0]['headers']
        assert set(headers) == {'user-agent', 'content-type'}

    def test_build_headers_override(self, patched_transport):
        result = HeaderProvider(token='k').send('hello')

        assert result.ok
        assert patched_transport.requests[0]['headers']['Authorization'] == 'k'

    def test_build_query_appended_to_url(self, patched_transport):
        result = QueryProvider().send('hello')

        assert result.ok
        assert patched_transport.requests[0]['url'] == (
            'https://api.example.com/send?source=ipush'
        )

    def test_signature_computed_in_hooks(self, patched_transport):
        """需要签名的平台在查询参数或请求体钩子内自行计算签名。"""

        class Signed(Provider):
            name = 'signed'
            base_url = 'https://api.example.com'
            path = '/send'
            credentials = (Credential('token'),)

            def build_query(self, options):
                return {'token': self.token, 'sign': 'sig'}

            def build_body(self, message, title, format, options):
                return {'text': message}

        result = Signed(token='k').send('hello')

        assert result.ok
        assert patched_transport.requests[0]['url'].endswith('sign=sig')


class TestBaseUrl:
    def test_base_url_override(self, patched_transport):
        notify = Minimal(base_url='https://push.example.com')
        result = notify.send('hello')

        assert result.ok
        assert patched_transport.requests[0]['url'] == 'https://push.example.com/send'

    def test_base_url_trailing_slash(self, patched_transport):
        notify = Minimal(base_url='https://push.example.com/')
        result = notify.send('hello')

        assert result.ok
        assert patched_transport.requests[0]['url'] == 'https://push.example.com/send'

    def test_path_placeholder_with_credential(self, patched_transport):
        notify = PathTokenProvider(token='k')
        result = notify.send('hello')

        assert result.ok
        assert (
            patched_transport.requests[0]['url']
            == 'https://api.example.com/v1/sender/k'
        )


class TestFormats:
    def test_default_format_reaches_hook(self, patched_transport):
        MultiFormatProvider().send('hello')

        body = json.loads(patched_transport.requests[0]['data'])
        assert body['format'] == 'text'

    def test_specified_format_reaches_hook(self, patched_transport):
        MultiFormatProvider().send('hello', format='markdown')

        body = json.loads(patched_transport.requests[0]['data'])
        assert body['format'] == 'markdown'


class TestOptions:
    def test_option_default_value(self, patched_transport):
        OptionProvider().send('hello')

        body = json.loads(patched_transport.requests[0]['data'])
        assert body['bell'] == 'bell'


class TestEncoding:
    def test_json_encoding(self, patched_transport):
        Minimal().send('你好')

        request = patched_transport.requests[0]
        assert request['headers']['content-type'] == 'application/json'
        assert request['data'].decode('utf-8') == '{"text": "你好"}'

    def test_form_encoding(self, patched_transport):
        FormProvider().send('你好', title='提醒')

        request = patched_transport.requests[0]
        assert request['headers']['content-type'] == 'application/x-www-form-urlencoded'
        assert (
            request['data'].decode('utf-8')
            == 'title=%E6%8F%90%E9%86%92&text=%E4%BD%A0%E5%A5%BD'
        )


class TestSuccessCriteria:
    def test_declared_criteria_failure(self, patched_transport):
        patched_transport.content = b'{"errcode": 300001}'
        result = CriteriaProvider().send('hello')

        assert not result
        assert result.status_code == 200
        assert result.data == {'errcode': 300001}

    def test_declared_criteria_success(self, patched_transport):
        patched_transport.content = b'{"errcode": 0}'
        result = CriteriaProvider().send('hello')

        assert result.ok

    def test_custom_is_success(self, patched_transport):
        patched_transport.content = b'{"notification_id": "n1"}'
        result = CustomSuccessProvider(token='k').send('hello')

        assert result.ok

    def test_custom_is_success_failure(self, patched_transport):
        patched_transport.content = b'{}'
        result = CustomSuccessProvider(token='k').send('hello')

        assert not result


class TestDefaultHeaders:
    def test_default_headers_only(self, patched_transport):
        Minimal().send('hello')

        headers = patched_transport.requests[0]['headers']
        assert headers['user-agent'].startswith('ipush/')
        assert headers['content-type'] == 'application/json'

    def test_caller_headers_added_to_every_request(self, patched_transport):
        notify = Minimal(headers={'X-Tenant': 't1'})
        notify.send('first')
        notify.send('second')

        for request in patched_transport.requests:
            assert request['headers']['X-Tenant'] == 't1'


class TestHttpMethod:
    def test_default_method_is_post_with_body(self, patched_transport):
        result = Minimal().send('hello')

        assert result.ok
        request = patched_transport.requests[0]
        assert request['method'] == 'POST'
        assert request['url'] == 'https://api.example.com/send'
        assert request['data'] == b'{"text": "hello"}'

    def test_declared_method_sends_body(self, patched_transport):
        result = PutProvider().send('hello')

        assert result.ok
        request = patched_transport.requests[0]
        assert request['method'] == 'PUT'
        assert request['url'] == 'https://api.example.com/send'
        assert request['data'] == b'{"text": "hello"}'
        assert request['headers']['content-type'] == 'application/json'

    def test_get_moves_body_into_query(self, patched_transport):
        result = GetProvider().send('你好')

        assert result.ok
        request = patched_transport.requests[0]
        assert request['method'] == 'GET'
        assert request['url'] == (
            'https://api.example.com/send?text=%E4%BD%A0%E5%A5%BD'
        )
        assert request['data'] is None

    def test_get_merges_query_hook(self, patched_transport):
        """查询参数钩子与字段映射一并进入查询串，同名的以钩子为准。"""
        GetQueryProvider(token='k').send('hello')

        request = patched_transport.requests[0]
        query = parse_qs(urlsplit(request['url']).query)
        assert query == {'text': ['from-query'], 'token': ['k']}
        assert request['data'] is None

    def test_get_appends_to_existing_query(self, patched_transport):
        GetProvider(base_url='https://api.example.com/send?key=k').send('hello')

        assert patched_transport.requests[0]['url'] == (
            'https://api.example.com/send?key=k&text=hello'
        )

    def test_get_has_no_content_type(self, patched_transport):
        GetProvider(headers={'Authorization': 'Bearer k'}).send('hello')

        headers = patched_transport.requests[0]['headers']
        assert headers['user-agent'].startswith('ipush/')
        assert headers['Authorization'] == 'Bearer k'
        assert 'content-type' not in headers

    def test_head_moves_body_into_query(self, patched_transport):
        HeadProvider().send('hello')

        request = patched_transport.requests[0]
        assert request['method'] == 'HEAD'
        assert request['url'] == 'https://api.example.com/send?text=hello'
        assert request['data'] is None

    def test_method_is_case_insensitive(self, patched_transport):
        LowerGetProvider().send('hello')

        request = patched_transport.requests[0]
        assert request['method'] == 'GET'
        assert request['url'] == 'https://api.example.com/send?text=hello'

    def test_get_ignores_declared_encoding(self, patched_transport):
        GetFormProvider().send('hello')

        request = patched_transport.requests[0]
        assert request['url'] == 'https://api.example.com/send?text=hello'
        assert request['data'] is None

    def test_get_renders_non_string_value_as_text(self, patched_transport):
        class Counting(GetProvider):
            name = 'counting'

            def build_body(self, message, title, format, options):
                return {'count': 3, 'flag': True}

        Counting().send('hello')

        query = parse_qs(urlsplit(patched_transport.requests[0]['url']).query)
        assert query == {'count': ['3'], 'flag': ['True']}


class PigeonProvider(Provider):
    """非 HTTP 通道的测试平台：记录投递调用并返回预设结果。"""

    name = 'pigeon'
    base_url = 'https://api.example.com'
    channel = 'carrier-pigeon'
    credentials = (Credential('token'),)

    def __init__(self, failure=None, **config):
        super().__init__(**config)
        self.failure = failure
        self.delivered = []

    def build_body(self, message, title, format, options):
        self.built = (message, title, format, options)
        return {'text': message}

    def deliver(self, body):
        self.delivered.append(body)
        if self.failure is not None:
            return PushResult(
                ok=False,
                provider=type(self).name,
                error=type(self.failure).__name__,
                exception=self.failure,
            )
        return PushResult(ok=True, provider=type(self).name, status_code=250)


class TestDeliveryChannel:
    """非 HTTP 投递通道（provider-protocol 增量规格）。"""

    def test_non_http_channel_skips_http_transport(self, patched_transport):
        notify = PigeonProvider(token='k')
        result = notify.send('hello')

        assert result.ok and result.provider == 'pigeon'
        assert notify.built[0] == 'hello'
        assert len(notify.delivered) == 1
        assert patched_transport.requests == []

    def test_deliver_receives_field_mapping(self, patched_transport):
        notify = PigeonProvider(token='k')
        notify.send('你好')

        assert notify.delivered == [{'text': '你好'}]

    def test_default_channel_uses_http_transport(self, patched_transport):
        assert Minimal.channel == 'http'

        assert Minimal().send('hello').ok
        assert len(patched_transport.requests) == 1

    def test_non_http_channel_without_deliver_rejected(self):
        with pytest.raises(TypeError):

            class NoDeliver(Provider):
                name = 'nodeliver'
                channel = 'smtp'

                def build_body(self, message, title, format, options):
                    return {}

    def test_http_channel_must_not_override_deliver(self):
        with pytest.raises(TypeError):

            class HttpWithDeliver(Provider):
                name = 'httpwithdeliver'

                def build_body(self, message, title, format, options):
                    return {}

                def deliver(self, body):
                    return PushResult(ok=True)

    def test_subclass_inherits_deliver(self, patched_transport):
        class CarrierPigeon(PigeonProvider):
            name = 'carrier-pigeon'

        assert CarrierPigeon(token='k').send('hello').ok
        assert patched_transport.requests == []

    def test_transport_failure_returned_as_result(self):
        failure = ConnectionRefusedError('连接被拒绝')

        result = PigeonProvider(token='k', failure=failure).send('hello')

        assert not result
        assert result.exception is failure

    def test_empty_message_rejected_before_delivery(self):
        notify = PigeonProvider(token='k')

        with pytest.raises(ValueError):
            notify.send('   ')
        assert notify.delivered == []

    def test_unsupported_format_rejected_before_delivery(self):
        notify = PigeonProvider(token='k')

        with pytest.raises(UnsupportedFormatError):
            notify.send('hello', format='markdown')
        assert notify.delivered == []
