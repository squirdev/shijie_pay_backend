# -*- coding: utf-8 -*-
"""
直接测试 VnFaFaPay 适配器 (vnfafapay.py) - 类似于独立测试
运行: python test/test_vnfafapay_adapter.py
"""
import sys
import os
import time
import json
import hmac
import hashlib
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.proj_mod.third_party.vnfafapay import VnFaFaPayCls


class DateTimeEncoder(json.JSONEncoder):
    """自定义 JSON 编码器，用于处理 datetime 对象"""
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


def print_json(title, data):
    print("\n" + "="*60)
    print(title)
    try:
        print(json.dumps(data, indent=4, ensure_ascii=False, cls=DateTimeEncoder))
    except TypeError as e:
        # 回退: 将不可序列化的对象转换为字符串
        def convert_to_serializable(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            elif isinstance(obj, dict):
                return {k: convert_to_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [convert_to_serializable(item) for item in obj]
            elif hasattr(obj, '__dict__'):
                return str(obj)
            else:
                return obj
        converted_data = convert_to_serializable(data)
        print(json.dumps(converted_data, indent=4, ensure_ascii=False))
    print("="*60)


# FaFaPay 凭证 (来自 test_fafapay.py)
FAFAPAY_CONFIG = {
    "mch_id": "shiji@1593",  # api_key
    "secret_key": "shiji@5588",  # secret_key
    "mch_account": "https://api.yuenanzhifu.com",  # base_url
}

# 测试数据
AMOUNT = 10000  # 越南盾
PAY_METHOD = "MOMO"  # 1=Momo, 2=ZaloPay, 3=ViettelPay, 6=转卡, 8=扫码


# =========================
# 1. 商户余额
# =========================
balance_data = {}
balance_cls = VnFaFaPayCls(FAFAPAY_CONFIG, balance_data)
balance_res = balance_cls.get_balance()
print_json("1) 商户余额", balance_res)


# =========================
# 2. 代收创建订单
# =========================
payin_order_no = f"FAFAPAY_PAYIN_{int(time.time())}"
payin_data = {
    "orderId": payin_order_no,
    "amount": AMOUNT,
    "payMethod": PAY_METHOD,
    "notifyUrl": "https://your-domain.com/callback",
}
payin_cls = VnFaFaPayCls(FAFAPAY_CONFIG, payin_data)
payin_res = payin_cls.create_payment_order()
print_json("2) 代收创建订单", payin_res)


# =========================
# 3. 代付创建订单
# =========================
payout_order_no = f"FAFAPAY_PAYOUT_{int(time.time())}"
payout_data = {
    "orderId": payout_order_no,
    "amount": AMOUNT,
    "bankCode": "1",  # bank_id (整数)
    "payee_account": "1234567890",
    "payee_owner": "Test User",
    "notifyUrl": "https://your-domain.com/payout/callback",
}
payout_cls = VnFaFaPayCls(FAFAPAY_CONFIG, payout_data)
payout_res = payout_cls.create_payout_order()
print_json("3) 代付创建订单", payout_res)


# =========================
# 4. 查询代收订单
# =========================
payin_query_cls = VnFaFaPayCls(FAFAPAY_CONFIG, payin_data)
payin_query_res = payin_query_cls.payment_order_query(payin_order_no)
print_json("4) 查询代收订单", payin_query_res)


# =========================
# 5. 查询代付订单
# =========================
payout_query_cls = VnFaFaPayCls(FAFAPAY_CONFIG, payout_data)
payout_query_res = payout_query_cls.payout_order_query(payout_order_no)
print_json("5) 查询代付订单", payout_query_res)


# =========================
# 6. 回调签名验证 (代收回调)
# =========================
# 生成真实签名用于测试
sign_payload = f"{payin_order_no}|{AMOUNT}|2"  # status 2 = 成功
test_sign = hmac.new(
    FAFAPAY_CONFIG["secret_key"].encode("utf-8"),
    sign_payload.encode("utf-8"),
    hashlib.sha256,
).hexdigest()

callback_example = {
    "trans_id": payin_order_no,
    "amount": AMOUNT,
    "status": 2,  # 2=成功
    "sign": test_sign,
}

callback_cls = VnFaFaPayCls(FAFAPAY_CONFIG, {})
sign_valid_state, sign_valid_result = callback_cls.payment_callback(callback_example)

print_json("6) 回调签名验证", {
    "callback_data": callback_example,
    "sign_valid": sign_valid_state,
    "result": sign_valid_result if isinstance(sign_valid_result, dict) else sign_valid_result
})

