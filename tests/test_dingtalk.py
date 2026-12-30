import os

import pytest

from ipush import Dingtalk

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    return os.environ.get('DINGTALK_TOKEN'), os.environ.get('DINGTALK_SECRET')


@pytest.mark.skipif(
    not os.environ.get('DINGTALK_TOKEN'), reason='Dingtalk Token not provided'
)
def test_dingtalk(access_token, message):
    token, secret = access_token
    notify = Dingtalk(token=token, secret=secret)
    res = notify.send(message)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('DINGTALK_TOKEN'), reason='Dingtalk Token not provided'
)
def test_dingtalk_markdown(access_token, markdown_message, title):
    token, secret = access_token
    notify = Dingtalk(token=token, secret=secret)
    res = notify.send(markdown_message, title=title, format='markdown')
    assert res.ok
