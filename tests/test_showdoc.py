import os

import pytest

from ipush import Showdoc

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    return os.environ.get('SHOWDOC_TOKEN')


@pytest.mark.skipif(
    not os.environ.get('SHOWDOC_TOKEN'), reason='Showdoc Token not provided'
)
def test_showdoc(access_token, unique_message):
    notify = Showdoc(token=access_token)
    res = notify.send(unique_message)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('SHOWDOC_TOKEN'), reason='Showdoc Token not provided'
)
def test_showdoc_title(access_token, unique_message, title):
    notify = Showdoc(token=access_token)
    res = notify.send(unique_message, title=title)
    assert res.ok
