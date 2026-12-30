from abc import abstractmethod

from .._provider import Credential
from .._provider import Option
from .._provider import Provider
from ..errors import ProviderConfigError

# 接口的 contentType: 1 文字、2 HTML（只传 body 内部）、3 Markdown
CONTENT_TYPES = {'text': 1, 'html': 2, 'markdown': 3}
# summary 的长度上限（字符数）, 超出会被服务器拒绝
SUMMARY_LIMIT = 100
# 极简推送: spt 与 sptList 合并去重后的上限
SPT_LIMIT = 10


def _items(value):
    """把以逗号分隔的字符串、序列或单个取值统一为去空白、去空项的字符串列表。"""
    if value is None:
        return []
    if isinstance(value, str):
        value = value.split(',')
    elif not isinstance(value, (list, tuple)):
        value = [value]
    return [str(item).strip() for item in value if str(item).strip()]


def _topic_ids(value):
    """主题 ID 统一为整数列表; 含有不是整数的项时抛出 ValueError。"""
    return [int(item) for item in _items(value)]


class _WxPusherBase(Provider, abstract=True):
    """两套发送接口的公共部分: 格式、摘要、原文链接与受理判定。"""

    base_url = 'https://wxpusher.zjiecode.com'
    formats = ('text', 'html', 'markdown')
    supports_title = True
    # 没有标题字段: 标题作为摘要 summary 发送, 省略时服务器截取正文开头
    default_title = ''
    # 受理与否由 is_success 逐目标判定
    success = None

    @abstractmethod
    def build_fields(self, options):
        """返回凭据、收件人与本接口特有选项对应的请求体字段。"""

    def build_body(self, message, title, format, options):
        body = self.build_fields(options)
        body['content'] = message
        body['contentType'] = CONTENT_TYPES[format]
        if title:
            body['summary'] = title[:SUMMARY_LIMIT]
        # 未提供的选项不进入请求体
        if options['url']:
            body['url'] = options['url']
        return body

    def is_success(self, data):
        """顶层与每个目标的 code 都为 1000 才算受理; 没有目标列表时只看顶层。

        受理只表示发送任务已创建, 不代表消息已送达（官方已停用状态查询）。
        """
        if not isinstance(data, dict) or data.get('code') != 1000:
            return False
        targets = data.get('data')
        return not isinstance(targets, list) or all(
            isinstance(item, dict) and item.get('code') == 1000 for item in targets
        )


class WxPusher(_WxPusherBase):
    """WxPusher 标准推送"""

    name = 'wxpusher'
    # 凭据只进入请求体; 不使用把 appToken 放进地址的 GET 接口
    path = '/api/send/message'
    credentials = (
        Credential('app_token'),
        Credential('topic_ids', required=False),
        Credential('uids', required=False),
    )
    options = (
        Option('url'),
        Option('verify_pay_type', default=0, choices=(0, 1, 2)),
    )

    def __init__(self, **config) -> None:
        super().__init__(**config)
        try:
            self.topic_ids = _topic_ids(self.topic_ids)
        except ValueError:
            # 凭据等同于账号: 错误信息只说明规则, 不回显取值
            raise ProviderConfigError(
                '[wxpusher] topic_ids 须为整数, 多个用逗号分隔或以列表提供'
            ) from None
        self.uids = _items(self.uids)
        if not self.topic_ids and not self.uids:
            raise ProviderConfigError('[wxpusher] 须至少提供 topic_ids 与 uids 之一')

    def build_fields(self, options):
        body = {'appToken': self.app_token, 'verifyPayType': options['verify_pay_type']}
        # 未提供的收件人不进入请求体
        if self.topic_ids:
            body['topicIds'] = self.topic_ids
        if self.uids:
            body['uids'] = self.uids
        return body


class WxPusherSpt(_WxPusherBase):
    """WxPusher 极简推送（SPT）"""

    name = 'wxpusher-spt'
    path = '/api/send/message/simple-push'
    credentials = (
        Credential('spt'),
        Credential('spt_list', required=False),
    )
    options = (Option('url'),)

    def __init__(self, **config) -> None:
        super().__init__(**config)
        # 主令牌始终单独以 spt 发送, sptList 只携带去重后的其余令牌
        self.spt_list = [
            token for token in dict.fromkeys(_items(self.spt_list)) if token != self.spt
        ]
        if len(self.spt_list) >= SPT_LIMIT:
            raise ProviderConfigError(
                f'[wxpusher-spt] spt 与 spt_list 合并去重后最多 {SPT_LIMIT} 个令牌'
            )

    def build_fields(self, options):
        body = {'spt': self.spt}
        if self.spt_list:
            body['sptList'] = self.spt_list
        return body
