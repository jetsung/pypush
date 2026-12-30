import json

import pytest

import ipush._registry as registry
from ipush._provider import Credential
from ipush._provider import Option
from ipush._provider import Provider
from ipush._registry import get_provider
from ipush._registry import list_providers
from ipush._registry import push
from ipush._registry import Pusher
from ipush._registry import register_provider
from ipush.errors import ProviderConfigError
from ipush.errors import UnknownProviderError
from ipush.errors import UnsupportedFormatError


class RegProvider(Provider):
    name = 'regprov'
    base_url = 'https://api.example.com'
    path = '/send'
    credentials = (Credential('token'), Credential('service_id'))
    formats = ('text', 'markdown')
    supports_title = True
    default_title = '新消息'

    def build_body(self, message, title, format, options):
        return {'title': title, 'text': message}


class AnotherProvider(Provider):
    name = 'anotherprov'
    base_url = 'https://api.example.com'
    path = '/send'

    def build_body(self, message, title, format, options):
        return {'text': message}


class ThirdPartyProvider(Provider):
    name = 'thirdparty'
    base_url = 'https://third.example.com'
    path = '/send'

    def build_body(self, message, title, format, options):
        return {'text': message}


class FakeEntryPoint:
    def __init__(self, name, target=None, error=None):
        self.name = name
        self._target = target
        self._error = error

    def load(self):
        if self._error is not None:
            raise self._error
        return self._target


class FakeEntryPoints:
    def __init__(self, eps=()):
        self._eps = list(eps)
        self.scanned = False

    def select(self, group=None):
        self.scanned = True
        return list(self._eps)


@pytest.fixture
def clean_registry():
    """在每个用例前后保存并还原注册表，避免污染内置平台注册。"""
    saved = dict(registry._registry)
    saved_flag = registry._loaded_entry_points
    registry._loaded_entry_points = False  # 让本用例的 entry point 假对象生效
    yield registry
    registry._registry.clear()
    registry._registry.update(saved)
    registry._loaded_entry_points = saved_flag


@pytest.fixture
def clean_registry_with_builtin(clean_registry):
    registry._registry['regprov'] = RegProvider
    registry._registry['anotherprov'] = AnotherProvider
    registry._loaded_entry_points = True  # 屏蔽真实环境的 entry point 扫描
    return registry


class TestPusher:
    def test_create_by_name(self, clean_registry_with_builtin):
        notify = Pusher('regprov', token='t', service_id='s')
        assert isinstance(notify, RegProvider)
        assert notify.token == 't'

    def test_config_from_dict(self, clean_registry_with_builtin):
        config = {'token': 't', 'service_id': 's'}
        notify = Pusher('regprov', **config)
        assert notify.token == 't'

    def test_config_validation_matches_direct_instantiation(
        self, clean_registry_with_builtin
    ):
        with pytest.raises(ProviderConfigError) as factory_error:
            Pusher('regprov', token='t')
        with pytest.raises(ProviderConfigError) as direct_error:
            RegProvider(token='t')
        assert str(factory_error.value) == str(direct_error.value)

    def test_unknown_name_raises_with_available_names(
        self, clean_registry_with_builtin
    ):
        with pytest.raises(UnknownProviderError) as excinfo:
            Pusher('nonexistent')
        assert 'regprov' in str(excinfo.value)


class TestNameNormalization:
    def test_case_insensitive_lookup(self, clean_registry_with_builtin):
        assert get_provider('RegProv') is RegProvider

    def test_hyphen_underscore_equivalent(self, clean_registry):
        register_provider('my-push', ThirdPartyProvider)
        assert get_provider('my_push') is ThirdPartyProvider

    def test_register_name_normalized(self, clean_registry):
        register_provider('MY_PUSH', ThirdPartyProvider)
        assert get_provider('my-push') is ThirdPartyProvider


class TestExplicitRegistration:
    def test_decorator_form(self, clean_registry):
        @register_provider('acme')
        class Acme(Provider):
            name = 'acme'
            base_url = 'https://acme.example.com'
            path = '/send'

            def build_body(self, message, title, format, options):
                return {'text': message}

        assert get_provider('acme') is Acme

    def test_function_form(self, clean_registry):
        register_provider('acme', ThirdPartyProvider)
        assert get_provider('acme') is ThirdPartyProvider

    def test_register_non_provider_class_rejected(self, clean_registry):
        with pytest.raises(TypeError):
            register_provider('acme', dict)
        with pytest.raises(UnknownProviderError):
            get_provider('acme')

    def test_duplicate_registration_rejected(self, clean_registry_with_builtin):
        with pytest.raises(ValueError):
            register_provider('regprov', AnotherProvider)
        assert get_provider('regprov') is RegProvider

    def test_override_replaces_existing(self, clean_registry_with_builtin):
        register_provider('regprov', AnotherProvider, override=True)
        assert get_provider('regprov') is AnotherProvider


