import json
import os

import pytest

from ipush import Webhook
from ipush import WebhookForm
from ipush import WebhookGet

pytestmark = pytest.mark.integration


def params_of(name):
    """参数映射在环境变量里是 JSON 文本; 未提供时返回 None, 使用默认字段。"""
    raw = os.environ.get(name)
    return json.loads(raw) if raw else None


@pytest.mark.skipif(
    not os.environ.get('WEBHOOK_URL'), reason='Webhook URL not provided'
)
def test_webhook():
    notify = Webhook(
        base_url=os.environ['WEBHOOK_URL'], params=params_of('WEBHOOK_PARAMS')
    )

    assert notify.send('iPush test', title='iPush').ok


@pytest.mark.skipif(
    not os.environ.get('WEBHOOK_FORM_URL'), reason='Webhook form URL not provided'
)
def test_webhook_form():
    notify = WebhookForm(
        base_url=os.environ['WEBHOOK_FORM_URL'],
        params=params_of('WEBHOOK_FORM_PARAMS'),
    )

    assert notify.send('iPush test', title='iPush').ok


@pytest.mark.skipif(
    not os.environ.get('WEBHOOK_GET_URL'), reason='Webhook GET URL not provided'
)
def test_webhook_get():
    notify = WebhookGet(base_url=os.environ['WEBHOOK_GET_URL'])

    assert notify.send('iPush test').ok
