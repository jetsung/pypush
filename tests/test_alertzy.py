import os

import pytest

from ipush import Alertzy

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    return os.environ.get('ALERTZY_TOKEN')


@pytest.mark.skipif(
    not os.environ.get('ALERTZY_TOKEN'), reason='Alertzy Token not provided'
)
def test_alertzy(access_token, message):
    notify = Alertzy(token=access_token)
    res = notify.send(message)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('ALERTZY_TOKEN'), reason='Alertzy Token not provided'
)
def test_alertzy_title(access_token, message, title):
    notify = Alertzy(token=access_token)
    res = notify.send(message, title=title)
    assert res.ok
