import os

import pytest

from ipush import Lark

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    return os.environ.get('LARK_TOKEN'), os.environ.get('LARK_SECRET')


@pytest.mark.skipif(not os.environ.get('LARK_TOKEN'), reason='Lark Token not provided')
def test_lark(access_token, message):
    token, secret = access_token
    notify = Lark(token=token, secret=secret)
    res = notify.send(message)
    assert res.ok
