import pytest

from ipush.errors import ProviderConfigError
from ipush.errors import PushError
from ipush.errors import UnknownProviderError
from ipush.errors import UnsupportedFormatError


class TestErrors:
    def test_provider_config_error_is_push_error(self):
        with pytest.raises(PushError):
            raise ProviderConfigError('缺少必填凭据 token')

    def test_provider_config_error_is_value_error(self):
        with pytest.raises(ValueError):
            raise ProviderConfigError('缺少必填凭据 token')

    def test_unsupported_format_error_is_push_error(self):
        with pytest.raises(PushError):
            raise UnsupportedFormatError('不支持 markdown')

    def test_unsupported_format_error_is_value_error(self):
        with pytest.raises(ValueError):
            raise UnsupportedFormatError('不支持 markdown')

    def test_unknown_provider_error_is_push_error(self):
        with pytest.raises(PushError):
            raise UnknownProviderError('未注册的平台 nonexistent')

    def test_unknown_provider_error_is_lookup_error(self):
        with pytest.raises(LookupError):
            raise UnknownProviderError('未注册的平台 nonexistent')
