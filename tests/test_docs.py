"""文档示例验证: 提取 README 与文档站各页面的 Python 代码块并在假传输层下执行。"""

import re
from pathlib import Path

import pytest

import ipush._registry as registry
from ipush._provider import Provider

ROOT = Path(__file__).resolve().parent.parent

# README 加上文档站的全部页面, 新增页面无需改动这里
DOCS = ['README.md'] + sorted(
    path.relative_to(ROOT).as_posix() for path in (ROOT / 'docs').glob('*.md')
)

# 数量下限防止目录改名或通配写错之后, 测试空转却全部通过
assert len(DOCS) >= 11, f'只发现 {len(DOCS)} 个文档: {DOCS}'


def python_blocks(name: str):
    text = (ROOT / name).read_text(encoding='utf-8')
    return re.findall(r'```python\n(.*?)```', text, re.S)


@pytest.fixture
def restore_registry():
    saved = dict(registry._registry)
    saved_flag = registry._loaded_entry_points
    yield registry
    registry._registry.clear()
    registry._registry.update(saved)
    registry._loaded_entry_points = saved_flag


@pytest.fixture
def always_success(monkeypatch):
    """文档示例不关心具体平台的业务判据, 统一判定成功。"""
    monkeypatch.setattr(Provider, 'is_success', lambda self, data: True)


@pytest.mark.parametrize('doc', DOCS)
def test_doc_examples_run(doc, patched_transport, always_success, restore_registry):
    blocks = python_blocks(doc)
    assert blocks, f'{doc} 中没有 Python 代码块'
    for index, block in enumerate(blocks):
        code = compile(block, f'{doc}#block-{index}', 'exec')
        exec(code, {})  # noqa: S102
    # 示例全部经假传输层发送, 未产生真实网络调用之外的行为
    assert patched_transport is not None
