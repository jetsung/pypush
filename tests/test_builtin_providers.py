import base64
import json
from urllib.parse import parse_qs
from urllib.parse import quote_plus
from urllib.parse import urlsplit

import pytest

from ipush import Alertzy
from ipush import Bark
from ipush import Chanify
from ipush import Dingtalk
from ipush import Email
from ipush import Feishu
from ipush import get_provider
from ipush import Juhe
from ipush import Lark
from ipush import list_providers
from ipush import Matrix
from ipush import Notify
from ipush import Ntfy
from ipush import PushMe
from ipush import PushPlus
from ipush import SCMax
from ipush import Showdoc
from ipush import Telegram
from ipush import Webhook
from ipush import WebhookForm
from ipush import WebhookGet
from ipush import WeCom
from ipush import WxPusher
from ipush import WxPusherSpt
from ipush import Xizhi
from ipush._provider import Provider as ProviderBase
from ipush._transport import TransportResponse
from ipush.errors import ProviderConfigError
from ipush.errors import UnsupportedFormatError

# Email 不经 HTTP: 服务器地址复用 base_url, 没有默认服务器
EMAIL_CONFIG = {
    'base_url': 'smtp://smtp.example.com',
    'from_addr': 'alert@example.com',
    'to': 'a@example.com',
}

# Matrix 没有默认服务器, base_url 必填
MATRIX_CONFIG = {
    'base_url': 'https://chat.example.com',
    'token': 'k',
    'room_id': '!room:example.com',
}

# Webhook 没有默认地址, base_url 是调用方给定的完整请求地址
HOOK = 'https://example.com/hook'

# SCMax 的地址由 SendKey 推导 (测试使用假 SendKey)
SCMAX_CONFIG = {'sendkey': 'scx-13132-abcdefghijklmnopqrstuvwx'}

# PushMe 的 push_key (测试使用假值)
PUSHME_CONFIG = {'push_key': 'PMtest1234'}

BUILTIN_PROVIDERS = [
    ('alertzy', Alertzy, {'token': 'k'}),
    ('bark', Bark, {'token': 'k'}),
    ('chanify', Chanify, {'token': 'k'}),
    ('dingtalk', Dingtalk, {'token': 'k'}),
    ('email', Email, EMAIL_CONFIG),
    ('feishu', Feishu, {'token': 'k'}),
    ('juhe', Juhe, {'token': 'k', 'service_id': 'sid'}),
    ('lark', Lark, {'token': 'k'}),
    ('matrix', Matrix, MATRIX_CONFIG),
    ('ntfy', Ntfy, {'topic': 'mytopic'}),
    ('notify', Notify, {'token': 'k', 'user_id': 'u'}),
    ('pushme', PushMe, PUSHME_CONFIG),
    ('pushplus', PushPlus, {'token': 'k'}),
    ('scmax', SCMax, SCMAX_CONFIG),
    ('showdoc', Showdoc, {'token': 'k'}),
    ('telegram', Telegram, {'token': 'k', 'chat_id': 'c'}),
    ('webhook', Webhook, {'base_url': 'https://example.com/hook'}),
    ('webhook-form', WebhookForm, {'base_url': 'https://example.com/hook'}),
    ('webhook-get', WebhookGet, {'base_url': 'https://example.com/hook'}),
    ('wecom', WeCom, {'token': 'k'}),
    ('wxpusher', WxPusher, {'app_token': 'k', 'uids': 'UID_1'}),
    ('wxpusher-spt', WxPusherSpt, {'spt': 'k'}),
    ('xizhi', Xizhi, {'token': 'k'}),
]

SUCCESS_DECLARATIONS = {
    'dingtalk': ('errcode', 0),
    'wecom': ('errcode', 0),
    'email': None,  # 不经 HTTP, 不适用业务成功判据
    'feishu': ('code', 0),
    'lark': ('code', 0),
    'matrix': None,  # Matrix 覆盖 is_success，不通过 success 声明
    'ntfy': ('event', 'message'),
    'bark': ('code', 200),
    'pushplus': ('code', 200),
    'scmax': None,  # SCMax 覆盖 is_success，以 pushid 非空为准
    'xizhi': ('code', 200),
    'juhe': ('code', 200),
    'telegram': ('ok', True),
    'showdoc': ('error_code', 0),
    'alertzy': ('response', 'success'),
    'chanify': None,
    'notify': None,  # Notify 覆盖 is_success，不通过 success 声明
    'pushme': None,  # PushMe 覆盖 send()，以响应纯文本 success 为准
    'wxpusher': None,  # WxPusher 覆盖 is_success，逐目标判定
    'wxpusher-spt': None,
    'webhook': None,  # Webhook 不声明判据，以 HTTP 2xx 为成功
    'webhook-form': None,
    'webhook-get': None,
}

# 各平台满足业务成功判据的响应
SUCCESS_RESPONSES = {
    'alertzy': b'{"response": "success"}',
    'bark': b'{"code": 200}',
    'chanify': b'{"message": "ok"}',
    'dingtalk': b'{"errcode": 0}',
    'feishu': b'{"code": 0}',
    'juhe': b'{"code": 200}',
    'lark': b'{"code": 0}',
    'matrix': b'{"event_id": "$e1"}',
    'ntfy': b'{"event": "message"}',
    'notify': b'{"notification_id": "n1"}',
    'pushme': b'success',
    'pushplus': b'{"code": 200}',
    'scmax': b'{"pushid": "401", "message_id": "401"}',
    'showdoc': b'{"error_code": 0}',
    'telegram': b'{"ok": true}',
    'webhook': b'{"code": 0}',
    'webhook-form': b'{"code": 0}',
    'webhook-get': b'{"code": 0}',
    'wecom': b'{"errcode": 0}',
    'wxpusher': b'{"code": 1000}',
    'wxpusher-spt': b'{"code": 1000}',
    'xizhi': b'{"code": 200}',
}

UNSUPPORTED_FORMAT_CANDIDATES = ('markdown', 'json', 'html', 'text', 'yaml')


def unsupported_format(cls):
    for fmt in UNSUPPORTED_FORMAT_CANDIDATES:
        if fmt not in cls.formats:
            return fmt
    raise AssertionError(f'{cls.name} 声明了全部候选格式')


def body_of(transport, index=0):
    return json.loads(transport.requests[index]['data'].decode('utf-8'))


class TestBuiltinInventory:
    @pytest.mark.parametrize('name,cls,config', BUILTIN_PROVIDERS)
    def test_provider_registered(self, name, cls, config):
        assert get_provider(name) is cls

    @pytest.mark.parametrize('name,cls,config', BUILTIN_PROVIDERS)
    def test_class_name_attribute(self, name, cls, config):
        assert cls.name == name

    def test_inventory(self):
        names = set(list_providers())
        assert names >= {name for name, _, _ in BUILTIN_PROVIDERS}

    def test_top_level_import(self):
        for _, cls, _config in BUILTIN_PROVIDERS:
            assert issubclass(cls, ProviderBase)


class TestSuccessDeclarations:
    @pytest.mark.parametrize('name,cls,config', BUILTIN_PROVIDERS)
    def test_declaration_matches_spec(self, name, cls, config):
        assert cls.success == SUCCESS_DECLARATIONS[name]

    def test_dingtalk_business_failure(self, patched_transport):
        patched_transport.content = b'{"errcode": 300001}'
        assert not Dingtalk(token='k').send('你好')

    def test_chanify_http_success_without_criteria(self, patched_transport):
        assert Chanify(token='k').send('你好')

    def test_notify_success_by_custom_criteria(self, patched_transport):
        patched_transport.content = b'{"notification_id": "n1"}'
        assert Notify(token='k', user_id='u').send('你好')


