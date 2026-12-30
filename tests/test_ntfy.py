import os

import pytest

from ipush import Ntfy

pytestmark = pytest.mark.integration


@pytest.fixture
def access_topic():
    topic = os.environ.get('NTFY_TOPIC')
    token = os.environ.get('NTFY_TOKEN')
    # 自建服务器使用单独的主题与令牌, 未提供时回退到官方取值
    return {
        'topic': topic,
        'token': token,
        'custom_url': os.environ.get('NTFY_CUSTOM_URL'),
        'custom_topic': os.environ.get('NTFY_CUSTOM_TOPIC') or topic,
        'custom_token': os.environ.get('NTFY_CUSTOM_TOKEN') or token,
    }


@pytest.mark.skipif(not os.environ.get('NTFY_TOPIC'), reason='Ntfy Topic not provided')
def test_ntfy(access_topic, message):
    notify = Ntfy(topic=access_topic['topic'])
    res = notify.send(message)
    assert res.ok


@pytest.mark.skipif(not os.environ.get('NTFY_TOPIC'), reason='Ntfy Topic not provided')
def test_ntfy_markdown(access_topic, markdown_message):
    notify = Ntfy(topic=access_topic['topic'])
    res = notify.send(markdown_message, title='iPush', format='markdown')
    assert res.ok


@pytest.mark.skipif(not os.environ.get('NTFY_TOPIC'), reason='Ntfy Topic not provided')
def test_ntfy_priority_and_tags(access_topic, message):
    notify = Ntfy(topic=access_topic['topic'])
    res = notify.send(message, title='iPush', priority=4, tags='warning,ipush')
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('NTFY_CUSTOM_URL'), reason='Ntfy Custom URL not provided'
)
def test_ntfy_custom_url(access_topic, custom_message):
    notify = Ntfy(
        topic=access_topic['custom_topic'],
        token=access_topic['custom_token'],
        base_url=access_topic['custom_url'],
    )
    res = notify.send(custom_message)
    assert res.ok


@pytest.mark.skipif(
    not os.environ.get('NTFY_CUSTOM_URL'), reason='Ntfy Custom URL not provided'
)
def test_ntfy_custom_url_options(access_topic, markdown_message):
    notify = Ntfy(
        topic=access_topic['custom_topic'],
        token=access_topic['custom_token'],
        base_url=access_topic['custom_url'],
    )
    res = notify.send(markdown_message, format='markdown', priority=4, tags='ipush')
    assert res.ok
