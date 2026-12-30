"""平台注册表与工厂。

内置平台在 ipush.provider 包导入时集中注册；第三方平台通过
register_provider 显式注册，或在发行包中声明 ipush.providers 组的
entry point 被惰性发现。
"""

from __future__ import annotations

import warnings
from importlib.metadata import entry_points

from ._provider import GENERAL_CONFIG
from ._provider import Provider
from .errors import UnknownProviderError
from .result import PushResult

ENTRY_POINT_GROUP = 'ipush.providers'

_registry: dict[str, type[Provider]] = {}
_loaded_entry_points = False


def _normalize(name: str) -> str:
    """名称统一为小写，连字符与下划线等价。"""
    return name.lower().replace('_', '-')


def _check_class(name: str, cls) -> type[Provider]:
    if not (isinstance(cls, type) and issubclass(cls, Provider)):
        raise TypeError(f'平台 {name!r} 必须是 Provider 的子类')
    return cls


def register_provider(
    name: str, cls: type[Provider] | None = None, *, override: bool = False
):
    """按名称注册平台类，可直接调用或作为类装饰器使用。"""
    key = _normalize(name)

    def decorator(provider_cls: type[Provider]) -> type[Provider]:
        _check_class(name, provider_cls)
        if key in _registry and not override:
            raise ValueError(f'平台名称 {name!r} 已被注册')
        _registry[key] = provider_cls
        return provider_cls

    if cls is None:
        return decorator
    return decorator(cls)


def get_provider(name: str) -> type[Provider]:
    _load_entry_points_once()
    key = _normalize(name)
    cls = _registry.get(key)
    if cls is None:
        raise UnknownProviderError(
            f'未注册的平台 {name!r}, 可用平台: {", ".join(sorted(_registry))}'
        )
    return cls


def list_providers() -> list[str]:
    _load_entry_points_once()
    return sorted(_registry)


def Pusher(name: str, **config) -> Provider:
    """按名称创建平台实例，配置校验与直接实例化一致。"""
    return get_provider(name)(**config)


def push(name: str, message: str, **kwargs) -> PushResult:
    """按名称一次性发送。

    kwargs 中属于该平台构造配置（凭据与通用配置项）的键用于创建实例，
    其余键作为 send() 参数传递。
    """
    cls = get_provider(name)
    config_keys = set(GENERAL_CONFIG) | {
        credential.name for credential in cls.credentials
    }
    config = {key: value for key, value in kwargs.items() if key in config_keys}
    send_kwargs = {
        key: value for key, value in kwargs.items() if key not in config_keys
    }
    provider = cls(**config)
    return provider.send(message, **send_kwargs)


def _load_entry_points_once() -> None:
    """首次查找或列举平台时扫描一次 entry point。"""
    global _loaded_entry_points
    if _loaded_entry_points:
        return
    _loaded_entry_points = True

    try:
        eps = entry_points()
        if hasattr(eps, 'select'):  # Python 3.10+
            group = eps.select(group=ENTRY_POINT_GROUP)
        else:  # Python 3.9: entry_points() 返回按组组织的字典
            group = eps.get(ENTRY_POINT_GROUP, ())
    except Exception:  # 元数据读取失败不应影响内置平台
        return

    for ep in group:
        key = _normalize(ep.name)
        if key in _registry:
            warnings.warn(
                f'entry point {ep.name!r} 与已注册的平台重名, 已跳过',
                UserWarning,
                stacklevel=2,
            )
            continue
        try:
            cls = ep.load()
        except Exception as exc:
            warnings.warn(
                f'entry point {ep.name!r} 加载失败, 已跳过: {exc}',
                UserWarning,
                stacklevel=2,
            )
            continue
        if not (isinstance(cls, type) and issubclass(cls, Provider)):
            warnings.warn(
                f'entry point {ep.name!r} 加载的对象不遵循平台协议, 已跳过',
                UserWarning,
                stacklevel=2,
            )
            continue
        _registry[key] = cls
