import os

import pytest

from ipush import Feishu

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    return os.environ.get('FEISHU_TOKEN'), os.environ.get('FEISHU_SECRET')


@pytest.mark.skipif(
    not os.environ.get('FEISHU_TOKEN'), reason='Feishu Token not provided'
)
def test_feishu(access_token, message):
    token, secret = access_token
    notify = Feishu(token=token, secret=secret)
    res = notify.send(message)
    assert res.ok
