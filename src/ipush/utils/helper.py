import base64
import hashlib
import hmac


def signature(secret: str, timestamp: str, mode: int = 0):
    """
    使用提供的密钥、时间戳和模式生成签名。

    参数:
        secret (str): 用于生成签名的密钥。
        timestamp (str): 用作签名的时间戳。
        mode (int, optional): 生成签名时使用的模式。默认为0。
            0: HMAC 密钥为 secret，签名字符串为 "{timestamp}\\n{secret}"（钉钉）
            1: HMAC 密钥为 "{timestamp}\\n{secret}"，签名字符串为空（飞书、Lark）

    返回:
        str: Base64 编码的签名（URL 编码由调用方的查询参数序列化统一完成）。
    """
    string_to_sign = f'{timestamp}\n{secret}'
    string_to_sign_enc = string_to_sign.encode('utf-8')

    if mode == 0:
        hmac_code = hmac.new(
            secret.encode('utf-8'), string_to_sign_enc, digestmod=hashlib.sha256
        ).digest()
    else:
        hmac_code = hmac.new(string_to_sign_enc, digestmod=hashlib.sha256).digest()
    return base64.b64encode(hmac_code).decode('utf-8')
