import os

import pytest

from ipush import Chanify

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    token = os.environ.get('CHANIFY_TOKEN')
    # 自建服务使用单独的 key, 未提供时回退到官方 token
    custom_token = os.environ.get('CHANIFY_CUSTOM_TOKEN') or token
    custom_url = os.environ.get('CHANIFY_CUSTOM_URL')
    return token, custom_token, custom_url


@pytest.mark.skipif(
    not os.environ.get('CHANIFY_TOKEN'), reason='Chanify Token not provided'
)
def test_chanify(access_token, message):
    token = access_token[0]
    notify = Chanify(token=token)
    res = notify.send(message)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('CHANIFY_CUSTOM_URL'),
    reason='Chanify Token not provided',
)
def test_chanify_custom_url(access_token, custom_message):
    _, custom_token, custom_url = access_token
    notify = Chanify(token=custom_token, base_url=custom_url)
    res = notify.send(custom_message)
    assert res.ok
