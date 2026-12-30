import os

import pytest

from ipush import WxPusher
from ipush import WxPusherSpt

pytestmark = pytest.mark.integration

# 标准推送需要 appToken 与至少一种收件人; 极简推送只需要 SPT
STANDARD_CONFIGURED = bool(os.environ.get('WXPUSHER_TOKEN')) and bool(
    os.environ.get('WXPUSHER_TOPIC_IDS') or os.environ.get('WXPUSHER_UIDS')
)
SPT_CONFIGURED = bool(os.environ.get('WXPUSHER_SPT'))


@pytest.fixture
def standard():
    # 主题 ID 与 UID 都配置时优先按主题群发
    recipients = (
        {'topic_ids': os.environ['WXPUSHER_TOPIC_IDS']}
        if os.environ.get('WXPUSHER_TOPIC_IDS')
        else {'uids': os.environ['WXPUSHER_UIDS']}
    )
    return WxPusher(app_token=os.environ['WXPUSHER_TOKEN'], **recipients)


@pytest.fixture
def simple():
    return WxPusherSpt(spt=os.environ['WXPUSHER_SPT'])


@pytest.mark.skipif(
    not STANDARD_CONFIGURED, reason='WxPusher appToken or recipients not provided'
)
def test_wxpusher(standard, message):
    assert standard.send(message).ok


@pytest.mark.skipif(
    not STANDARD_CONFIGURED, reason='WxPusher appToken or recipients not provided'
)
def test_wxpusher_html(standard):
    assert standard.send('<b>iPush</b> html test', title='iPush', format='html').ok


@pytest.mark.skipif(
    not STANDARD_CONFIGURED, reason='WxPusher appToken or recipients not provided'
)
def test_wxpusher_markdown_with_url(standard, markdown_message):
    res = standard.send(markdown_message, format='markdown', url='https://example.com')

    assert res.ok


@pytest.mark.skipif(not SPT_CONFIGURED, reason='WxPusher SPT not provided')
def test_wxpusher_spt(simple, message):
    assert simple.send(message).ok


@pytest.mark.skipif(not SPT_CONFIGURED, reason='WxPusher SPT not provided')
def test_wxpusher_spt_markdown(simple, markdown_message):
    assert simple.send(markdown_message, title='iPush', format='markdown').ok
