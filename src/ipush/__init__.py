"""ipush: 向 APP、微信平台推送通知。"""

from ._provider import Credential
from ._provider import Option
from ._provider import Provider
from ._registry import get_provider
from ._registry import list_providers
from ._registry import push
from ._registry import Pusher
from ._registry import register_provider
from ._version import __version__
from .errors import ProviderConfigError
from .errors import PushError
from .errors import UnknownProviderError
from .errors import UnsupportedFormatError
from .provider.alertzy import Alertzy
from .provider.bark import Bark
from .provider.chanify import Chanify
from .provider.dingtalk import Dingtalk
from .provider.email import Email
from .provider.feishu import Feishu
from .provider.feishu import Lark
from .provider.juhe import Juhe
from .provider.matrix import Matrix
from .provider.notify import Notify
from .provider.ntfy import Ntfy
from .provider.pushme import PushMe
from .provider.pushplus import PushPlus
from .provider.scmax import SCMax
from .provider.showdoc import Showdoc
from .provider.telegram import Telegram
from .provider.webhook import Webhook
from .provider.webhook import WebhookForm
from .provider.webhook import WebhookGet
from .provider.wecom import WeCom
from .provider.wxpusher import WxPusher
from .provider.wxpusher import WxPusherSpt
from .provider.xizhi import Xizhi
from .result import PushResult

__all__ = [
    'Alertzy',
    'Bark',
    'Chanify',
    'Credential',
    'Dingtalk',
    'Email',
    'Feishu',
    'Juhe',
    'Lark',
    'Matrix',
    'Notify',
    'Ntfy',
    'Option',
    'Provider',
    'ProviderConfigError',
    'PushError',
    'PushMe',
    'PushPlus',
    'PushResult',
    'Pusher',
    'SCMax',
    'Showdoc',
    'Telegram',
    'UnknownProviderError',
    'UnsupportedFormatError',
    'Webhook',
    'WebhookForm',
    'WebhookGet',
    'WeCom',
    'WxPusher',
    'WxPusherSpt',
    'Xizhi',
    '__version__',
    'get_provider',
    'list_providers',
    'push',
    'register_provider',
]
