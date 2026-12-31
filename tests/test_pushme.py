import os

import pytest

from ipush import PushMe

pytestmark = pytest.mark.integration

# 没有真实自建服务器时, 以官方地址充当 base_url, 验证 base_url 覆盖的接入方式
CUSTOM_URL = 'https://push.i-i.me'


@pytest.mark.skipif(
    not os.environ.get('PUSHME_TOKEN'), reason='PushMe push_key not provided'
)
def test_pushme(message):
    notify = PushMe(push_key=os.environ['PUSHME_TOKEN'])

    assert notify.send(message, title='iPush').ok


@pytest.mark.skipif(
    not os.environ.get('PUSHME_TOKEN'), reason='PushMe push_key not provided'
)
def test_pushme_custom_url(custom_message):
    # PUSHME_CUSTOM_URL 配置了真实自建地址时优先使用, 否则用官方地址验证覆盖逻辑
    base_url = os.environ.get('PUSHME_CUSTOM_URL') or CUSTOM_URL
    # 自建服务的 key 未配置时沿用 PUSHME_TOKEN
    push_key = os.environ.get('PUSHME_CUSTOM_TOKEN') or os.environ['PUSHME_TOKEN']
    notify = PushMe(push_key=push_key, base_url=base_url)

    # 推送内容注明这是自定义服务器方式的测试
    assert notify.send(custom_message, title='iPush').ok
