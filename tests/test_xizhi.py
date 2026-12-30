import os

import pytest

from ipush import Xizhi

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    return os.environ.get('XIZHI_TOKEN')


@pytest.mark.skipif(
    not os.environ.get('XIZHI_TOKEN'), reason='Xizhi Token not provided'
)
def test_xizhi(access_token, message):
    notify = Xizhi(token=access_token)
    res = notify.send(message)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('XIZHI_TOKEN'), reason='Xizhi Token not provided'
)
def test_xizhi_title(access_token, message, title):
    notify = Xizhi(token=access_token)
    res = notify.send(message, title=title)
    assert res.ok
