"""
TRON USDT third_party interface (HTTP style)

This adapter calls the local FastAPI service provided by `tron-payment-sdk`
(`examples/fastapi_integration.py`), so that from this project’s perspective
it behaves like any other HTTP-based third_party (godapay, KiliPay, etc.).

Key endpoints (when FastAPI runs on localhost:8000):
    - POST /api/PH/pay/create       -> create payment order
    - POST /api/PH/pay/order/Query  -> query payment order

The actual blockchain logic (address derivation, monitoring, callbacks, etc.)
is handled inside the tron-payment-sdk FastAPI app.
"""

import datetime
import json
import time
from typing import Any, Dict, Optional

import requests

from .baseCls import PayBaseCls


class TronUSDTCls(PayBaseCls):
    """
    TRON USDT 支付通道适配类

    接口风格尽量与其它三方通道保持一致（如 godapay、KiliPay）：
        - create_payment_order  调用 /api/PH/pay/create
        - payment_order_query   调用 /api/PH/pay/order/Query
        - get_balance           目前简单返回 0（可按需扩展）
    代付相关（payout_*）暂不实现，如需要可以后续扩展。
    """

    def __init__(
        self,
        channel_data: Dict[str, Any],
        data_json: Optional[Dict[str, Any]] = None,
        currency: str = "",
    ):
        super().__init__()
        data_json = data_json or {}
        self.channel_data = channel_data or {}

        # 商户配置（与 FastAPI 示例中的 MERCHANT_KEY / mchId 保持一致）
        self.mch_id = self.channel_data.get("mch_id") or ""
        self.secret_key = self.channel_data.get("secret_key") or ""

        # FastAPI 服务地址（可在 channel_data 中覆盖）
        self.base_url = (
            self.channel_data.get("api_domain")
            or self.channel_data.get("tron_api_base")
            or "http://127.0.0.1:8000"
        )

        # 订单相关字段（与其它三方保持一致）
        self.orderId = data_json.get("orderId", "")              # 商户订单号
        self.amount = int(data_json.get("amount", 0))            # 金额，单位分
        self.currency = data_json.get("currency") or currency or "USDT"
        self.notifyUrl = data_json.get("notifyUrl", "")
        self.returnUrl = data_json.get("returnUrl", "") or data_json.get("backUrl", "")
        self.clientIp = data_json.get("clientIp", "")
        self.extParam = data_json.get("extParam", "")
        # 支付方式编码
        self.payMethod = data_json.get("payMethod", "") or self.channel_data.get("payMethod", "")

    # ------------------------------------------------------------------ #
    # 内部工具
    # ------------------------------------------------------------------ #

    def _build_url(self, path: str) -> str:
        return self.base_url.rstrip("/") + "/" + path.lstrip("/")

    def _build_sign(self, params: Dict[str, Any]) -> str:
        """
        计算 MD5 签名（大写），规则与 FastAPI 示例一致：
            1. 过滤掉空值和 sign
            2. key 按 ASCII 排序
            3. 用 & 连接为 query string
            4. 末尾追加 &key=secret_key
        """
        # 过滤
        items = [
            (k, str(v))
            for k, v in params.items()
            if k != "sign" and v is not None and str(v) != ""
        ]
        items.sort(key=lambda kv: kv[0])
        base = "&".join(f"{k}={v}" for k, v in items)
        sign_str = f"{base}&key={self.secret_key}"
        import hashlib

        return hashlib.md5(sign_str.encode("utf-8")).hexdigest().upper()

    # ------------------------------------------------------------------ #
    # Payment: create / query
    # ------------------------------------------------------------------ #

    def create_payment_order(self) -> Dict[str, Any]:
        """
        通过本地 FastAPI (`/api/PH/pay/create`) 创建 USDT 收款订单。

        FastAPI 返回：
            {
                "code": 200,
                "data": {
                    "payUrl": "<tron address>",
                    "systemOrderId": "<invoice.id>"
                },
                "message": "success"
            }
        这里将其适配为统一结构，类似其它渠道。
        """
        _req_log: Dict[str, Any] = {
            "request_type": "post",
            "create_time": datetime.datetime.now(),
        }
        url = self._build_url("/api/PH/pay/create")
        _req_log["request_url"] = url

        # 将分转换为字符串金额（保留两位小数）
        amount_usdt = (self.amount or 0) / 100
        amount_str = f"{amount_usdt:.2f}"

        data = {
            "mchId": self.mch_id,
            "mchOrderId": self.orderId,
            "amount": amount_str,
            "payMethod": self.payMethod or "TRON_USDT",
            "notifyUrl": self.notifyUrl,
            "backUrl": self.returnUrl or None,
        }
        # 计算签名
        data["sign"] = self._build_sign(data)

        _req_log["request_data"] = json.dumps(data, ensure_ascii=False)

        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=10)
            _req_log["response_code"] = resp.status_code
            if resp.status_code != 200:
                _req_log["error_text"] = "HTTP error"
                _req_log["note"] = ""
                return {"status": False, "msg": "HTTP error", "log_dict": _req_log}

            resp_json = resp.json()
            _req_log["response_data"] = json.dumps(resp_json, ensure_ascii=False)
        except Exception as e:
            _req_log["response_code"] = 400
            _req_log["error_text"] = str(e)[:300]
            _req_log["note"] = "Request exception"
            return {"status": False, "msg": str(e)[:300], "log_dict": _req_log}

        # 解析返回
        if int(resp_json.get("code", 0)) != 200:
            msg = resp_json.get("message") or "create order failed"
            _req_log["error_text"] = msg
            _req_log["note"] = ""
            return {"status": False, "msg": msg, "log_dict": _req_log}

        data_node = resp_json.get("data") or {}
        pay_url = data_node.get("payUrl") or ""
        system_order_id = data_node.get("systemOrderId") or ""

        if not pay_url:
            _req_log["error_text"] = "no payUrl in response"
            _req_log["note"] = ""
            return {"status": False, "msg": "no payUrl in response", "log_dict": _req_log}

        _req_log["error_text"] = ""
        _req_log["note"] = ""

        return {
            "status": True,
            "msg": "",
            "log_dict": _req_log,
            "payUrl": pay_url,
            "channel_order_id": system_order_id,
        }

    def payment_order_query(self, order_id: str = "", channel_order_id: str = "", order_date: str = "") -> Dict[str, Any]:
        """
        通过本地 FastAPI (`/api/PH/pay/order/Query`) 查询订单状态。

        参数说明：
            order_id: 商户订单号（mchOrderId），即调用 create_payment_order 时传入的 orderId
            channel_order_id: 未使用（FastAPI 通过 mchOrderId 查询）
            order_date: 未使用

        FastAPI 请求参数：
            {
                "mchId": "1848",           # 商户ID
                "mchOrderId": "订单号",     # 商户订单号（与 create_payment_order 的 orderId 一致）
                "sign": "签名"
            }

        FastAPI 返回：
            {
                "code": 200,
                "data": {
                    "isPaid": 0/1,
                    "isGotReceipt": 0/1,
                    "amount": <float>,
                    "payAmount": <float>,
                    "costFee": <float>,
                    "createdAt": "...",
                    "paidAt": "...",
                    "backUrl": "..."
                },
                "message": "success"
            }
        """
        _req_log: Dict[str, Any] = {
            "request_type": "post",
            "create_time": datetime.datetime.now(),
        }
        url = self._build_url("/api/PH/pay/order/Query")
        _req_log["request_url"] = url

        mch_order_id = order_id or self.orderId
        if not mch_order_id:
            return {
                "status": False,
                "msg": "mchOrderId required",
                "log_dict": {"error_text": "mchOrderId required", "note": ""},
            }

        data = {
            "mchId": self.mch_id,
            "mchOrderId": mch_order_id,
        }
        data["sign"] = self._build_sign(data)
        _req_log["request_data"] = json.dumps(data, ensure_ascii=False)

        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=10)
            _req_log["response_code"] = resp.status_code
            if resp.status_code != 200:
                _req_log["error_text"] = "HTTP error"
                _req_log["note"] = ""
                return {"status": False, "msg": "HTTP error", "log_dict": _req_log}

            resp_json = resp.json()
            _req_log["response_data"] = json.dumps(resp_json, ensure_ascii=False)
        except Exception as e:
            _req_log["response_code"] = 400
            _req_log["error_text"] = str(e)[:300]
            _req_log["note"] = "Request exception"
            return {"status": False, "msg": str(e)[:300], "log_dict": _req_log}

        if int(resp_json.get("code", 0)) != 200:
            msg = resp_json.get("message") or "query failed"
            _req_log["error_text"] = msg
            _req_log["note"] = ""
            return {"status": False, "msg": msg, "log_dict": _req_log}

        data_node = resp_json.get("data") or {}
        is_paid = int(data_node.get("isPaid", 0))
        amount = float(data_node.get("amount") or 0.0)

        if is_paid == 1:
            pay_statu = self.SfOrderPayStatus.ispay
        else:
            # 这里简单区分已支付/未支付；如需更细状态，可使用 isGotReceipt 等字段
            pay_statu = self.SfOrderPayStatus.notpay

        _req_log["error_text"] = ""
        _req_log["note"] = ""

        return {
            "status": True,
            "msg": "",
            "log_dict": _req_log,
            "pay_info": {
                "pay_statu": pay_statu,
                "amount": amount,
            },
        }

    # ------------------------------------------------------------------ #
    # Balance
    # ------------------------------------------------------------------ #

    def get_balance(self) -> Dict[str, Any]:
        """
        余额接口占位实现。

        如果后续在 FastAPI 中实现类似 /api/PH/balance/query 接口，
        可以在这里通过 HTTP 调用并适配结果。
        目前先返回 0，避免影响其它功能。
        """
        log_dict: Dict[str, Any] = {
            "request_url": "",
            "request_type": "local",
            "request_data": "",
            "create_time": datetime.datetime.now(),
            "error_text": "",
            "note": "tron_usdt balance not implemented, return 0 by default",
        }
        return {"status": True, "msg": "", "balance": 0.0, "log_dict": log_dict}

    # ------------------------------------------------------------------ #
    # Payout (not implemented yet)
    # ------------------------------------------------------------------ #

    def create_payout_order(self):
        """
        代付（提现）暂未实现。
        如需支持，从 tron_payment 的 sweep/转账能力中封装。
        """
        raise NotImplementedError("tron_usdt payout is not implemented yet.")

    def payout_callback(self, request_data):
        raise NotImplementedError("tron_usdt payout callback is not implemented yet.")

    def payout_order_query(self, order_id, channel_order_id: str = "", order_date: str = ""):
        raise NotImplementedError("tron_usdt payout query is not implemented yet.")

    def payout_certificate(self, order_id):
        raise NotImplementedError("tron_usdt payout certificate is not implemented yet.")


