import pytest

from ipush.errors import PushError
from ipush.result import PushResult


class TestPushResult:
    def test_success_result_is_truthy(self):
        result = PushResult(
            ok=True, provider='bark', status_code=200, data={'code': 200}
        )
        assert result
        assert result.ok

    def test_failure_result_is_falsy(self):
        result = PushResult(ok=False, provider='bark', error='HTTP 404')
        assert not result

    def test_raise_for_error_on_failure(self):
        result = PushResult(ok=False, provider='bark', error='HTTP 404')
        with pytest.raises(PushError) as excinfo:
            result.raise_for_error()
        assert 'bark' in str(excinfo.value)
        assert 'HTTP 404' in str(excinfo.value)

    def test_raise_for_error_on_success_returns_self(self):
        result = PushResult(ok=True, provider='bark', status_code=200)
        assert result.raise_for_error() is result

    def test_repr_has_no_credentials_or_body(self):
        result = PushResult(
            ok=False, provider='bark', error='HTTP 401', exception=ValueError('x')
        )
        text = repr(result)
        assert 'exception' not in text
        assert 'response' not in text
        assert 'data' not in text
        assert 'bark' in text
