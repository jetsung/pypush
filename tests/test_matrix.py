import os

import pytest

from ipush import Matrix

pytestmark = pytest.mark.integration

# Matrix 没有默认服务器: 地址、令牌与房间齐备时才运行
CONFIGURED = bool(
    os.environ.get('MATRIX_HOMESERVER')
    and os.environ.get('MATRIX_TOKEN')
    and os.environ.get('MATRIX_ROOM_ID')
)


@pytest.fixture
def homeserver():
    return {
        'base_url': os.environ.get('MATRIX_HOMESERVER'),
        'token': os.environ.get('MATRIX_TOKEN'),
        'room_id': os.environ.get('MATRIX_ROOM_ID'),
    }


@pytest.mark.skipif(not CONFIGURED, reason='Matrix config not provided')
def test_matrix(homeserver, message):
    assert Matrix(**homeserver).send(message).ok


@pytest.mark.skipif(not CONFIGURED, reason='Matrix config not provided')
def test_matrix_html(homeserver):
    assert Matrix(**homeserver).send('<b>iPush</b> html test', format='html').ok
