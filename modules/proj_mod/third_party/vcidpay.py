# -*- coding: utf-8 -*-
"""
VCPay India 三方支付适配器
对接 VCPay India 网关: 代收(Collection)、代付(Payout)、订单查询、回调验签

文档要点（已在外部 vcidpay.py 中实现，这里做适配）：
- 网关默认地址: https://in.vcpay.org
- 所有接口为 POST JSON，返回 JSON
- 成功: code == "200"
- 签名:
    1. 去掉空值和 sign 字段（回调时再去掉 code / msg）
    2. key 排序，拼 k1=v1&k2=v2...
    3. 末尾拼 &key=APP_KEY
    4. MD5 大写

适配目标：
- 实现 PayBaseCls 标准接口，供系统通过 PayModuleCls 调用：
  - create_payment_order
  - payment_callback
  - payment_order_query
  - create_payout_order
  - payout_callback
  - payout_order_query
  - get_balance
"""

import hashlib
import json
import datetime
from typing import Any, Dict

import requests

from .baseCls import PayBaseCls


DEFAULT_GATEWAY = "https://in.vcpay.org"
MIN_ORDER_AMOUNT_RUPEES = 100.0
MAX_ORDER_AMOUNT_RUPEES = 50000.0


class VCPayIndiaCls(PayBaseCls):
    """VCPay India 适配 PayBaseCls 接口"""

    def __init__(self, channel_data, data_json=None):
        if data_json is None:
            data_json = {}
        self.channel_data = channel_data
        # app_id / app_key 来自三方配置
        self.app_id = (channel_data.get("mch_id") or channel_data.get("app_id") or "").strip()
        self.app_key = (channel_data.get("secret_key") or channel_data.get("mch_secretkey") or "").strip()
        self.base_url = (channel_data.get("mch_account") or "").strip() or DEFAULT_GATEWAY
        self.base_url = self.base_url.rstrip("/")

        # 公共订单参数（单位：INR）
        self.orderId = data_json.get("orderId", "")
        self.amount = data_json.get("amount", 0)
        try:
            self.amount = float(self.amount)
        except (TypeError, ValueError):
            self.amount = 0.0

        self.notifyUrl = data_json.get("notifyUrl", "")
        self.callbackUrl = data_json.get("callbackUrl", "") or data_json.get("backUrl", "") or ""
        self.payMethod = data_json.get("payMethod", "")  # 对应 trade_type，如 INT001

        # 代付相关
        self.payee_account = data_json.get("payee_account", "")  # bank_account / UPI
        self.payee_owner = data_json.get("payee_owner", "")      # bank_owner
        self.identity_type = data_json.get("identity_type", "")  # IFSC / UPI
        self.identity = data_json.get("identity", "")            # IFSC code / UPI 固定值
        self.bank_code = data_json.get("bankCode", "")           # bank_code，可选

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #

    def _build_signature(self, params: Dict[str, Any], is_callback: bool = False) -> str:
        """
        构建 VCPay India MD5 签名（大写）

        - 去掉空值
        - 去掉 sign 字段
        - 回调时再去掉 code / msg 字段
        """
        filtered: Dict[str, Any] = {}
        for k, v in params.items():
            if v is None or v == "":
                continue
            if k == "sign":
                continue
            if is_callback and k in ("code", "msg"):
                continue
            filtered[k] = v

        parts = [f"{k}={filtered[k]}" for k in sorted(filtered.keys())]
        base_str = "&".join(parts) + f"&key={self.app_key}"

        md5 = hashlib.md5()
        md5.update(base_str.encode("utf-8"))
        return md5.hexdigest().upper()

    def _post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        统一 POST 请求:
        - 自动补全 app_id / nonce_str
        - 计算签名
        - 返回 JSON dict，code != "200" 时仍然返回原始 JSON，由上层判断
        """
        url = self.base_url.rstrip("/") + "/" + path.lstrip("/")

        body: Dict[str, Any] = dict(payload)
        body.setdefault("app_id", self.app_id)
        body.setdefault("nonce_str", datetime.datetime.now().strftime("%Y%m%d%H%M%S%f"))
        body["sign"] = self._build_signature(body)

        try:
            resp = requests.post(url, json=body, headers=self.headers, timeout=15)
            resp.raise_for_status()
            data = resp.json()
            # 确保 code 为字符串，便于比较
            if "code" in data:
                data["code"] = str(data["code"])
            return data
        except Exception as e:
            return {"code": "500", "msg": str(e), "error": "网络错误"}

    # ------------------------------------------------------------------ #
    # PayBaseCls 实现
    # ------------------------------------------------------------------ #

    def create_payment_order(self):
        """创建代收订单: POST /pay/save"""
        _req_log = {
            "request_url": self.base_url + "/pay/save",
            "request_type": "post",
            "request_data": "",
            "create_time": datetime.datetime.now(),
        }

        if not self.orderId:
            _req_log["error_text"] = "orderId 为空"
            return {"status": False, "msg": "orderId 不能为空", "log_dict": _req_log}

        if not (MIN_ORDER_AMOUNT_RUPEES <= self.amount <= MAX_ORDER_AMOUNT_RUPEES):
            _req_log["error_text"] = "金额不在允许范围内"
            return {
                "status": False,
                "msg": f"金额必须在 {MIN_ORDER_AMOUNT_RUPEES} ~ {MAX_ORDER_AMOUNT_RUPEES} INR 之间",
                "log_dict": _req_log,
            }

        trade_type = self.payMethod or "INT001"  # 默认 UPI
        order_amount_cents = int(round(self.amount * 100))

        body: Dict[str, Any] = {
            "trade_type": trade_type,
            "order_amount": order_amount_cents,
            "out_trade_no": self.orderId,
            "notify_url": self.notifyUrl,
            "back_url": self.callbackUrl or self.notifyUrl,
        }

        _req_log["request_data"] = json.dumps(body, ensure_ascii=False)

        resp = self._post("/pay/save", body)
        _req_log["response_code"] = resp.get("code", "200")
        _req_log["response_data"] = json.dumps(resp, ensure_ascii=False)

        if str(resp.get("code")) != "200":
            msg = resp.get("msg") or "下单失败"
            _req_log["error_text"] = str(msg)[:300]
            return {"status": False, "msg": msg, "log_dict": _req_log}

        data = resp.get("data") or resp
        pay_url = data.get("pay_url") or data.get("payUrl") or data.get("url") or ""
        channel_order_id = (
            data.get("trade_no")
            or data.get("transaction_id")
            or data.get("out_trade_no")
            or self.orderId
        )

        _req_log["error_text"] = ""
        _req_log["note"] = ""
        return {
            "status": True,
            "msg": "",
            "log_dict": _req_log,
            "payUrl": pay_url,
            "channel_order_id": channel_order_id,
        }

    def payment_callback(self, request_data):
        """处理代收回调"""
        order_no = request_data.get("out_trade_no") or request_data.get("order_id") or ""
        amount = request_data.get("order_amount") or 0
        sign = request_data.get("sign") or ""

        if not order_no:
            return False, "out_trade_no 为空"

        expected_sign = self._build_signature(request_data, is_callback=True)
        if expected_sign != str(sign):
            return False, "签名验证失败"

        try:
            # order_amount 为分
            amount = float(amount) / 100.0
        except (TypeError, ValueError):
            amount = 0.0

        # trade_state: 2 = 支付成功（对照文档自行调整）
        trade_state = str(request_data.get("trade_state", ""))
        status_ok = trade_state in ("2", "SUCCESS", "success")

        return True, {
            "amount": amount,
            "order_id": order_no,
            "statu": status_ok,
            "return_data": "SUCCESS",
        }

    def payment_order_query(self, order_id):
        """查询代收订单: POST /pay/query"""
        _req_log = {
            "request_url": self.base_url + "/pay/query",
            "request_type": "post",
            "request_data": "",
            "create_time": datetime.datetime.now(),
        }

        body = {"out_trade_no": order_id}
        _req_log["request_data"] = json.dumps(body, ensure_ascii=False)

        resp = self._post("/pay/query", body)
        _req_log["response_code"] = resp.get("code", "200")
        _req_log["response_data"] = json.dumps(resp, ensure_ascii=False)
        _req_log["error_text"] = ""
        _req_log["note"] = ""

        if str(resp.get("code")) != "200":
            return {"status": False, "msg": resp.get("msg", "查询失败"), "log_dict": _req_log}

        data = resp.get("data") or resp
        trade_state = str(data.get("trade_state", ""))
        pay_statu = 1 if trade_state in ("2", "SUCCESS", "success") else 0
        amt = data.get("order_amount") or 0
        try:
            amt = float(amt) / 100.0
        except (TypeError, ValueError):
            amt = 0.0

        return {
            "status": True,
            "msg": "",
            "log_dict": _req_log,
            "pay_info": {
                "order_id": order_id,
                "amount": amt,
                "pay_statu": pay_statu,
                "channel_order_id": data.get("trade_no") or data.get("out_trade_no") or "",
            },
        }

    def create_payout_order(self):
        """创建代付订单: POST /wd/save"""
        _req_log = {
            "request_url": self.base_url + "/wd/save",
            "request_type": "post",
            "request_data": "",
            "create_time": datetime.datetime.now(),
        }

        if not self.orderId:
            _req_log["error_text"] = "orderId 为空"
            return {"status": False, "msg": "orderId 不能为空", "log_dict": _req_log}

        if not (MIN_ORDER_AMOUNT_RUPEES <= self.amount <= MAX_ORDER_AMOUNT_RUPEES):
            _req_log["error_text"] = "金额不在允许范围内"
            return {
                "status": False,
                "msg": f"金额必须在 {MIN_ORDER_AMOUNT_RUPEES} ~ {MAX_ORDER_AMOUNT_RUPEES} INR 之间",
                "log_dict": _req_log,
            }

        if not self.payee_account or not self.payee_owner:
            _req_log["error_text"] = "代付账户或姓名为空"
            return {"status": False, "msg": "代付参数错误", "log_dict": _req_log}

        trade_type = self.payMethod or "INT001"  # 默认 UPI
        order_amount_cents = int(round(self.amount * 100))
        identity_type = self.identity_type or "IFSC"
        identity = self.identity or "UPIB0000000"
        bank_code = self.bank_code or "000000"

        body: Dict[str, Any] = {
            "trade_type": trade_type,
            "order_amount": order_amount_cents,
            "out_trade_no": self.orderId,
            "notify_url": self.notifyUrl,
            "bank_code": bank_code,
            "bank_owner": self.payee_owner,
            "bank_account": self.payee_account,
            "identity_type": identity_type,
            "identity": identity,
        }

        _req_log["request_data"] = json.dumps(body, ensure_ascii=False)

        resp = self._post("/wd/save", body)
        _req_log["response_code"] = resp.get("code", "200")
        _req_log["response_data"] = json.dumps(resp, ensure_ascii=False)

        if str(resp.get("code")) != "200":
            msg = resp.get("msg") or "下单失败"
            _req_log["error_text"] = str(msg)[:300]
            return {"status": False, "msg": msg, "log_dict": _req_log}

        data = resp.get("data") or resp
        channel_order_id = (
            data.get("trade_no")
            or data.get("transaction_id")
            or data.get("out_trade_no")
            or self.orderId
        )

        _req_log["error_text"] = ""
        _req_log["note"] = ""
        return {
            "status": True,
            "msg": "",
            "log_dict": _req_log,
            "channel_order_id": channel_order_id,
        }

    def payout_callback(self, request_data):
        """处理代付回调"""
        order_no = request_data.get("out_trade_no") or request_data.get("order_id") or ""
        amount = request_data.get("order_amount") or 0
        sign = request_data.get("sign") or ""

        if not order_no:
            return False, "out_trade_no 为空"

        expected_sign = self._build_signature(request_data, is_callback=True)
        if expected_sign != str(sign):
            return False, "签名验证失败"

        try:
            amount = float(amount) / 100.0
        except (TypeError, ValueError):
            amount = 0.0

        trade_state = str(request_data.get("trade_state", ""))
        status_ok = trade_state in ("2", "SUCCESS", "success")

        return True, {
            "order_id": order_no,
            "statu": status_ok,
            "amount": amount,
            "msg": request_data.get("msg") or "",
            "return_data": "SUCCESS",
        }

    def payout_order_query(self, order_id):
        """查询代付订单: POST /wd/query"""
        _req_log = {
            "request_url": self.base_url + "/wd/query",
            "request_type": "post",
            "request_data": "",
            "create_time": datetime.datetime.now(),
        }

        body = {"out_trade_no": order_id}
        _req_log["request_data"] = json.dumps(body, ensure_ascii=False)

        resp = self._post("/wd/query", body)
        _req_log["response_code"] = resp.get("code", "200")
        _req_log["response_data"] = json.dumps(resp, ensure_ascii=False)
        _req_log["error_text"] = ""
        _req_log["note"] = ""

        if str(resp.get("code")) != "200":
            return {"status": False, "msg": resp.get("msg", "查询失败"), "log_dict": _req_log}

        data = resp.get("data") or resp
        trade_state = str(data.get("trade_state", ""))
        pay_statu = 1 if trade_state in ("2", "SUCCESS", "success") else 0
        amt = data.get("order_amount") or 0
        try:
            amt = float(amt) / 100.0
        except (TypeError, ValueError):
            amt = 0.0

        return {
            "status": True,
            "msg": "",
            "log_dict": _req_log,
            "pay_info": {
                "order_id": order_id,
                "amount": amt,
                "pay_statu": pay_statu,
                "channel_order_id": data.get("trade_no") or data.get("out_trade_no") or "",
            },
        }

    def get_balance(self):
        """查询商户余额: POST /pay/balance"""
        _req_log = {
            "request_url": self.base_url + "/pay/balance",
            "request_type": "post",
            "request_data": "",
            "create_time": datetime.datetime.now(),
        }

        body: Dict[str, Any] = {}
        _req_log["request_data"] = json.dumps(body, ensure_ascii=False)

        resp = self._post("/pay/balance", body)
        _req_log["response_code"] = resp.get("code", "200")
        _req_log["response_data"] = json.dumps(resp, ensure_ascii=False)

        if str(resp.get("code")) != "200":
            _req_log["error_text"] = (resp.get("msg") or resp.get("error", ""))[:300]
            return {"status": False, "msg": resp.get("msg", "查询余额失败"), "log_dict": _req_log}

        data = resp.get("data") or resp
        balance = data.get("balance") or data.get("amount") or 0
        try:
            balance = float(balance)
        except (TypeError, ValueError):
            balance = 0.0
        _req_log["error_text"] = ""
        _req_log["note"] = ""
        return {"status": True, "msg": "", "log_dict": _req_log, "balance": balance}

