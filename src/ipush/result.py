"""统一发送结果。"""

from dataclasses import dataclass
from typing import Any
from typing import Optional

from .errors import PushError


@dataclass
class PushResult:
    """一次发送的结果。

    真值与 ok 一致；失败时 error 说明原因，exception 保留原始异常，
    response 保留原始 HTTP 响应（未取得响应时为空）。
    """

    ok: bool = False
    provider: str = ''
    status_code: Optional[int] = None
    data: Optional[Any] = None
    error: Optional[str] = None
    exception: Optional[Exception] = None
    response: Optional[Any] = None

    def __bool__(self) -> bool:
        return self.ok

    def raise_for_error(self) -> 'PushResult':
        """失败时抛出 PushError，成功时返回结果自身。"""
        if not self.ok:
            raise PushError(f'[{self.provider}] 发送失败: {self.error}')
        return self

    def __repr__(self) -> str:
        return (
            f'PushResult(provider={self.provider!r}, ok={self.ok!r}, '
            f'status_code={self.status_code!r}, error={self.error!r})'
        )
