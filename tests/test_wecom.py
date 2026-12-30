import os

import pytest

from ipush import WeCom

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    return os.environ.get('WECOM_TOKEN')


@pytest.mark.skipif(
    not os.environ.get('WECOM_TOKEN'), reason='WeCom Token not provided'
)
def test_wecom(access_token, message):
    notify = WeCom(token=access_token)
    res = notify.send(message)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('WECOM_TOKEN'), reason='WeCom Token not provided'
)
def test_wecom_markdown(access_token, markdown_message):
    notify = WeCom(token=access_token)
    res = notify.send(markdown_message, format='markdown')
    assert res.ok
