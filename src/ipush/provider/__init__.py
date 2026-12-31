"""内置推送平台。

集中注册清单：所有内置平台在此显式注册到注册表，
不采用"定义即注册"的隐式机制。
"""

from .._registry import register_provider
from .alertzy import Alertzy
from .bark import Bark
from .chanify import Chanify
from .dingtalk import Dingtalk
from .email import Email
from .feishu import Feishu
from .feishu import Lark
from .juhe import Juhe
from .matrix import Matrix
from .notify import Notify
from .ntfy import Ntfy
from .pushme import PushMe
from .pushplus import PushPlus
from .scmax import SCMax
from .showdoc import Showdoc
from .telegram import Telegram
from .webhook import Webhook
from .webhook import WebhookForm
from .webhook import WebhookGet
from .wecom import WeCom
from .wxpusher import WxPusher
from .wxpusher import WxPusherSpt
from .xizhi import Xizhi

BUILTIN_PROVIDERS = (
    Alertzy,
    Bark,
    Chanify,
    Dingtalk,
    Email,
    Feishu,
    Juhe,
    Lark,
    Matrix,
    Notify,
    Ntfy,
    PushMe,
    PushPlus,
    SCMax,
    Showdoc,
    Telegram,
    Webhook,
    WebhookForm,
    WebhookGet,
    WeCom,
    WxPusher,
    WxPusherSpt,
    Xizhi,
)

for provider_cls in BUILTIN_PROVIDERS:
    register_provider(provider_cls.name, provider_cls)
