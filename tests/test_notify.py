import os

import pytest

from ipush import Notify

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    return os.environ.get('NOTIFY_TOKEN'), os.environ.get('NOTIFY_USER_ID')


@pytest.mark.skipif(
    not os.environ.get('NOTIFY_TOKEN') or not os.environ.get('NOTIFY_USER_ID'),
    reason='Notify Token not provided',
)
def test_notify(access_token, message):
    token, user_id = access_token
    notify = Notify(token=token, user_id=user_id)
    res = notify.send(message)
    assert res.ok
    assert res.data['notification_id']


@pytest.mark.skipif(
    not os.environ.get('NOTIFY_TOKEN') or not os.environ.get('NOTIFY_USER_ID'),
    reason='Notify Token not provided',
)
def test_notify_title(access_token, message, title):
    token, user_id = access_token
    notify = Notify(token=token, user_id=user_id)
    res = notify.send(message, title=title)
    assert res.ok
    assert res.data['notification_id']
