import os

import pytest

from ipush import SCMax

pytestmark = pytest.mark.integration


@pytest.mark.skipif(
    not os.environ.get('SERVERCHAN_TOKEN'), reason='Server酱 Max SendKey not provided'
)
def test_scmax():
    notify = SCMax(sendkey=os.environ['SERVERCHAN_TOKEN'])

    assert notify.send('iPush test', title='iPush').ok
