import os

import pytest

from ipush import Juhe

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    return os.environ.get('JUHE_TOKEN'), os.environ.get('JUHE_SERVICE_ID')


@pytest.mark.skipif(
    not os.environ.get('JUHE_TOKEN') or not os.environ.get('JUHE_SERVICE_ID'),
    reason='Juhe Token not provided',
)
def test_juhe(access_token, message):
    token, service_id = access_token
    notify = Juhe(token=token, service_id=service_id)
    res = notify.send(message)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('JUHE_TOKEN') or not os.environ.get('JUHE_SERVICE_ID'),
    reason='Juhe Token not provided',
)
def test_juhe_title(access_token, message, title):
    token, service_id = access_token
    notify = Juhe(token=token, service_id=service_id)
    res = notify.send(message, title=title)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('JUHE_TOKEN') or not os.environ.get('JUHE_SERVICE_ID'),
    reason='Juhe Token not provided',
)
def test_juhe_markdown(access_token, markdown_message, title):
    token, service_id = access_token
    notify = Juhe(token=token, service_id=service_id)
    res = notify.send(markdown_message, title=title, format='markdown')
    assert res.ok