class TestContract:
    """对全部内置平台参数化执行的协议契约测试。"""

    @pytest.mark.parametrize('name,cls,config', BUILTIN_PROVIDERS)
    def test_missing_required_credentials_rejected(
        self, name, cls, config, patched_transport
    ):
        with pytest.raises(ProviderConfigError):
            cls()
        assert patched_transport.requests == []

    # SCMax 的地址由 SendKey 推导, 不接受 base_url 覆盖
    @pytest.mark.parametrize(
        'name,cls,config',
        [item for item in BUILTIN_PROVIDERS if item[0] != 'scmax'],
    )
    def test_base_url_override(self, name, cls, config, patched_transport, message):
        if name in SUCCESS_RESPONSES:
            patched_transport.content = SUCCESS_RESPONSES[name]

        # HTTP 平台以 https:// 覆盖地址, 非 HTTP 通道的平台按自己的协议前缀覆盖
        scheme = 'https' if cls.channel == 'http' else 'smtp'
        notify = cls(**{**config, 'base_url': f'{scheme}://push.example.com'})

        assert notify.send(message).ok
        if cls.channel == 'http':
            assert patched_transport.requests[0]['url'].startswith(
                'https://push.example.com'
            )
        else:
            assert patched_transport.smtp.deliveries[0]['host'] == 'push.example.com'

    @pytest.mark.parametrize('name,cls,config', BUILTIN_PROVIDERS)
    def test_unsupported_format_rejected(
        self, name, cls, config, patched_transport, message
    ):
        with pytest.raises(UnsupportedFormatError):
            cls(**config).send(message, format=unsupported_format(cls))
        assert patched_transport.requests == []

    @pytest.mark.parametrize(
        'name,cls,config',
        [item for item in BUILTIN_PROVIDERS if not item[1].supports_title],
    )
    def test_title_ignored_when_unsupported(
        self, name, cls, config, patched_transport, message
    ):
        patched_transport.content = SUCCESS_RESPONSES[name]
        result = cls(**config).send(message, title='提醒')

        assert result.ok
        assert body_of(patched_transport) != {}

    @pytest.mark.parametrize('name,cls,config', BUILTIN_PROVIDERS)
    def test_instance_reusable(self, name, cls, config, patched_transport, message):
        if name in SUCCESS_RESPONSES:
            patched_transport.content = SUCCESS_RESPONSES[name]
        notify = cls(**config)
        first = notify.send(message)
        second = notify.send(message)

        assert first.ok
        assert second.ok
        assert len(patched_transport.deliveries) == 2


