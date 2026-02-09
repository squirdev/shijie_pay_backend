# -*- coding: utf-8 -*-
"""
直接测试 VCPay India 适配器 (vcidpay.py) - 类似于其他适配器
运行: python test/test_vcidpay_adapter.py
"""
import sys
import os
import time
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.proj_mod.third_party.vcidpay import VCPayIndiaCls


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


# VCPay India 凭证 (来自 test_vcpay_india_client.py)
VCIDPAY_CONFIG = {
    "mch_id": "1769700479514569",  # APP_ID
    "secret_key": "b44f22f8c0b54e54a768409840613682",  # APP_KEY
    "mch_account": "https://in.vcpay.org",  # BASE_URL
}

# 测试数据
AMOUNT_RUPEES = 100.0  # 印度卢比 (必须在 100 到 50000 之间)


# =========================
# 1. 商户余额
# =========================
balance_cls = VCPayIndiaCls(VCIDPAY_CONFIG, {})
balance_res = balance_cls.get_balance()
print_json("1) 商户余额", balance_res)


# =========================
# 2. 代收创建订单
# =========================
payin_order_no = f"IN_COLL_{int(time.time())}"
payin_data = {
    "orderId": payin_order_no,
    "amount": AMOUNT_RUPEES,
    "payMethod": "INT001",  # trade_type = INT001 (UPI)
    "notifyUrl": "https://your-domain.com/vcpay/notify",
    "backUrl": "https://your-frontend.com/pay/result",
}
payin_cls = VCPayIndiaCls(VCIDPAY_CONFIG, payin_data)
payin_res = payin_cls.create_payment_order()
print_json("2) 代收创建订单", payin_res)


# =========================
# 3. 代收查询订单
# =========================
payin_query_cls = VCPayIndiaCls(VCIDPAY_CONFIG, payin_data)
payin_query_res = payin_query_cls.payment_order_query(payin_order_no)
print_json("3) 代收查询订单", payin_query_res)


# =========================
# 4. 代付创建订单
# =========================
payout_order_no = f"IN_PAY_{int(time.time())}"
payout_data = {
    "orderId": payout_order_no,
    "amount": AMOUNT_RUPEES,
    "payMethod": "INT001",  # UPI 代付
    "notifyUrl": "https://your-domain.com/vcpay/notify",
    "payee_account": "1234567890@ybl",  # UPI VPA (测试)
    "payee_owner": "Test Name",
    "identity_type": "IFSC",
    "identity": "UPIB0000000",  # UPI 固定值
    "bankCode": "000000",
}
payout_cls = VCPayIndiaCls(VCIDPAY_CONFIG, payout_data)
payout_res = payout_cls.create_payout_order()
print_json("4) 代付创建订单", payout_res)


# =========================
# 5. 代付查询订单
# =========================
payout_query_cls = VCPayIndiaCls(VCIDPAY_CONFIG, payout_data)
payout_query_res = payout_query_cls.payout_order_query(payout_order_no)
print_json("5) 代付查询订单", payout_query_res)


# 注意: 回调测试需要来自 VCPay India 的真实回调数据，
# 因此这里不包含。适配器使用与官方客户端相同的规则
# 在 payment_callback / payout_callback 中实现签名验证。

