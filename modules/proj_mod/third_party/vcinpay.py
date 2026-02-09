# -*- coding: utf-8 -*-
"""
VcPay Indonesia 三方支付适配器
对接 VcPay Indonesia 网关: 代收(Collection)、代付(Payout)、订单查询、回调验签

基于外部 `vcinpay.py` 客户端逻辑，适配当前项目的 PayBaseCls 接口。
"""

import hashlib
import json
import datetime
from typing import Any, Dict

import requests

from .baseCls import PayBaseCls


DEFAULT_GATEWAY_ID = "https://id.vcpay.org"
MIN_ORDER_AMOUNT_IDR = 10_000
MAX_ORDER_AMOUNT_IDR = 50_000_000


class VCPayIndonesiaCls(PayBaseCls):
    """VcPay Indonesia 适配 PayBaseCls 接口"""

    def __init__(self, channel_data, data_json=None):
        if data_json is None:
            data_json = {}
        self.channel_data = channel_data
        self.app_id = (channel_data.get("mch_id") or channel_data.get("app_id") or "").strip()
        self.app_key = (channel_data.get("secret_key") or channel_data.get("mch_secretkey") or "").strip()
        self.base_url = (channel_data.get("mch_account") or "").strip() or DEFAULT_GATEWAY_ID
        self.base_url = self.base_url.rstrip("/")

        # 通用订单参数
        self.orderId = data_json.get("orderId", "")
        self.amount = data_json.get("amount", 0)
        try:
            self.amount = float(self.amount)
        except (TypeError, ValueError):
            self.amount = 0.0

        self.notifyUrl = data_json.get("notifyUrl", "")
        self.callbackUrl = data_json.get("callbackUrl", "") or data_json.get("backUrl", "") or ""
        self.payMethod = data_json.get("payMethod", "")  # 映射到 trade_type（例如 IDT001 等）

        # 代付参数
        self.payee_account = data_json.get("payee_account", "")
        self.payee_owner = data_json.get("payee_owner", "")
        self.bank_code = data_json.get("bankCode", "")  # BankCode，例如 IDB002
        self.identity_type = data_json.get("identity_type", "") or "PHONE"
        self.identity = data_json.get("identity", "") or "080853631850"

    # ------------------------------------------------------------------ #
    # 内部工具函数
    # ------------------------------------------------------------------ #

    def _build_signature(self, params: Dict[str, Any], is_callback: bool = False) -> str:
        """
        生成 VcPay MD5 大写签名:
        MD5(K1=V1&K2=V2&...&Kn=Vn&key=APP_KEY).toUpperCase()
        """
        exclude = {"sign"}
        if is_callback:
            exclude.update({"code", "msg"})

        items = []
        for k, v in params.items():
            if k in exclude:
                continue
            if v is None:
                continue
            if isinstance(v, str) and v.strip() == "":
                continue
            items.append((k, v))

        items.sort(key=lambda kv: kv[0])
        string_a = "&".join(f"{k}={v}" for k, v in items)
        string_sign_temp = f"{string_a}&key={self.app_key}" if string_a else f"key={self.app_key}"
        return hashlib.md5(string_sign_temp.encode("utf-8")).hexdigest().upper()

    def _post(self, path: str, body: Dict[str, Any]) -> Dict[str, Any]:
        """
        发送签名 POST 请求到 VcPay Indonesia 网关:
        - 自动补全 app_id、nonce_str
        - 计算 sign
        - 解析 JSON 返回
        """
        url = f"{self.base_url}{path}"
        data: Dict[str, Any] = dict(body)
        data.setdefault("app_id", self.app_id)
        data.setdefault("nonce_str", datetime.datetime.now().strftime("%Y%m%d%H%M%S%f"))
        data["sign"] = self._build_signature(data)

        try:
            resp = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                data=json.dumps(data, ensure_ascii=False),
                timeout=30,
            )
            resp.raise_for_status()
            result = resp.json()
            # 规范 code 为字符串
            if "code" in result:
                result["code"] = str(result["code"])
            return result
        except Exception as e:
            return {"code": "500", "msg": str(e), "error": "网络错误"}

    def _check_amount_range(self) -> bool:
        return MIN_ORDER_AMOUNT_IDR <= self.amount <= MAX_ORDER_AMOUNT_IDR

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

        if not self._check_amount_range():
            _req_log["error_text"] = "金额不在允许范围内"
            return {
                "status": False,
                "msg": f"amount 必须在 {MIN_ORDER_AMOUNT_IDR} ~ {MAX_ORDER_AMOUNT_IDR} 之间",
                "log_dict": _req_log,
            }

        trade_type = self.payMethod or "IDT001"  # 默认一个有效 trade_type（如 IDT001）

        body: Dict[str, Any] = {
            "trade_type": trade_type,
            "order_amount": int(self.amount),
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
        pay_url = data.get("pay_url") or data.get("url") or ""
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
            amount = float(amount)
        except (TypeError, ValueError):
            amount = 0.0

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
            amt = float(amt)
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

        if not self._check_amount_range():
            _req_log["error_text"] = "金额不在允许范围内"
            return {
                "status": False,
                "msg": f"amount 必须在 {MIN_ORDER_AMOUNT_IDR} ~ {MAX_ORDER_AMOUNT_IDR} 之间",
                "log_dict": _req_log,
            }

        if not self.payee_account or not self.payee_owner:
            _req_log["error_text"] = "代付账户或姓名为空"
            return {"status": False, "msg": "代付参数错误", "log_dict": _req_log}

        trade_type = self.payMethod or "IDT000"  # 默认 bank transfer
        bank_code = self.bank_code or "IDB002"   # 默认一个银行代码

        body: Dict[str, Any] = {
            "trade_type": trade_type,
            "order_amount": int(self.amount),
            "out_trade_no": self.orderId,
            "notify_url": self.notifyUrl,
            "bank_code": bank_code,
            "bank_owner": self.payee_owner,
            "bank_account": self.payee_account,
            "identity_type": self.identity_type,
            "identity": self.identity,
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
            amount = float(amount)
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
            amt = float(amt)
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