class TestAlertzy:
    def test_send(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['alertzy']
        result = Alertzy(token='k').send(message, title='提醒')

        assert result.ok
        assert patched_transport.requests[0]['url'] == 'https://alertzy.app/send'
        fields = parse_qs(patched_transport.requests[0]['data'].decode('utf-8'))
        assert fields == {
            'accountKey': ['k'],
            'title': ['提醒'],
            'message': [message],
        }

    def test_default_title(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['alertzy']
        Alertzy(token='k').send(message)

        fields = parse_qs(patched_transport.requests[0]['data'].decode('utf-8'))
        assert fields['title'] == ['新消息']


class TestBark:
    def test_send(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['bark']
        result = Bark(token='k').send(message, title='提醒')

        assert result.ok
        assert patched_transport.requests[0]['url'] == 'https://api.day.app/push'
        assert body_of(patched_transport) == {
            'device_key': 'k',
            'title': '提醒',
            'body': message,
        }

    def test_custom_base_url(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['bark']
        Bark(token='k', base_url='https://push.example.com').send(message)

        assert patched_transport.requests[0]['url'] == 'https://push.example.com/push'


class TestChanify:
    def test_send(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['chanify']
        result = Chanify(token='k').send(message)

        assert result.ok
        assert (
            patched_transport.requests[0]['url']
            == 'https://api.chanify.net/v1/sender/k'
        )
        assert body_of(patched_transport) == {'text': message}

    def test_custom_base_url(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['chanify']
        Chanify(token='k', base_url='https://chanify.example.com').send(message)

        assert (
            patched_transport.requests[0]['url']
            == 'https://chanify.example.com/v1/sender/k'
        )


class TestDingtalk:
    def test_text(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['dingtalk']
        result = Dingtalk(token='k').send(message, title='提醒')

        assert result.ok
        assert patched_transport.requests[0]['url'] == (
            'https://oapi.dingtalk.com/robot/send?access_token=k'
        )
        assert body_of(patched_transport) == {
            'msgtype': 'text',
            'text': {'title': '提醒', 'content': message},
        }

    def test_markdown(self, patched_transport, markdown_message):
        patched_transport.content = SUCCESS_RESPONSES['dingtalk']
        Dingtalk(token='k').send(markdown_message, title='提醒', format='markdown')

        assert body_of(patched_transport) == {
            'msgtype': 'markdown',
            'markdown': {'title': '提醒', 'text': markdown_message},
        }

    def test_signature(self, patched_transport, monkeypatch, message):
        patched_transport.content = SUCCESS_RESPONSES['dingtalk']
        monkeypatch.setattr('ipush.provider.dingtalk.time.time', lambda: 1703172934.0)
        Dingtalk(token='k', secret='dingtalk').send(message)

        url = patched_transport.requests[0]['url']
        assert 'access_token=k' in url
        assert 'timestamp=1703172934000' in url
        assert 'sign=aCvJuxhHC5I89JuWhmbWXa7HjbCNOzFN%2FYMw%2B%2BxLk7Y%3D' in url

    def test_no_signature_without_secret(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['dingtalk']
        Dingtalk(token='k').send(message)

        url = patched_transport.requests[0]['url']
        assert 'timestamp' not in url
        assert 'sign' not in url


class TestFeishu:
    def test_send_without_secret(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['feishu']
        result = Feishu(token='k').send(message)

        assert result.ok
        assert patched_transport.requests[0]['url'] == (
            'https://open.feishu.cn/open-apis/bot/v2/hook/k'
        )
        body = body_of(patched_transport)
        assert body == {'msg_type': 'text', 'content': {'text': message}}
        assert 'sign' not in body

    def test_signature(self, patched_transport, monkeypatch, message):
        patched_transport.content = SUCCESS_RESPONSES['feishu']
        monkeypatch.setattr('ipush.provider.feishu.time.time', lambda: 1703172707.0)
        Feishu(token='k', secret='feishu').send(message)

        body = body_of(patched_transport)
        assert body['timestamp'] == '1703172707'
        assert body['sign'] == 'NnJCAEJ4jixMBRllUd+3O9Dnn8XBOxGBLivSsrcBRT4='


class TestLark:
    def test_send(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['lark']
        result = Lark(token='k').send(message)

        assert result.ok
        assert patched_transport.requests[0]['url'] == (
            'https://open.larksuite.com/open-apis/bot/v2/hook/k'
        )
        assert body_of(patched_transport) == {
            'msg_type': 'text',
            'content': {'text': message},
        }

    def test_signature_same_rule_as_feishu(
        self, patched_transport, monkeypatch, message
    ):
        monkeypatch.setattr('ipush.provider.feishu.time.time', lambda: 1703172707.0)
        Lark(token='k', secret='feishu').send(message)

        body = body_of(patched_transport)
        assert body['sign'] == 'NnJCAEJ4jixMBRllUd+3O9Dnn8XBOxGBLivSsrcBRT4='


class TestMatrix:
    @pytest.fixture
    def accepted(self, patched_transport):
        patched_transport.content = b'{"event_id": "$e1"}'
        return patched_transport

    def test_send_text(self, accepted, message):
        result = Matrix(**MATRIX_CONFIG).send(message)

        assert result.ok
        request = accepted.requests[0]
        assert request['method'] == 'PUT'
        assert request['headers']['Authorization'] == 'Bearer k'
        prefix = (
            'https://chat.example.com/_matrix/client/v3'
            '/rooms/!room:example.com/send/m.room.message/'
        )
        assert request['url'].startswith(prefix)
        assert len(request['url'][len(prefix) :]) == 32  # 事务 ID 为 UUID 的十六进制
        assert body_of(accepted) == {'msgtype': 'm.text', 'body': message}

    def test_send_html(self, accepted):
        result = Matrix(**MATRIX_CONFIG).send('<b>你好</b> &amp; 世界', format='html')

        assert result.ok
        assert body_of(accepted) == {
            'msgtype': 'm.text',
            'body': '你好 & 世界',
            'format': 'org.matrix.custom.html',
            'formatted_body': '<b>你好</b> &amp; 世界',
        }

    def test_html_without_text_falls_back_to_source(self, accepted):
        Matrix(**MATRIX_CONFIG).send('<br>', format='html')

        assert body_of(accepted)['body'] == '<br>'

    def test_title_ignored(self, accepted, message):
        Matrix(**MATRIX_CONFIG).send(message, title='提醒')

        assert body_of(accepted) == {'msgtype': 'm.text', 'body': message}

    def test_unsupported_format(self, patched_transport, message):
        with pytest.raises(UnsupportedFormatError):
            Matrix(**MATRIX_CONFIG).send(message, format='markdown')

        assert patched_transport.requests == []

    def test_room_alias_encoded(self, accepted, message):
        Matrix(**{**MATRIX_CONFIG, 'room_id': '#work:example.com'}).send(message)

        assert '/rooms/%23work:example.com/send/' in accepted.requests[0]['url']

    def test_trailing_slash_in_base_url(self, accepted, message):
        Matrix(**{**MATRIX_CONFIG, 'base_url': 'https://chat.example.com/'}).send(
            message
        )

        prefix = 'https://chat.example.com/_matrix/client/v3/rooms/'
        assert accepted.requests[0]['url'].startswith(prefix)

    def test_transaction_id_unique_per_send(self, accepted, message):
        notify = Matrix(**MATRIX_CONFIG)
        notify.send(message)
        notify.send(message)

        urls = [request['url'] for request in accepted.requests]
        assert urls[0] != urls[1]
        assert urls[0].rsplit('/', 1)[0] == urls[1].rsplit('/', 1)[0]

    def test_token_not_in_body_or_url(self, accepted, message):
        Matrix(**{**MATRIX_CONFIG, 'token': 'secret-token'}).send(message)

        request = accepted.requests[0]
        assert 'secret-token' not in request['url']
        assert 'secret-token' not in request['data'].decode('utf-8')

    def test_homeserver_required(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            Matrix(token='k', room_id='!room:example.com')

        assert 'base_url' in str(excinfo.value)

    @pytest.mark.parametrize(
        'room_id', ['work', '@bot:example.com', 'https://chat.example.com']
    )
    def test_room_id_rejected(self, room_id):
        with pytest.raises(ProviderConfigError):
            Matrix(**{**MATRIX_CONFIG, 'room_id': room_id})

    @pytest.mark.parametrize('room_id', ['!room:example.com', '#work:example.com'])
    def test_room_id_accepted(self, room_id):
        assert Matrix(**{**MATRIX_CONFIG, 'room_id': room_id}).room_id == room_id

    def test_server_confirms_event(self, patched_transport, message):
        patched_transport.content = b'{"event_id": "$e1"}'

        assert Matrix(**MATRIX_CONFIG).send(message)

    def test_server_response_without_event_id(self, patched_transport, message):
        patched_transport.content = b'{}'

        assert not Matrix(**MATRIX_CONFIG).send(message)

    def test_server_rejects_token(self, patched_transport, message):
        patched_transport.status_code = 401
        patched_transport.content = (
            b'{"errcode": "M_UNKNOWN_TOKEN", "error": "Invalid access token"}'
        )

        result = Matrix(**MATRIX_CONFIG).send(message)

        assert not result.ok
        assert result.status_code == 401


class TestJuhe:
    def test_send(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['juhe']
        result = Juhe(token='k', service_id='sid').send(message, title='提醒')

        assert result.ok
        assert (
            patched_transport.requests[0]['url']
            == 'https://tui.juhe.cn/api/plus/pushApi'
        )
        fields = parse_qs(patched_transport.requests[0]['data'].decode('utf-8'))
        assert fields == {
            'token': ['k'],
            'service_id': ['sid'],
            'title': ['提醒'],
            'content': [message],
            'doc_type': ['txt'],
        }

    def test_markdown_doc_type(self, patched_transport, markdown_message):
        patched_transport.content = SUCCESS_RESPONSES['juhe']
        Juhe(token='k', service_id='sid').send(
            markdown_message, title='提醒', format='markdown'
        )

        fields = parse_qs(patched_transport.requests[0]['data'].decode('utf-8'))
        assert fields['doc_type'] == ['markdown']

    def test_service_id_required(self, patched_transport):
        patched_transport.content = SUCCESS_RESPONSES['juhe']
        with pytest.raises(ProviderConfigError) as excinfo:
            Juhe(token='k')
        assert 'service_id' in str(excinfo.value)


class TestNtfy:
    @pytest.fixture
    def accepted(self, patched_transport):
        patched_transport.content = b'{"event": "message", "topic": "mytopic"}'
        return patched_transport

    def test_send(self, accepted, message):
        result = Ntfy(topic='mytopic').send(message, title='提醒')

        assert result.ok
        assert accepted.requests[0]['url'] == 'https://ntfy.sh/'
        body = body_of(accepted)
        assert body['topic'] == 'mytopic'
        assert body['title'] == '提醒'
        assert body['message'] == message

    def test_trailing_slash_in_base_url(self, accepted, message):
        Ntfy(topic='mytopic', base_url='https://ntfy.example.com/').send(message)

        assert accepted.requests[0]['url'] == 'https://ntfy.example.com/'

    def test_invalid_topic(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            Ntfy(topic='my topic')

        assert 'my topic' not in str(excinfo.value)
        assert '64' in str(excinfo.value)

    def test_topic_too_long(self):
        with pytest.raises(ProviderConfigError):
            Ntfy(topic='a' * 65)

    def test_valid_topic(self):
        assert Ntfy(topic='my_topic-1').topic == 'my_topic-1'

    def test_token_auth(self, accepted, message):
        Ntfy(topic='mytopic', token='k').send(message)

        assert accepted.requests[0]['headers']['Authorization'] == 'Bearer k'

    def test_no_auth(self, accepted, message):
        Ntfy(topic='mytopic').send(message)

        assert 'Authorization' not in accepted.requests[0]['headers']

    def test_basic_auth(self, accepted, message):
        Ntfy(topic='mytopic', username='u', password='p').send(message)

        assert accepted.requests[0]['headers']['Authorization'] == 'Basic dTpw'

    def test_basic_auth_encoded_as_utf8(self, accepted, message):
        Ntfy(topic='mytopic', username='用户', password='口令').send(message)

        expected = base64.b64encode('用户:口令'.encode()).decode('ascii')
        assert accepted.requests[0]['headers']['Authorization'] == f'Basic {expected}'

    def test_username_without_password(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            Ntfy(topic='mytopic', username='u')

        assert 'password' in str(excinfo.value)

    def test_password_without_username(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            Ntfy(topic='mytopic', password='p')

        assert 'username' in str(excinfo.value)

    def test_token_takes_precedence_over_basic(self, accepted, message):
        Ntfy(topic='mytopic', token='k', username='u', password='p').send(message)

        assert accepted.requests[0]['headers']['Authorization'] == 'Bearer k'

    def test_token_not_in_body_or_url(self, accepted, message):
        Ntfy(topic='mytopic', token='secret-token').send(message)

        request = accepted.requests[0]
        assert 'secret-token' not in request['url']
        assert 'secret-token' not in request['data'].decode('utf-8')

    def test_title(self, accepted, message):
        Ntfy(topic='mytopic').send(message, title='提醒')

        assert body_of(accepted)['title'] == '提醒'

    def test_no_title(self, accepted, message):
        Ntfy(topic='mytopic').send(message)

        body = body_of(accepted)
        assert body['topic'] == 'mytopic'
        assert body['message'] == message
        assert 'title' not in body

    def test_markdown(self, accepted, markdown_message):
        Ntfy(topic='mytopic').send(markdown_message, format='markdown')

        body = body_of(accepted)
        assert body['message'] == markdown_message
        assert body['markdown'] is True

    def test_plain_text(self, accepted, message):
        Ntfy(topic='mytopic').send(message)

        assert 'markdown' not in body_of(accepted)

    def test_unsupported_format(self, patched_transport, message):
        with pytest.raises(UnsupportedFormatError):
            Ntfy(topic='mytopic').send(message, format='html')

        assert patched_transport.requests == []

    def test_default_priority(self, accepted, message):
        Ntfy(topic='mytopic').send(message)

        assert body_of(accepted)['priority'] == 3

    def test_priority(self, accepted, message):
        Ntfy(topic='mytopic').send(message, priority=5)

        assert body_of(accepted)['priority'] == 5

    def test_priority_out_of_range(self, patched_transport, message):
        with pytest.raises(ValueError):
            Ntfy(topic='mytopic').send(message, priority=8)

        assert patched_transport.requests == []

    def test_priority_must_be_int(self, patched_transport, message):
        with pytest.raises(ValueError):
            Ntfy(topic='mytopic').send(message, priority='4')

        assert patched_transport.requests == []

    def test_tags_from_string(self, accepted, message):
        Ntfy(topic='mytopic').send(message, tags='warning, skull')

        assert body_of(accepted)['tags'] == ['warning', 'skull']

    def test_tags_from_sequence(self, accepted, message):
        Ntfy(topic='mytopic').send(message, tags=['warning', 'skull'])

        assert body_of(accepted)['tags'] == ['warning', 'skull']

    def test_empty_tags_omitted(self, accepted, message):
        Ntfy(topic='mytopic').send(message, tags=' , ')

        assert 'tags' not in body_of(accepted)

    def test_click_and_icon(self, accepted, message):
        Ntfy(topic='mytopic').send(
            message,
            click='https://example.com',
            icon='https://example.com/a.png',
        )

        body = body_of(accepted)
        assert body['click'] == 'https://example.com'
        assert body['icon'] == 'https://example.com/a.png'

    def test_attach_and_delay(self, accepted, message):
        Ntfy(topic='mytopic').send(
            message,
            attach='https://example.com/a.jpg',
            filename='a.jpg',
            delay='30min',
        )

        body = body_of(accepted)
        assert body['attach'] == 'https://example.com/a.jpg'
        assert body['filename'] == 'a.jpg'
        assert body['delay'] == '30min'

    def test_options_omitted(self, accepted, message):
        Ntfy(topic='mytopic').send(message)

        assert set(body_of(accepted)) == {'topic', 'message', 'priority'}

    def test_custom_server(self, accepted, message):
        result = Ntfy(
            topic='mytopic', token='k', base_url='https://ntfy.example.com'
        ).send(message)

        assert result.ok
        request = accepted.requests[0]
        assert request['url'] == 'https://ntfy.example.com/'
        assert request['headers']['Authorization'] == 'Bearer k'
        assert body_of(accepted)['message'] == message

    def test_server_confirms_message(self, patched_transport, message):
        patched_transport.content = b'{"event": "message"}'

        assert Ntfy(topic='mytopic').send(message)

    def test_server_response_event_mismatch(self, patched_transport, message):
        patched_transport.content = b'{"event": "open"}'

        assert not Ntfy(topic='mytopic').send(message)

    def test_server_response_not_json_object(self, patched_transport, message):
        patched_transport.content = b'ok'

        assert not Ntfy(topic='mytopic').send(message)


class TestNotify:
    def test_send(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['notify']
        result = Notify(token='k', user_id='u').send(message, title='提醒')

        assert result.ok
        assert (
            patched_transport.requests[0]['url'] == 'https://notify.dev/api/v1/notify'
        )
        assert patched_transport.requests[0]['headers']['Authorization'] == 'k'
        assert body_of(patched_transport) == {
            'user_id': 'u',
            'title': '提醒',
            'body': message,
        }

    def test_token_not_in_body(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['notify']
        Notify(token='secret-token', user_id='u').send(message)

        assert 'secret-token' not in patched_transport.requests[0]['data'].decode(
            'utf-8'
        )


class TestPushMe:
    def test_missing_credentials_rejected(self, patched_transport):
        with pytest.raises(ProviderConfigError):
            PushMe()
        assert patched_transport.requests == []

    def test_temp_key_only(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['pushme']
        result = PushMe(temp_key='tk').send(message, title='提醒')

        assert result.ok
        fields = parse_qs(patched_transport.requests[0]['data'].decode('utf-8'))
        assert fields['temp_key'] == ['tk']
        assert 'push_key' not in fields

    def test_default_url(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['pushme']
        result = PushMe(**PUSHME_CONFIG).send(message, title='提醒')

        assert result.ok
        assert patched_transport.requests[0]['url'] == 'https://push.i-i.me/'

    def test_custom_server(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['pushme']
        notify = PushMe(**PUSHME_CONFIG, base_url='https://push.example.com:3010')
        result = notify.send(message)

        assert result.ok
        assert patched_transport.requests[0]['url'] == (
            'https://push.example.com:3010/'
        )

    def test_send(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['pushme']
        result = PushMe(**PUSHME_CONFIG).send(message, title='提醒')

        assert result.ok
        request = patched_transport.requests[0]
        assert request['headers']['content-type'] == (
            'application/x-www-form-urlencoded'
        )
        assert parse_qs(request['data'].decode('utf-8')) == {
            'push_key': ['PMtest1234'],
            'title': ['提醒'],
            'content': [message],
            'type': ['text'],
        }

    @pytest.mark.parametrize('fmt', ['text', 'markdown', 'html', 'url'])
    def test_type_mapping(self, patched_transport, message, fmt):
        patched_transport.content = SUCCESS_RESPONSES['pushme']
        result = PushMe(**PUSHME_CONFIG).send(message, format=fmt)

        assert result.ok
        fields = parse_qs(patched_transport.requests[0]['data'].decode('utf-8'))
        assert fields['type'] == [fmt]

    def test_date_option(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['pushme']
        result = PushMe(**PUSHME_CONFIG).send(
            message, title='提醒', date='2026-12-31 12:00:00'
        )

        assert result.ok
        fields = parse_qs(patched_transport.requests[0]['data'].decode('utf-8'))
        assert fields['date'] == ['2026-12-31 12:00:00']

    def test_date_omitted(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['pushme']
        result = PushMe(**PUSHME_CONFIG).send(message, title='提醒')

        assert result.ok
        fields = parse_qs(patched_transport.requests[0]['data'].decode('utf-8'))
        assert 'date' not in fields

    def test_unsupported_format(self, patched_transport, message):
        with pytest.raises(UnsupportedFormatError):
            PushMe(**PUSHME_CONFIG).send(message, format='chart')
        assert patched_transport.requests == []

    def test_success_text(self, patched_transport, message):
        patched_transport.content = b'success'
        assert PushMe(**PUSHME_CONFIG).send(message).ok

    def test_success_text_with_trailing_whitespace(self, patched_transport, message):
        patched_transport.content = b'success\n'
        assert PushMe(**PUSHME_CONFIG).send(message).ok

    def test_business_failure_on_http_200(self, patched_transport, message):
        patched_transport.content = 'push_key 无效'.encode()
        result = PushMe(**PUSHME_CONFIG).send(message)

        assert not result.ok
        assert 'push_key 无效' in result.error

    def test_http_error(self, patched_transport, message):
        patched_transport.status_code = 500
        patched_transport.content = b'Internal Server Error'
        result = PushMe(**PUSHME_CONFIG).send(message)

        assert not result.ok
        assert result.status_code == 500


class TestPushPlus:
    def test_send(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['pushplus']
        result = PushPlus(token='k').send(message, title='提醒')

        assert result.ok
        assert patched_transport.requests[0]['url'] == 'https://www.pushplus.plus/send'
        assert body_of(patched_transport) == {
            'token': 'k',
            'title': '提醒',
            'content': message,
            'template': 'html',
        }

    def test_text_maps_to_txt(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['pushplus']
        PushPlus(token='k').send(message, format='text')

        assert body_of(patched_transport)['template'] == 'txt'


class StaticTransport:
    """返回固定状态码、内容与响应头的假传输层, 可按请求次数依次给出多个响应。"""

    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def request(self, method, url, *, headers=None, data=None, **kwargs):
        index = min(len(self.calls), len(self.responses) - 1)
        status_code, content, response_headers = self.responses[index]
        self.calls.append((method, url, headers, data))
        return TransportResponse(
            status_code=status_code,
            content=content,
            headers=response_headers,
            url=url,
        )


class TestSCMax:
    def test_url_from_sendkey(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['scmax']
        result = SCMax(**SCMAX_CONFIG).send(message)

        assert result.ok
        request = patched_transport.requests[0]
        assert request['method'] == 'POST'
        assert request['url'] == 'https://13132.max.ft07.com/v1/send'
        assert request['headers']['Authorization'] == (
            'Bearer scx-13132-abcdefghijklmnopqrstuvwx'
        )
        assert 'scx-13132' not in request['url']
        assert 'scx-13132' not in request['data'].decode('utf-8')

    @pytest.mark.parametrize(
        'sendkey', ['sct-13132-abc', 'scx-abc-abcdefghijklmnopqrstuv', 'scx-13132-']
    )
    def test_invalid_sendkey(self, sendkey):
        with pytest.raises(ProviderConfigError) as excinfo:
            SCMax(sendkey=sendkey)

        assert 'sendkey' in str(excinfo.value)
        assert sendkey not in str(excinfo.value)

    def test_sendkey_required(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            SCMax()

        assert 'sendkey' in str(excinfo.value)

    def test_base_url_not_overridable(self, patched_transport, message):
        SCMax(**{**SCMAX_CONFIG, 'base_url': 'https://push.example.com'}).send(message)

        assert (
            patched_transport.requests[0]['url'] == 'https://13132.max.ft07.com/v1/send'
        )

    def test_send(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['scmax']
        result = SCMax(**SCMAX_CONFIG).send(message, title='iPush')

        assert result.ok
        request = patched_transport.requests[0]
        assert request['headers']['content-type'] == 'application/json'
        assert body_of(patched_transport) == {'title': 'iPush', 'desp': message}

    def test_markdown(self, patched_transport, markdown_message):
        SCMax(**SCMAX_CONFIG).send(markdown_message, format='markdown')

        assert body_of(patched_transport) == {
            'title': '新消息',
            'desp': markdown_message,
        }

    def test_short_and_tags(self, patched_transport, message):
        SCMax(**SCMAX_CONFIG).send(
            message, title='iPush', short='部署完成', tags='生产|备份'
        )

        assert body_of(patched_transport) == {
            'title': 'iPush',
            'desp': message,
            'short': '部署完成',
            'tags': '生产|备份',
        }

    def test_tags_from_list(self, patched_transport, message):
        SCMax(**SCMAX_CONFIG).send(message, tags=['生产', '备份'])

        assert body_of(patched_transport)['tags'] == ['生产', '备份']

    def test_noip(self, patched_transport, message):
        SCMax(**SCMAX_CONFIG).send(message, noip=True)

        assert body_of(patched_transport)['noip'] is True

    def test_optional_fields_omitted(self, patched_transport, message):
        SCMax(**SCMAX_CONFIG).send(message)

        assert body_of(patched_transport) == {'title': '新消息', 'desp': message}

    def test_pushid_kept(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['scmax']
        result = SCMax(**SCMAX_CONFIG).send(message)

        assert result.ok
        assert result.data == {'pushid': '401', 'message_id': '401'}

    def test_business_error(self, patched_transport, message):
        patched_transport.status_code = 401
        patched_transport.content = b'{"code": "invalid_key", "message": "..."}'

        result = SCMax(**SCMAX_CONFIG).send(message)

        assert not result.ok
        assert result.status_code == 401

    def test_request_id_readable(self, message, monkeypatch):
        transport = StaticTransport(
            [
                (
                    200,
                    b'{"pushid": "401", "message_id": "401"}',
                    {'X-Request-ID': 'req-1'},
                )
            ]
        )
        monkeypatch.setattr('ipush._provider.Provider.http', transport)

        result = SCMax(**SCMAX_CONFIG).send(message)

        assert result.ok
        assert result.response.headers['X-Request-ID'] == 'req-1'

    def test_429_retries_once(self, message, monkeypatch):
        sleeps = []
        monkeypatch.setattr('ipush.provider.scmax.time.sleep', sleeps.append)
        transport = StaticTransport(
            [
                (
                    429,
                    b'{"error":"too_many_requests","scope":"sendkey"}',
                    {'Retry-After': '1'},
                ),
                (200, b'{"pushid": "401", "message_id": "401"}', {}),
            ]
        )
        monkeypatch.setattr('ipush._provider.Provider.http', transport)

        result = SCMax(**SCMAX_CONFIG).send(message)

        assert result.ok
        assert result.data == {'pushid': '401', 'message_id': '401'}
        assert sleeps == [1]
        assert len(transport.calls) == 2

    def test_retry_after_over_limit(self, message, monkeypatch):
        sleeps = []
        monkeypatch.setattr('ipush.provider.scmax.time.sleep', sleeps.append)
        transport = StaticTransport(
            [(429, b'{"error":"too_many_requests"}', {'Retry-After': '3600'})]
        )
        monkeypatch.setattr('ipush._provider.Provider.http', transport)

        result = SCMax(**SCMAX_CONFIG).send(message)

        assert not result.ok
        assert result.status_code == 429
        assert '3600' in result.error
        assert sleeps == []
        assert len(transport.calls) == 1

    def test_retry_after_missing(self, message, monkeypatch):
        sleeps = []
        monkeypatch.setattr('ipush.provider.scmax.time.sleep', sleeps.append)
        transport = StaticTransport([(429, b'{"error":"too_many_requests"}', {})])
        monkeypatch.setattr('ipush._provider.Provider.http', transport)

        result = SCMax(**SCMAX_CONFIG).send(message)

        assert not result.ok
        assert sleeps == []
        assert len(transport.calls) == 1

    def test_4xx_not_retried(self, message, monkeypatch):
        sleeps = []
        monkeypatch.setattr('ipush.provider.scmax.time.sleep', sleeps.append)
        transport = StaticTransport([(401, b'{"code": "invalid_key"}', {})])
        monkeypatch.setattr('ipush._provider.Provider.http', transport)

        result = SCMax(**SCMAX_CONFIG).send(message)

        assert not result.ok
        assert result.status_code == 401
        assert sleeps == []
        assert len(transport.calls) == 1


class TestShowdoc:
    def test_send(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['showdoc']
        result = Showdoc(token='k').send(message, title='提醒')

        assert result.ok
        assert patched_transport.requests[0]['url'] == (
            'https://push.showdoc.com.cn/server/api/push/k'
        )
        assert body_of(patched_transport) == {'title': '提醒', 'content': message}

    def test_default_title(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['showdoc']
        Showdoc(token='k').send(message)

        assert body_of(patched_transport) == {'title': '新消息', 'content': message}


class TestTelegram:
    def test_send(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['telegram']
        result = Telegram(token='k', chat_id='c').send(message)

        assert result.ok
        assert patched_transport.requests[0]['url'] == (
            'https://api.telegram.org/botk/sendMessage'
        )
        assert body_of(patched_transport) == {'chat_id': 'c', 'text': message}

    def test_custom_base_url(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['telegram']
        Telegram(token='k', chat_id='c', base_url='https://tg.example.com').send(
            message
        )

        assert (
            patched_transport.requests[0]['url']
            == 'https://tg.example.com/botk/sendMessage'
        )

    def test_wrong_credential_name_rejected(self):
        with pytest.raises(TypeError):
            Telegram(token='k', chatid='c')


class TestWebhook:
    def test_send(self, patched_transport, message):
        result = Webhook(base_url=HOOK).send(message)

        assert result.ok
        request = patched_transport.requests[0]
        assert request['method'] == 'POST'
        assert request['url'] == HOOK
        assert request['headers']['content-type'] == 'application/json'
        assert body_of(patched_transport) == {'text': message}

    def test_send_with_title(self, patched_transport, message):
        Webhook(base_url=HOOK).send(message, title='提醒')

        assert body_of(patched_transport) == {'title': '提醒', 'text': message}

    def test_trailing_slash_kept(self, patched_transport, message):
        Webhook(base_url=f'{HOOK}/').send(message)

        assert patched_transport.requests[0]['url'] == f'{HOOK}/'

    def test_base_url_required(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            Webhook()

        assert 'base_url' in str(excinfo.value)

    def test_params(self, patched_transport, message):
        Webhook(
            base_url=HOOK,
            params={'token': 'k', 'title': '{title}', 'content': '{message}'},
        ).send(message, title='提醒')

        assert body_of(patched_transport) == {
            'token': 'k',
            'title': '提醒',
            'content': message,
        }

    @pytest.mark.parametrize(
        'params',
        [{'token': 'k'}, {'title': '{title}'}, 'token=k', ['{message}'], {}],
    )
    def test_invalid_params(self, params):
        with pytest.raises(ProviderConfigError) as excinfo:
            Webhook(base_url=HOOK, params=params)

        assert 'params' in str(excinfo.value)
        assert 'token=k' not in str(excinfo.value)

    def test_params_with_non_string_values(self, patched_transport, message):
        Webhook(
            base_url=HOOK, params={'text': '{message}', 'count': 3, 'flag': True}
        ).send(message)

        body = body_of(patched_transport)
        assert body['count'] == 3
        assert body['flag'] is True

    def test_other_braces_kept(self, patched_transport):
        Webhook(base_url=HOOK, params={'payload': '{"a": "{message}"}'}).send('你好')

        assert body_of(patched_transport)['payload'] == '{"a": "你好"}'

    def test_message_containing_title_placeholder(self, patched_transport):
        Webhook(base_url=HOOK).send('{title} in message', title='提醒')

        assert body_of(patched_transport)['text'] == '{title} in message'

    def test_empty_values_omitted(self, patched_transport, message):
        Webhook(
            base_url=HOOK, params={'token': 'k', 'note': '', 'text': '{message}'}
        ).send(message)

        assert body_of(patched_transport) == {'token': 'k', 'text': message}

    def test_authorization_header(self, patched_transport, message):
        Webhook(base_url=HOOK, headers={'Authorization': 'Bearer k'}).send(message)

        request = patched_transport.requests[0]
        assert request['headers']['Authorization'] == 'Bearer k'
        assert request['headers']['user-agent'].startswith('ipush/')

    def test_any_2xx_is_success(self, patched_transport, message):
        patched_transport.status_code = 204
        patched_transport.content = b''

        result = Webhook(base_url=HOOK).send(message)

        assert result.ok
        assert result.data is None

    def test_json_response_kept(self, patched_transport, message):
        patched_transport.content = b'{"code": 0}'

        result = Webhook(base_url=HOOK).send(message)

        assert result.ok
        assert result.data == {'code': 0}

    def test_non_2xx_is_failure(self, patched_transport, message):
        patched_transport.status_code = 500

        result = Webhook(base_url=HOOK).send(message)

        assert not result.ok
        assert result.status_code == 500

    def test_unsupported_format(self, patched_transport, message):
        with pytest.raises(UnsupportedFormatError):
            Webhook(base_url=HOOK).send(message, format='markdown')

        assert patched_transport.requests == []

    def test_message_b64_placeholder(self, patched_transport):
        result = Webhook(base_url=HOOK, params={'data': '{message_b64}'}).send(
            'iPush test'
        )

        assert result.ok
        assert body_of(patched_transport) == {'data': 'aVB1c2ggdGVzdA=='}

    def test_message_b64_placeholder_chinese(self, patched_transport):
        Webhook(base_url=HOOK, params={'data': '{message_b64}'}).send('你好')

        assert body_of(patched_transport) == {'data': '5L2g5aW9'}

    def test_message_b64_counts_as_message_reference(self, patched_transport, message):
        notify = Webhook(base_url=HOOK, params={'data': '{message_b64}'})

        assert notify.send(message).ok

    def test_title_b64_not_supported(self, patched_transport, message):
        Webhook(
            base_url=HOOK, params={'text': '{message}', 'title': '{title_b64}'}
        ).send(message, title='提醒')

        body = body_of(patched_transport)
        assert body['text'] == message
        assert body['title'] == '{title_b64}'

    def test_message_and_b64_together(self, patched_transport):
        Webhook(
            base_url=HOOK, params={'text': '{message}', 'data': '{message_b64}'}
        ).send('iPush test')

        assert body_of(patched_transport) == {
            'text': 'iPush test',
            'data': 'aVB1c2ggdGVzdA==',
        }

    def test_placeholder_in_message_not_replaced(self, patched_transport):
        Webhook(base_url=HOOK, params={'text': '{message}'}).send('{message_b64}')

        assert body_of(patched_transport) == {'text': '{message_b64}'}


class TestWebhookForm:
    def test_send(self, patched_transport, message):
        result = WebhookForm(base_url=HOOK).send(message, title='提醒')

        assert result.ok
        request = patched_transport.requests[0]
        assert request['method'] == 'POST'
        assert request['url'] == HOOK
        assert request['headers']['content-type'] == 'application/x-www-form-urlencoded'
        fields = parse_qs(request['data'].decode('utf-8'))
        assert fields == {'title': ['提醒'], 'text': [message]}

    def test_custom_params(self, patched_transport, message):
        WebhookForm(base_url=HOOK, params={'token': 'k', 'text': '{message}'}).send(
            message
        )

        fields = parse_qs(patched_transport.requests[0]['data'].decode('utf-8'))
        assert fields == {'token': ['k'], 'text': [message]}

    def test_empty_values_omitted(self, patched_transport, message):
        WebhookForm(
            base_url=HOOK, params={'token': 'k', 'note': '', 'text': '{message}'}
        ).send(message)

        fields = parse_qs(patched_transport.requests[0]['data'].decode('utf-8'))
        assert fields == {'token': ['k'], 'text': [message]}

    def test_base_url_required(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            WebhookForm(params={'text': '{message}'})

        assert 'base_url' in str(excinfo.value)

    def test_non_2xx_is_failure(self, patched_transport, message):
        patched_transport.status_code = 404

        result = WebhookForm(base_url=HOOK).send(message)

        assert not result.ok
        assert result.status_code == 404

    def test_message_b64_placeholder(self, patched_transport, message):
        WebhookForm(base_url=HOOK, params={'data': '{message_b64}'}).send(message)

        fields = parse_qs(patched_transport.requests[0]['data'].decode('utf-8'))
        assert fields == {'data': ['aVB1c2ggdGVzdA==']}


class TestWebhookGet:
    def test_send(self, patched_transport):
        result = WebhookGet(base_url=HOOK).send('你好')

        assert result.ok
        request = patched_transport.requests[0]
        assert request['method'] == 'GET'
        assert request['url'] == f'{HOOK}?text=%E4%BD%A0%E5%A5%BD'
        assert request['data'] is None

    def test_send_with_title(self, patched_transport, message):
        WebhookGet(base_url=HOOK).send(message, title='提醒')

        assert patched_transport.requests[0]['url'] == (
            f'{HOOK}?title=%E6%8F%90%E9%86%92&text={quote_plus(message)}'
        )

    def test_appends_to_existing_query(self, patched_transport, message):
        WebhookGet(base_url=f'{HOOK}?key=k').send(message)

        assert patched_transport.requests[0]['url'] == (
            f'{HOOK}?key=k&text={quote_plus(message)}'
        )

    def test_no_body_and_no_content_type(self, patched_transport, message):
        WebhookGet(base_url=HOOK).send(message)

        request = patched_transport.requests[0]
        assert request['data'] is None
        assert 'content-type' not in request['headers']

    def test_custom_params(self, patched_transport, message):
        WebhookGet(base_url=HOOK, params={'token': 'k', 'text': '{message}'}).send(
            message
        )

        url = patched_transport.requests[0]['url']
        assert parse_qs(urlsplit(url).query) == {'token': ['k'], 'text': [message]}

    def test_non_string_value_as_text(self, patched_transport, message):
        WebhookGet(base_url=HOOK, params={'text': '{message}', 'count': 3}).send(
            message
        )

        url = patched_transport.requests[0]['url']
        assert parse_qs(urlsplit(url).query) == {'text': [message], 'count': ['3']}

    def test_empty_values_omitted(self, patched_transport, message):
        WebhookGet(
            base_url=HOOK, params={'token': 'k', 'note': '', 'text': '{message}'}
        ).send(message)

        url = patched_transport.requests[0]['url']
        assert parse_qs(urlsplit(url).query) == {'token': ['k'], 'text': [message]}

    def test_base_url_required(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            WebhookGet(params={'text': '{message}'})

        assert 'base_url' in str(excinfo.value)

    def test_non_2xx_is_failure(self, patched_transport, message):
        patched_transport.status_code = 403

        result = WebhookGet(base_url=HOOK).send(message)

        assert not result.ok
        assert result.status_code == 403

    def test_message_b64_placeholder(self, patched_transport, message):
        WebhookGet(base_url=HOOK, params={'data': '{message_b64}'}).send(message)

        url = patched_transport.requests[0]['url']
        assert parse_qs(urlsplit(url).query) == {'data': ['aVB1c2ggdGVzdA==']}


class TestWeCom:
    def test_text(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['wecom']
        result = WeCom(token='k').send(message)

        assert result.ok
        assert patched_transport.requests[0]['url'] == (
            'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=k'
        )
        assert body_of(patched_transport) == {
            'msgtype': 'text',
            'text': {'content': message},
        }

    def test_markdown(self, patched_transport, markdown_message):
        patched_transport.content = SUCCESS_RESPONSES['wecom']
        WeCom(token='k').send(markdown_message, format='markdown')

        assert body_of(patched_transport) == {
            'msgtype': 'markdown',
            'markdown': {'content': markdown_message},
        }


class TestWxPusher:
    @pytest.fixture
    def accepted(self, patched_transport):
        patched_transport.content = (
            b'{"code": 1000, "msg": "ok", '
            b'"data": [{"uid": "UID_1", "code": 1000, "messageContentId": 1}]}'
        )
        return patched_transport

    def test_send(self, accepted, message):
        result = WxPusher(app_token='k', uids='UID_1').send(message)

        assert result.ok
        assert accepted.requests[0]['url'] == (
            'https://wxpusher.zjiecode.com/api/send/message'
        )
        assert body_of(accepted) == {
            'appToken': 'k',
            'verifyPayType': 0,
            'uids': ['UID_1'],
            'content': message,
            'contentType': 1,
        }

    def test_custom_base_url(self, accepted, message):
        notify = WxPusher(
            app_token='k', uids='UID_1', base_url='https://push.example.com'
        )

        assert notify.send(message).ok
        assert (
            accepted.requests[0]['url'] == 'https://push.example.com/api/send/message'
        )

    def test_trailing_slash_in_base_url(self, accepted, message):
        notify = WxPusher(
            app_token='k', uids='UID_1', base_url='https://push.example.com/'
        )
        notify.send(message)

        assert (
            accepted.requests[0]['url'] == 'https://push.example.com/api/send/message'
        )

    def test_recipient_required(self):
        with pytest.raises(ProviderConfigError) as excinfo:
            WxPusher(app_token='k')

        assert 'topic_ids' in str(excinfo.value)
        assert 'uids' in str(excinfo.value)

    @pytest.mark.parametrize('topic_ids', ['123, 456', [123, 456], ('123', 456)])
    def test_topic_ids_normalized(self, accepted, message, topic_ids):
        WxPusher(app_token='k', topic_ids=topic_ids).send(message)

        body = body_of(accepted)
        assert body['topicIds'] == [123, 456]
        assert 'uids' not in body

    @pytest.mark.parametrize('uids', ['UID_1, UID_2', ['UID_1', ' UID_2 ']])
    def test_uids_normalized(self, accepted, message, uids):
        WxPusher(app_token='k', uids=uids).send(message)

        body = body_of(accepted)
        assert body['uids'] == ['UID_1', 'UID_2']
        assert 'topicIds' not in body

    def test_topic_ids_and_uids(self, accepted, message):
        WxPusher(app_token='k', topic_ids=123, uids='UID_1').send(message)

        body = body_of(accepted)
        assert body['topicIds'] == [123]
        assert body['uids'] == ['UID_1']

    @pytest.mark.parametrize('topic_ids', ['abc', '12a', '1.5'])
    def test_topic_ids_must_be_int(self, topic_ids):
        with pytest.raises(ProviderConfigError) as excinfo:
            WxPusher(app_token='k', topic_ids=topic_ids)

        assert topic_ids not in str(excinfo.value)
        assert 'topic_ids' in str(excinfo.value)

    @pytest.mark.parametrize(
        'fmt, content_type', [('text', 1), ('html', 2), ('markdown', 3)]
    )
    def test_content_type(self, accepted, message, fmt, content_type):
        WxPusher(app_token='k', uids='UID_1').send(message, format=fmt)

        body = body_of(accepted)
        assert body['contentType'] == content_type
        assert body['content'] == message

    def test_html_sends_body_only(self, accepted):
        WxPusher(app_token='k', uids='UID_1').send('<b>你好</b>', format='html')

        body = body_of(accepted)
        assert body['contentType'] == 2
        assert body['content'] == '<b>你好</b>'

    def test_default_is_plain_text(self, accepted, message):
        WxPusher(app_token='k', uids='UID_1').send(message)

        assert body_of(accepted)['contentType'] == 1

    def test_unsupported_format(self, patched_transport, message):
        with pytest.raises(UnsupportedFormatError):
            WxPusher(app_token='k', uids='UID_1').send(message, format='json')

        assert patched_transport.requests == []

    def test_title_as_summary(self, accepted, message):
        WxPusher(app_token='k', uids='UID_1').send(message, title='提醒')

        assert body_of(accepted)['summary'] == '提醒'

    def test_no_title(self, accepted, message):
        WxPusher(app_token='k', uids='UID_1').send(message)

        assert 'summary' not in body_of(accepted)

    def test_title_truncated(self, accepted, message):
        WxPusher(app_token='k', uids='UID_1').send(message, title='标' * 120)

        assert body_of(accepted)['summary'] == '标' * 100

    def test_title_at_limit_kept(self, accepted, message):
        WxPusher(app_token='k', uids='UID_1').send(message, title='标' * 100)

        assert body_of(accepted)['summary'] == '标' * 100

    def test_options_omitted(self, accepted, message):
        WxPusher(app_token='k', uids='UID_1').send(message)

        body = body_of(accepted)
        assert body['verifyPayType'] == 0
        assert set(body) == {
            'appToken',
            'verifyPayType',
            'uids',
            'content',
            'contentType',
        }

    def test_url_option(self, accepted, message):
        WxPusher(app_token='k', uids='UID_1').send(
            message, url='https://example.com/detail'
        )

        assert body_of(accepted)['url'] == 'https://example.com/detail'

    @pytest.mark.parametrize('verify_pay_type', [1, 2])
    def test_verify_pay_type(self, accepted, message, verify_pay_type):
        WxPusher(app_token='k', uids='UID_1').send(
            message, verify_pay_type=verify_pay_type
        )

        assert body_of(accepted)['verifyPayType'] == verify_pay_type

    @pytest.mark.parametrize('verify_pay_type', [5, -1, '1'])
    def test_verify_pay_type_out_of_range(
        self, patched_transport, message, verify_pay_type
    ):
        with pytest.raises(ValueError):
            WxPusher(app_token='k', uids='UID_1').send(
                message, verify_pay_type=verify_pay_type
            )

        assert patched_transport.requests == []

    def test_all_targets_accepted(self, patched_transport, message):
        patched_transport.content = (
            b'{"code": 1000, "data": [{"code": 1000}, {"code": 1000}]}'
        )

        assert WxPusher(app_token='k', uids='UID_1, UID_2').send(message)

    def test_target_rejected(self, patched_transport, message):
        patched_transport.content = (
            b'{"code": 1000, "data": [{"code": 1000}, {"code": 1001}]}'
        )

        result = WxPusher(app_token='k', uids='UID_1').send(message)

        assert not result.ok
        assert result.data['data'][1]['code'] == 1001

    def test_request_rejected(self, patched_transport, message):
        patched_transport.content = b'{"code": 1001, "msg": "content too long"}'

        result = WxPusher(app_token='k', uids='UID_1').send(message)

        assert not result.ok
        assert result.data['msg'] == 'content too long'

    def test_response_without_targets(self, patched_transport, message):
        patched_transport.content = b'{"code": 1000}'

        assert WxPusher(app_token='k', uids='UID_1').send(message)

    def test_target_details_kept(self, accepted, message):
        result = WxPusher(app_token='k', uids='UID_1').send(message)

        assert result.data['data'][0]['messageContentId'] == 1

    def test_response_not_json_object(self, patched_transport, message):
        patched_transport.content = b'ok'

        assert not WxPusher(app_token='k', uids='UID_1').send(message)

    def test_http_error(self, patched_transport, message):
        patched_transport.status_code = 401

        result = WxPusher(app_token='k', uids='UID_1').send(message)

        assert not result.ok
        assert result.status_code == 401

    def test_token_not_in_url_or_headers(self, accepted, message):
        WxPusher(app_token='secret-token', uids='UID_1').send(message)

        request = accepted.requests[0]
        assert 'secret-token' not in request['url']
        assert 'secret-token' not in str(request['headers'])


class TestWxPusherSpt:
    @pytest.fixture
    def accepted(self, patched_transport):
        patched_transport.content = (
            b'{"code": 1000, "msg": "ok", '
            b'"data": [{"code": 1000, "messageContentId": 1}]}'
        )
        return patched_transport

    def test_send(self, accepted, message):
        result = WxPusherSpt(spt='k').send(message)

        assert result.ok
        assert accepted.requests[0]['url'] == (
            'https://wxpusher.zjiecode.com/api/send/message/simple-push'
        )
        assert body_of(accepted) == {'spt': 'k', 'content': message, 'contentType': 1}

    def test_custom_base_url(self, accepted, message):
        WxPusherSpt(spt='k', base_url='https://push.example.com').send(message)

        assert (
            accepted.requests[0]['url']
            == 'https://push.example.com/api/send/message/simple-push'
        )

    @pytest.mark.parametrize('spt_list', ['SPT_a, SPT_b', ['SPT_a', 'SPT_b']])
    def test_spt_list(self, accepted, message, spt_list):
        WxPusherSpt(spt='k', spt_list=spt_list).send(message)

        body = body_of(accepted)
        assert body['spt'] == 'k'
        assert body['sptList'] == ['SPT_a', 'SPT_b']

    @pytest.mark.parametrize('spt_list', ['k, SPT_a', ['k', 'SPT_a', 'SPT_a']])
    def test_spt_list_deduplicated(self, accepted, message, spt_list):
        WxPusherSpt(spt='k', spt_list=spt_list).send(message)

        assert body_of(accepted)['sptList'] == ['SPT_a']

    @pytest.mark.parametrize('spt_list', [None, '', 'k'])
    def test_spt_list_omitted(self, accepted, message, spt_list):
        WxPusherSpt(spt='k', spt_list=spt_list).send(message)

        assert 'sptList' not in body_of(accepted)

    def test_spt_list_limit_allowed(self):
        tokens = [f'SPT_{i}' for i in range(9)]
        notify = WxPusherSpt(spt='k', spt_list=tokens)

        assert notify.spt_list == tokens

    def test_spt_list_limit_exceeded(self):
        tokens = [f'SPT_{i}' for i in range(10)]
        with pytest.raises(ProviderConfigError) as excinfo:
            WxPusherSpt(spt='k', spt_list=tokens)

        assert '10' in str(excinfo.value)
        assert 'SPT_0' not in str(excinfo.value)

    def test_duplicates_do_not_count_toward_limit(self):
        tokens = ['k', 'SPT_a'] * 10
        notify = WxPusherSpt(spt='k', spt_list=tokens)

        assert notify.spt_list == ['SPT_a']

    @pytest.mark.parametrize(
        'fmt, content_type', [('text', 1), ('html', 2), ('markdown', 3)]
    )
    def test_content_type(self, accepted, message, fmt, content_type):
        WxPusherSpt(spt='k').send(message, format=fmt)

        assert body_of(accepted)['contentType'] == content_type

    def test_title_as_summary(self, accepted, message):
        WxPusherSpt(spt='k').send(message, title='提醒')

        assert body_of(accepted)['summary'] == '提醒'

    def test_no_title(self, accepted, message):
        WxPusherSpt(spt='k').send(message)

        assert 'summary' not in body_of(accepted)

    def test_title_truncated(self, accepted, message):
        WxPusherSpt(spt='k').send(message, title='标' * 120)

        assert body_of(accepted)['summary'] == '标' * 100

    def test_unsupported_format(self, patched_transport, message):
        with pytest.raises(UnsupportedFormatError):
            WxPusherSpt(spt='k').send(message, format='json')

        assert patched_transport.requests == []

    def test_url_option(self, accepted, message):
        WxPusherSpt(spt='k').send(message, url='https://example.com/detail')

        assert body_of(accepted)['url'] == 'https://example.com/detail'

    def test_options_omitted(self, accepted, message):
        WxPusherSpt(spt='k').send(message)

        assert set(body_of(accepted)) == {'spt', 'content', 'contentType'}

    def test_verify_pay_type_not_declared(self, patched_transport, message):
        with pytest.raises(TypeError):
            WxPusherSpt(spt='k').send(message, verify_pay_type=1)

        assert patched_transport.requests == []

    def test_target_rejected(self, patched_transport, message):
        patched_transport.content = (
            b'{"code": 1000, "data": [{"code": 1000}, {"code": 1001}]}'
        )

        assert not WxPusherSpt(spt='k').send(message)

    def test_request_rejected(self, patched_transport, message):
        patched_transport.content = b'{"code": 1001, "msg": "invalid spt"}'

        result = WxPusherSpt(spt='k').send(message)

        assert not result.ok
        assert result.data['msg'] == 'invalid spt'

    def test_response_not_json_object(self, patched_transport, message):
        patched_transport.content = b'ok'

        assert not WxPusherSpt(spt='k').send(message)

    def test_token_not_in_url_or_headers(self, accepted, message):
        WxPusherSpt(spt='secret-token').send(message)

        request = accepted.requests[0]
        assert 'secret-token' not in request['url']
        assert 'secret-token' not in str(request['headers'])


class TestXizhi:
    def test_send_with_title(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['xizhi']
        result = Xizhi(token='k').send(message, title='提醒')

        assert result.ok
        assert patched_transport.requests[0]['url'] == 'https://xizhi.qqoq.net/k.send'
        assert body_of(patched_transport) == {'title': '提醒', 'content': message}

    def test_send_without_title(self, patched_transport, message):
        patched_transport.content = SUCCESS_RESPONSES['xizhi']
        Xizhi(token='k').send(message)

        assert body_of(patched_transport) == {'title': message, 'content': ''}
