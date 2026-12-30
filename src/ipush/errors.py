"""ipush 异常层次。

调用错误（配置不合法、参数不合法）以异常抛出；发送失败返回 PushResult，
偏好异常风格的调用方可用 raise_for_error() 把失败结果转为 PushError。
"""


class PushError(Exception):
    """ipush 推送相关错误的基类。"""


class ProviderConfigError(PushError, ValueError):
    """平台配置不合法：缺少必填凭据、传入未知配置项等。"""


class UnsupportedFormatError(PushError, ValueError):
    """请求了平台不支持的消息格式。"""


class UnknownProviderError(PushError, LookupError):
    """按名称查找的平台未注册。"""
