import os

import pytest

from ipush import Telegram

pytestmark = pytest.mark.integration


@pytest.fixture
def access_token():
    return (
        os.environ.get('TELEGRAM_TOKEN'),
        os.environ.get('TELEGRAM_CHAT_ID'),
        os.environ.get('TELEGRAM_CUSTOM_URL'),
    )


@pytest.mark.skipif(
    not os.environ.get('TELEGRAM_TOKEN') or not os.environ.get('TELEGRAM_CHAT_ID'),
    reason='Telegram Token not provided',
)
def test_telegram(access_token, message):
    token, chat_id, _ = access_token
    notify = Telegram(token=token, chat_id=chat_id)
    res = notify.send(message)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('TELEGRAM_TOKEN')
    or not os.environ.get('TELEGRAM_CHAT_ID')
    or not os.environ.get('TELEGRAM_CUSTOM_URL'),
    reason='Telegram Token not provided',
)
def test_telegram_custom_url(access_token, custom_message):
    token, chat_id, custom_url = access_token
    notify = Telegram(token=token, chat_id=chat_id, base_url=custom_url)
    res = notify.send(custom_message)
    assert res.ok