class TestListProviders:
    def test_includes_registered_and_sorted(self, clean_registry_with_builtin):
        register_provider('zeta', ThirdPartyProvider)
        names = list_providers()
        assert names == sorted(names)
        assert 'regprov' in names
        assert 'anotherprov' in names
        assert 'zeta' in names

    def test_includes_third_party(self, clean_registry_with_builtin):
        register_provider('acme', ThirdPartyProvider)
        assert 'acme' in list_providers()


class TestPush:
    def test_config_and_send_params_mixed(
        self, clean_registry_with_builtin, patched_transport
    ):
        result = push('regprov', '你好', token='t', service_id='s', title='提醒')

        assert result.ok
        assert patched_transport.requests[0]['url'] == 'https://api.example.com/send'
        body = json.loads(patched_transport.requests[0]['data'])
        assert body['title'] == '提醒'
        assert body['text'] == '你好'

    def test_provider_specific_option_passed_through(
        self, clean_registry, patched_transport
    ):
        class Optioned(Provider):
            name = 'optioned-reg'
            base_url = 'https://api.example.com'
            path = '/send'
            credentials = (Credential('token'),)
            options = (Option('level', default='low'),)

            def build_body(self, message, title, format, options):
                return {'text': message, 'level': options['level']}

        register_provider('optioned-reg', Optioned)
        result = push('optioned-reg', '你好', token='t', level='high')

        assert result.ok
        body = json.loads(patched_transport.requests[0]['data'])
        assert body['level'] == 'high'

    def test_invalid_send_param_rejected_without_request(
        self, clean_registry_with_builtin, patched_transport
    ):
        with pytest.raises(UnsupportedFormatError):
            push('regprov', '你好', token='t', service_id='s', format='json')
        assert patched_transport.requests == []

    def test_unknown_option_rejected_without_request(
        self, clean_registry_with_builtin, patched_transport
    ):
        with pytest.raises(TypeError):
            push('regprov', '你好', token='t', service_id='s', sound='bell')
        assert patched_transport.requests == []


class TestEntryPoints:
    def _patch_entry_points(self, monkeypatch, eps):
        fake = FakeEntryPoints(eps)
        monkeypatch.setattr(registry, 'entry_points', lambda: fake)
        return fake

    def test_scanned_only_on_first_lookup(self, clean_registry, monkeypatch):
        fake = self._patch_entry_points(monkeypatch, [])
        assert fake.scanned is False  # 仅导入 ipush 不触发扫描

        list_providers()
        assert fake.scanned is True

        fake.scanned = False
        list_providers()
        assert fake.scanned is False  # 只扫描一次

    def test_entry_point_provider_discovered(self, clean_registry, monkeypatch):
        self._patch_entry_points(
            monkeypatch, [FakeEntryPoint('acme', ThirdPartyProvider)]
        )
        assert get_provider('acme') is ThirdPartyProvider
        notify = Pusher('acme')
        assert isinstance(notify, ThirdPartyProvider)

    def test_load_failure_warns_and_skips(self, clean_registry, monkeypatch):
        self._patch_entry_points(
            monkeypatch,
            [
                FakeEntryPoint('broken', error=ImportError('无法导入')),
                FakeEntryPoint('working', ThirdPartyProvider),
            ],
        )
        with pytest.warns(UserWarning):
            assert get_provider('working') is ThirdPartyProvider
        with pytest.raises(UnknownProviderError):
            get_provider('broken')

    def test_non_provider_class_warns_and_skips(self, clean_registry, monkeypatch):
        self._patch_entry_points(
            monkeypatch,
            [
                FakeEntryPoint('bogus', dict),
                FakeEntryPoint('working', ThirdPartyProvider),
            ],
        )
        with pytest.warns(UserWarning):
            assert get_provider('working') is ThirdPartyProvider
        with pytest.raises(UnknownProviderError):
            get_provider('bogus')

    def test_explicit_registration_wins(self, clean_registry, monkeypatch):
        register_provider('acme', ThirdPartyProvider)
        self._patch_entry_points(monkeypatch, [FakeEntryPoint('acme', AnotherProvider)])
        with pytest.warns(UserWarning):
            assert get_provider('acme') is ThirdPartyProvider

    def test_explicit_registration_after_discovery_conflicts(
        self, clean_registry, monkeypatch
    ):
        self._patch_entry_points(
            monkeypatch, [FakeEntryPoint('acme', ThirdPartyProvider)]
        )
        assert get_provider('acme') is ThirdPartyProvider
        with pytest.raises(ValueError):
            register_provider('acme', AnotherProvider)
        register_provider('acme', AnotherProvider, override=True)
        assert get_provider('acme') is AnotherProvider
