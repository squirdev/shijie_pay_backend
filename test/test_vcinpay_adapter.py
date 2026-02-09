# -*- coding: utf-8 -*-
"""
直接测试 VCPay Indonesia 适配器 (vcinpay.py) - 类似于其他适配器
运行: python test/test_vcinpay_adapter.py
"""
import sys
import os
import time
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.proj_mod.third_party.vcinpay import VCPayIndonesiaCls


class DateTimeEncoder(json.JSONEncoder):
    """自定义 JSON 编码器，用于处理 datetime 对象"""

    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


def print_json(title, data):
    print("\n" + "=" * 60)
    print(title)
    try:
        print(json.dumps(data, indent=4, ensure_ascii=False, cls=DateTimeEncoder))
    except TypeError:
        # 回退: 将不可序列化的对象转换为字符串
        def convert_to_serializable(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            elif isinstance(obj, dict):
                return {k: convert_to_serializable(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [convert_to_serializable(item) for item in obj]
            elif hasattr(obj, "__dict__"):
                return str(obj)
            else:
                return obj

        converted_data = convert_to_serializable(data)
        print(json.dumps(converted_data, indent=4, ensure_ascii=False))
    print("=" * 60)


# VcPay Indonesia 凭证 (来自 test_vcpay.py)
VCINPAY_CONFIG = {
    "mch_id": "1769700403043715",  # APP_ID
    "secret_key": "75e5ed2238c3413c9392d9561c6f867f",  # APP_KEY
    "mch_account": "https://id.vcpay.org",  # BASE_URL
}

# 测试数据
AMOUNT_IDR = 10_000  # 印尼盾，必须在 10000 到 50000000 之间


# =========================
# 1. 商户余额
# =========================
balance_cls = VCPayIndonesiaCls(VCINPAY_CONFIG, {})
balance_res = balance_cls.get_balance()
print_json("1) 商户余额", balance_res)


# =========================
# 2. 代收创建订单
# =========================
payin_order_no = f"ID_COLL_{int(time.time())}"
payin_data = {
    "orderId": payin_order_no,
    "amount": AMOUNT_IDR,
    "payMethod": "IDT001",  # 例如电子钱包交易类型
    "notifyUrl": "https://your-domain.com/vcpay/notify",
    "backUrl": "https://your-frontend.com/pay/result",
}
payin_cls = VCPayIndonesiaCls(VCINPAY_CONFIG, payin_data)
payin_res = payin_cls.create_payment_order()
print_json("2) 代收创建订单", payin_res)


# =========================
# 3. 代收查询订单
# =========================
payin_query_cls = VCPayIndonesiaCls(VCINPAY_CONFIG, payin_data)
payin_query_res = payin_query_cls.payment_order_query(payin_order_no)
print_json("3) 代收查询订单", payin_query_res)


# =========================
# 4. 代付创建订单
# =========================
payout_order_no = f"ID_PAY_{int(time.time())}"
payout_data = {
    "orderId": payout_order_no,
    "amount": AMOUNT_IDR,
    "payMethod": "IDT000",  # 银行转账
    "notifyUrl": "https://your-domain.com/vcpay/notify",
    "payee_account": "002500025000",  # 示例银行账户
    "payee_owner": "Test Name",
    "bankCode": "IDB002",  # 例如 BCA
    # identity_type / identity 可选，适配器默认 PHONE / 示例手机号
}
payout_cls = VCPayIndonesiaCls(VCINPAY_CONFIG, payout_data)
payout_res = payout_cls.create_payout_order()
print_json("4) 代付创建订单", payout_res)


# =========================
# 5. 代付查询订单
# =========================
payout_query_cls = VCPayIndonesiaCls(VCINPAY_CONFIG, payout_data)
payout_query_res = payout_query_cls.payout_order_query(payout_order_no)
print_json("5) 代付查询订单", payout_query_res)


# 回调签名验证需要真实回调数据，这里不伪造示例，
# 适配器中的 payment_callback / payout_callback 已按文档规则实现验签。

