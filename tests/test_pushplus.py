import os

import pytest

from ipush import PushPlus

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    return os.environ.get('PUSHPLUS_TOKEN')


@pytest.mark.skipif(
    not os.environ.get('PUSHPLUS_TOKEN'), reason='PushPlus Token not provided'
)
def test_pushplus(access_token, message):
    notify = PushPlus(token=access_token)
    res = notify.send(message)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('PUSHPLUS_TOKEN'), reason='PushPlus Token not provided'
)
def test_pushplus_title(access_token, message, title):
    notify = PushPlus(token=access_token)
    res = notify.send(message, title=title)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('PUSHPLUS_TOKEN'), reason='PushPlus Token not provided'
)
def test_pushplus_markdown(access_token, markdown_message, title):
    notify = PushPlus(token=access_token)
    res = notify.send(markdown_message, title=title, format='markdown')
    assert res.ok
