# -*- coding: utf-8 -*-
"""
直接测试 MMKPay 适配器 (mmkpay.py) - 类似于独立测试
运行: python test/test_mmkpay_adapter.py
"""
import sys
import os
import time
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.proj_mod.third_party.mmkpay import MMKPayCls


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


# MMKPay 凭证 (与您的独立测试相同)
MMKPAY_CONFIG = {
    "mch_id": "93fa36c22734468ea3d1b4666cf89e09",  # MMKPay merchantNo
    "secret_key": "ba3c9ea66165ccba0aa962a860468dc1ffeb14a7e6d784316e4fa44d5b202db7",  # MMKPay merchantKey
    "mch_account": "https://api.appmmk.com",  # base_url (可选，默认为此值)
}

# 测试数据
CHANNEL_CODE = "MMKBZ_PAY"
AMOUNT = 100


# =========================
# 1. 渠道状态 (通过 GET - 不在适配器接口中)
# =========================
# 注意: channel_status() 不在 PayBaseCls 接口中，所以 MMKPayCls 没有它
# 您需要在 mmkpay.py 中添加它或直接调用 MMKPay API
import requests
try:
    channel_status_res = requests.get("https://api.appmmk.com/api/orderApi/channelStatus", timeout=10).json()
    print_json("1) 渠道状态", channel_status_res)
except Exception as e:
    print_json("1) 渠道状态", {"error": str(e), "note": "直接 API 调用失败"})


# =========================
# 2. 商户余额
# =========================
balance_data = {}
balance_cls = MMKPayCls(MMKPAY_CONFIG, balance_data)
balance_res = balance_cls.get_balance()
print_json("2) 商户余额", balance_res)


# =========================
# 3. 代收创建订单
# =========================
payin_order_no = f"PAYIN_{int(time.time())}"
payin_data = {
    "orderId": payin_order_no,
    "amount": AMOUNT,
    "payMethod": CHANNEL_CODE,
    "notifyUrl": "https://your-domain.com/callback",
}
payin_cls = MMKPayCls(MMKPAY_CONFIG, payin_data)
payin_res = payin_cls.create_payment_order()
print_json("3) 代收创建订单", payin_res)


# =========================
# 4. 代付创建订单
# =========================
payout_order_no = f"PAYOUT_{int(time.time())}"
payout_data = {
    "orderId": payout_order_no,
    "amount": AMOUNT,
    "bankCode": CHANNEL_CODE,
    "payee_account": "0912333333",
    "payee_owner": "Test User",
    "notifyUrl": "https://your-domain.com/payout/callback",
}
payout_cls = MMKPayCls(MMKPAY_CONFIG, payout_data)
payout_res = payout_cls.create_payout_order()
print_json("4) 代付创建订单", payout_res)


# =========================
# 5. 查询代收订单
# =========================
payin_query_cls = MMKPayCls(MMKPAY_CONFIG, payin_data)
payin_query_res = payin_query_cls.payment_order_query(payin_order_no)
print_json("5) 查询代收订单", payin_query_res)


# =========================
# 6. 查询代付订单
# =========================
payout_query_cls = MMKPayCls(MMKPAY_CONFIG, payout_data)
payout_query_res = payout_query_cls.payout_order_query(payout_order_no)
print_json("6) 查询代付订单", payout_query_res)


# =========================
# 7. 回调签名验证 (代收回调)
# =========================
callback_example = {
    "sysOrderNo": "kbz-pay175340822517247448",
    "amount": "100",
    "orderNo": payin_order_no,
    "actualAmount": "100",
    "sign": "0278f46cfc1e16576d0c17b44f8e50a3",
    "outBody": "test_user_10001",
    "channelCode": CHANNEL_CODE,
    "merchantNo": MMKPAY_CONFIG["mch_id"],
    "status": 20
}

callback_cls = MMKPayCls(MMKPAY_CONFIG, {})
sign_valid_state, sign_valid_result = callback_cls.payment_callback(callback_example)

print_json("7) 回调签名验证", {
    "callback_data": callback_example,
    "sign_valid": sign_valid_state,
    "result": sign_valid_result if isinstance(sign_valid_result, dict) else sign_valid_result
})

