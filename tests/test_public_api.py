import inspect
from types import ModuleType

import ipush


class TestPublicApi:
    def test_all_matches_module(self):
        for name in ipush.__all__:
            assert hasattr(ipush, name), f'__all__ 中的 {name} 未导出'
        exported = {
            name
            for name in dir(ipush)
            if not isinstance(getattr(ipush, name), ModuleType)
            and (not name.startswith('__') or name == '__version__')
        }
        assert exported == set(ipush.__all__)

    def test_platform_classes_exported(self):
        for name in [
            'Alertzy',
            'Bark',
            'Chanify',
            'Dingtalk',
            'Email',
            'Feishu',
            'Juhe',
            'Lark',
            'Matrix',
            'Notify',
            'Ntfy',
            'PushMe',
            'PushPlus',
            'SCMax',
            'Showdoc',
            'Telegram',
            'Webhook',
            'WebhookForm',
            'WebhookGet',
            'WeCom',
            'WxPusher',
            'WxPusherSpt',
            'Xizhi',
        ]:
            assert name in ipush.__all__

    def test_factories_and_results_exported(self):
        for name in [
            'Provider',
            'Credential',
            'Option',
            'PushResult',
            'Pusher',
            'push',
            'register_provider',
            'get_provider',
            'list_providers',
            'PushError',
            'ProviderConfigError',
            'UnsupportedFormatError',
            'UnknownProviderError',
            '__version__',
        ]:
            assert name in ipush.__all__

    def test_legacy_methods_removed(self):
        legacy = (
            'seturl',
            'setmsgtype',
            'settype',
            'setdoctype',
            'settemplate',
            '_signature',
            '_geturl',
        )
        for name in [
            'Alertzy',
            'Bark',
            'Chanify',
            'Dingtalk',
            'Email',
            'Feishu',
            'Juhe',
            'Lark',
            'Matrix',
            'Notify',
            'Ntfy',
            'PushMe',
            'PushPlus',
            'SCMax',
            'Showdoc',
            'Telegram',
            'Webhook',
            'WebhookForm',
            'WebhookGet',
            'WeCom',
            'WxPusher',
            'WxPusherSpt',
            'Xizhi',
        ]:
            cls = getattr(ipush, name)
            for method in legacy:
                assert not hasattr(cls, method), f'{name} 仍存在旧接口方法 {method}'

    def test_send_signature_uniform(self):
        expected = {'self', 'message', 'title', 'format', 'options'}
        for name in [
            'Alertzy',
            'Bark',
            'Chanify',
            'Dingtalk',
            'Email',
            'Feishu',
            'Juhe',
            'Lark',
            'Matrix',
            'Notify',
            'Ntfy',
            'PushMe',
            'PushPlus',
            'SCMax',
            'Showdoc',
            'Telegram',
            'Webhook',
            'WebhookForm',
            'WebhookGet',
            'WeCom',
            'WxPusher',
            'WxPusherSpt',
            'Xizhi',
        ]:
            cls = getattr(ipush, name)
            params = set(inspect.signature(cls.send).parameters)
            assert params == expected, f'{name}.send 签名不一致: {params}'
