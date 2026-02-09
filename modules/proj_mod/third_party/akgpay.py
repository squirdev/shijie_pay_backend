import datetime
import hashlib
import json
import time
from typing import Any, Dict

import requests

from .baseCls import PayBaseCls


class AKGSignUtil:
    """签名工具类"""
    
    @staticmethod
    def build_query(params: Dict[str, Any]) -> str:
        """
        按照AKGPAY规则构建签名字符串
        1. 参数按ASCII码排序（字典序）
        2. sign和signType不参与签名
        3. 所有值转为字符串，空值用空字符串
        4. 格式：key1=value1&key2=value2...
        """
        items = []
        for k in sorted(params.keys()):
            # sign和signType不参与签名
            if k in ("sign", "signType"):
                continue
            v = params.get(k)
            # None或空值转为空字符串，其他转为str
            if v is None:
                v = ""
            else:
                v = str(v)
            items.append(f"{k}={v}")
        return "&".join(items)

    @staticmethod
    def get_sign(params: Dict[str, Any], secret_key: str) -> str:
        """生成MD5签名"""
        base = AKGSignUtil.build_query(params)
        # 按照文档：stringA + secretKey，不需要&key=前缀
        sign_str = f"{base}{secret_key}"
        return hashlib.md5(sign_str.encode("utf-8")).hexdigest()


class AKGPayCls(PayBaseCls):
    """AKG支付类"""
    
    default_base_url = "https://pkrapi.akgpay1.com"

    def __init__(self, channel_data: Dict[str, Any], data_json: Dict[str, Any] = None, currency: str = ""):
        super().__init__()
        data_json = data_json or {}
        self.channel_data = channel_data or {}

        # 商户信息
        self.mch_id = self.channel_data.get("mch_id") or self.channel_data.get("mchNo") or ""
        self.app_id = self.channel_data.get("app_id") or self.channel_data.get("appId") or ""
        self.secret_key = self.channel_data.get("secret_key") or ""
        self.base_url = self.channel_data.get("api_domain") or self.default_base_url

        # 通用订单字段
        self.orderId = data_json.get("orderId", "")              # 商户订单号
        self.amount = int(data_json.get("amount", 0))            # 金额，单位是分
        self.currency = data_json.get("currency") or currency    # 币种，比如PKR
        self.wayCode = data_json.get("wayCode", "")              # 支付方式代码
        self.notifyUrl = data_json.get("notifyUrl", "")
        self.clientIp = data_json.get("clientIp", "")
        self.transferDesc = data_json.get("transferDesc", "")
        self.channelExtra = data_json.get("channelExtra", "")
        self.extParam = data_json.get("extParam", "")

        # 代付收款人信息
        self.accountNo = data_json.get("accountNo", "")          # 必填
        self.accountName = data_json.get("accountName", "")      # 可选
        self.bankName = data_json.get("bankName", "")            # 可选

        # 支付相关字段
        self.payerKey = data_json.get("payerKey", "")
        self.subject = data_json.get("subject", "")
        self.body = data_json.get("body", "")
        self.returnUrl = data_json.get("returnUrl", "")
        self.expiredTime = data_json.get("expiredTime")          # 过期时间（秒），可选
        # submit方法会用到
        self.trxId = data_json.get("trxId", "")

    def _now_ms(self) -> int:
        """获取当前时间戳（毫秒）"""
        return int(time.time() * 1000)

    def _post_json(self, url: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """POST请求，JSON格式，统一日志结构"""
        _req_log = {
            "request_url": url,
            "request_type": "post",
            "request_data": json.dumps(data, ensure_ascii=False),
            "create_time": datetime.datetime.now(),
        }
        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=15)
            _req_log["response_code"] = resp.status_code
            if resp.status_code != 200:
                _req_log["error_text"] = "HTTP error"
                _req_log["note"] = ""
                return {"status": False, "msg": "HTTP error", "log_dict": _req_log}
            try:
                resp_json = resp.json()
            except Exception:
                _req_log["error_text"] = "Invalid JSON"
                _req_log["response_data"] = (resp.text or "")[:300]
                _req_log["note"] = ""
                return {"status": False, "msg": "Invalid JSON", "log_dict": _req_log}
            _req_log["response_data"] = json.dumps(resp_json, ensure_ascii=False)
            return {"status": True, "resp_json": resp_json, "log_dict": _req_log}
        except Exception as e:
            _req_log["response_code"] = 400
            _req_log["error_text"] = str(e)[:300]
            _req_log["note"] = "Request exception"
            return {"status": False, "msg": str(e)[:300], "log_dict": _req_log}

    def _sign_and_post(self, path: str, data: Dict[str, Any], path_param: str = "") -> Dict[str, Any]:
        """
        添加签名后POST请求
        如果path包含路径参数占位符（比如{mchOrderNo}），通过path_param传入
        """
        if path_param:
            path = path.format(mchOrderNo=path_param)
        url = self.base_url.rstrip("/") + "/" + path.lstrip("/")
        data["signType"] = "MD5"
        data["sign"] = AKGSignUtil.get_sign(data, self.secret_key)
        return self._post_json(url, data)

    def get_balance(self):
        """
        查询商户余额
        URL: /admin-api/payment/v1/balance/query
        必填参数：mchNo, appId, currency, reqTime, version, sign, signType
        成功时返回code=0
        """
        path = "/admin-api/payment/v1/balance/query"
        data = {
            "mchNo": self.mch_id,
            "appId": self.app_id,
            "currency": self.currency or "PKR",
            "reqTime": self._now_ms(),
            "version": "1.0",
        }
        res = self._sign_and_post(path, data)
        if not res.get("status"):
            return res
        
        print("SIGN RESULT:", res)
        resp_json = res["resp_json"]
        log_dict = res["log_dict"]
        if str(resp_json.get("code")) != "0":
            msg = resp_json.get("msg") or "balance query failed"
            log_dict["error_text"] = msg
            log_dict["note"] = ""
            return {"status": False, "msg": msg, "log_dict": log_dict}
        data_node = resp_json.get("data") or {}
        balance = data_node.get("balance")
        try:
            balance = float(balance)
        except Exception:
            log_dict["error_text"] = f"invalid balance: {balance}"
            log_dict["note"] = ""
            return {"status": False, "msg": "invalid balance", "log_dict": log_dict}
        log_dict["error_text"] = ""
        log_dict["note"] = ""
        return {"status": True, "msg": "", "balance": balance, "log_dict": log_dict}

    def create_payout_order(self):
        """
        创建代付订单
        URL: /admin-api/payment/v1/transfer/order/{mchOrderNo}
        """
        path = "/admin-api/payment/v1/transfer/order/{mchOrderNo}"
        data = {
            "mchNo": self.mch_id,
            "appId": self.app_id,
            "mchOrderNo": self.orderId,
            "wayCode": self.wayCode,
            "amount": self.amount,
            "currency": self.currency or "PKR",
            "accountNo": self.accountNo,
            "accountName": self.accountName,
            "bankName": self.bankName,
            "clientIp": self.clientIp,
            "transferDesc": self.transferDesc,
            "notifyUrl": self.notifyUrl,
            "channelExtra": self.channelExtra,
            "extParam": self.extParam,
            "reqTime": self._now_ms(),
            "version": "1.0",
        }
        res = self._sign_and_post(path, data, path_param=self.orderId)
        if not res.get("status"):
            return res
        resp_json = res["resp_json"]
        log_dict = res["log_dict"]
        if str(resp_json.get("code")) != "0":
            msg = resp_json.get("msg") or "payout create failed"
            log_dict["error_text"] = msg
            log_dict["note"] = ""
            return {"status": False, "msg": msg, "log_dict": log_dict}
        data_node = resp_json.get("data") or {}
        channel_order_id = data_node.get("transferId") or ""
        log_dict["error_text"] = ""
        log_dict["note"] = ""
        return {
            "status": True,
            "msg": "",
            "log_dict": log_dict,
            "order_info": {"channel_order_id": channel_order_id},
        }

    def payout_callback(self, request_data: Dict[str, Any]):
        """
        处理代付回调
        请求字段（form或json格式）：
        mchNo, appId, mchOrderNo, transferId, amount, currency, wayCode,
        status, accountNo, accountName, bankName, clientIp, transferDesc,
        channelOrderNo, extParam, remark, errCode, errMsg,
        createTime, successTime, reqTime, version, sign, signType
        成功时返回给网关："success"
        """
        data = dict(request_data or {})
        recv_sign = data.get("sign")
        if not recv_sign:
            return False, "missing sign"
        data.pop("sign", None)
        calc_sign = AKGSignUtil.get_sign(data, self.secret_key)
        if calc_sign != recv_sign:
            return False, "sign verify failed"

        status_val = data.get("status")
        try:
            status_val = int(status_val)
        except Exception:
            status_val = -1

        # 状态映射（根据文档调整，这里是猜测的）：
        # 2 => 成功；3 => 失败；其他 => 处理中
        if status_val == 2:
            statu = True
        elif status_val == 3:
            statu = False
        else:
            statu = False

        amount = data.get("amount")
        try:
            amount = float(amount)
        except Exception:
            amount = 0

        _data = {
            "msg": data.get("remark") or data.get("errMsg") or "",
            "amount": amount,
            "order_id": data.get("mchOrderNo") or "",
            "channel_order_id": data.get("transferId") or "",
            "statu": statu,
            "return_data": "success",
        }
        return True, _data

    def payout_order_query(self, order_id: str = "", channel_order_id: str = "", order_date: str = ""):
        """
        查询代付订单
        URL: /admin-api/payment/v1/transfer/query
        """
        path = "/admin-api/payment/v1/transfer/query"
        order_id = order_id or self.orderId
        data = {
            "mchNo": self.mch_id,
            "appId": self.app_id,
            "mchOrderNo": order_id,
            "transferId": channel_order_id or "",
            "reqTime": self._now_ms(),
            "version": "1.0",
        }
        res = self._sign_and_post(path, data)
        if not res.get("status"):
            return res
        resp_json = res["resp_json"]
        log_dict = res["log_dict"]
        if str(resp_json.get("code")) != "0":
            msg = resp_json.get("msg") or "payout query failed"
            log_dict["error_text"] = msg
            log_dict["note"] = ""
            return {"status": False, "msg": msg, "log_dict": log_dict}

        data_node = resp_json.get("data") or {}
        status_val = data_node.get("status")
        try:
            status_val = int(status_val)
        except Exception:
            status_val = -1

        # 状态映射（根据文档调整）：
        # 2 => 成功；3 => 失败；其他 => 处理中/未支付
        if status_val == 2:
            pay_statu = self.SfOrderPayStatus.ispay
        elif status_val == 3:
            pay_statu = self.SfOrderPayStatus.pay_failed
        else:
            pay_statu = self.SfOrderPayStatus.paying

        amount = data_node.get("amount") or 0
        try:
            amount = float(amount)
        except Exception:
            log_dict["error_text"] = "invalid amount"
            log_dict["note"] = ""
            return {"status": False, "msg": "invalid amount", "log_dict": log_dict}

        log_dict["error_text"] = ""
        log_dict["note"] = ""
        return {
            "status": True,
            "msg": "",
            "log_dict": log_dict,
            "pay_info": {"pay_statu": pay_statu, "amount": amount},
        }

    def create_payment_order(self):
        """
        创建支付（收款）订单
        URL: /admin-api/payment/v1/pay/order/{mchOrderNo}
        """
        path = "/admin-api/payment/v1/pay/order/{mchOrderNo}"
        data: Dict[str, Any] = {
            "mchNo": self.mch_id,
            "appId": self.app_id,
            "mchOrderNo": self.orderId,
            "wayCode": self.wayCode,
            "amount": self.amount,
            "currency": self.currency or "PKR",
            "clientIp": self.clientIp,
            "payerKey": self.payerKey,
            "subject": self.subject,
            "body": self.body,
            "notifyUrl": self.notifyUrl,
            "returnUrl": self.returnUrl,
            "expiredTime": self.expiredTime,
            "channelExtra": self.channelExtra,
            "extParam": self.extParam,
            "reqTime": self._now_ms(),
            "version": "1.0",
        }
        res = self._sign_and_post(path, data, path_param=self.orderId)
        if not res.get("status"):
            return res
        resp_json = res["resp_json"]
        log_dict = res["log_dict"]
        if str(resp_json.get("code")) != "0":
            msg = resp_json.get("msg") or "payment create failed"
            log_dict["error_text"] = msg
            log_dict["note"] = ""
            return {"status": False, "msg": msg, "log_dict": log_dict}
        data_node = resp_json.get("data") or {}
        pay_order_id = data_node.get("payOrderId") or ""
        pay_data_type = data_node.get("payDataType")
        pay_data = data_node.get("payData")
        log_dict["error_text"] = ""
        log_dict["note"] = ""
        return {
            "status": True,
            "msg": "",
            "log_dict": log_dict,
            "order_info": {
                "channel_order_id": pay_order_id,
                "payDataType": pay_data_type,
                "payData": pay_data,
            },
        }

    def payment_callback(self, request_data: Dict[str, Any]):
        """
        处理支付回调
        成功时返回给网关："success"
        """
        data = dict(request_data or {})
        recv_sign = data.get("sign")
        if not recv_sign:
            return False, "missing sign"
        data.pop("sign", None)
        calc_sign = AKGSignUtil.get_sign(data, self.secret_key)
        if calc_sign != recv_sign:
            return False, "sign verify failed"

        status_val = data.get("status")
        try:
            status_val = int(status_val)
        except Exception:
            status_val = -1

        # 状态映射（根据官方文档调整）：
        # 2 => 支付成功；3 => 失败；其他 => 未支付/处理中
        success = status_val == 2

        amount = data.get("realAmount") or data.get("amount") or 0
        try:
            amount = float(amount)
        except Exception:
            amount = 0

        _data = {
            "msg": data.get("remark") or data.get("errMsg") or "",
            "amount": amount,
            "order_id": data.get("mchOrderNo") or "",
            "channel_order_id": data.get("payOrderId") or "",
            "statu": success,
            "return_data": "success",
        }
        return True, _data

    def payment_order_query(self, order_id: str = "", channel_order_id: str = "", order_date: str = ""):
        """
        查询支付订单
        URL: /admin-api/payment/v1/pay/query
        """
        path = "/admin-api/payment/v1/pay/query"
        order_id = order_id or self.orderId
        data = {
            "mchNo": self.mch_id,
            "appId": self.app_id,
            "mchOrderNo": order_id,
            "payOrderId": channel_order_id or "",
            "reqTime": self._now_ms(),
            "version": "1.0",
        }
        res = self._sign_and_post(path, data)
        if not res.get("status"):
            return res
        resp_json = res["resp_json"]
        log_dict = res["log_dict"]
        if str(resp_json.get("code")) != "0":
            msg = resp_json.get("msg") or "payment query failed"
            log_dict["error_text"] = msg
            log_dict["note"] = ""
            return {"status": False, "msg": msg, "log_dict": log_dict}

        data_node = resp_json.get("data") or {}
        status_val = data_node.get("status")
        try:
            status_val = int(status_val)
        except Exception:
            status_val = -1

        # 状态映射：2=成功，3=失败，其他=支付中/未支付
        if status_val == 2:
            pay_statu = self.SfOrderPayStatus.ispay
        elif status_val == 3:
            pay_statu = self.SfOrderPayStatus.pay_failed
        else:
            pay_statu = self.SfOrderPayStatus.paying

        amount = data_node.get("realAmount") or data_node.get("amount") or 0
        try:
            amount = float(amount)
        except Exception:
            log_dict["error_text"] = "invalid amount"
            log_dict["note"] = ""
            return {"status": False, "msg": "invalid amount", "log_dict": log_dict}

        log_dict["error_text"] = ""
        log_dict["note"] = ""
        return {
            "status": True,
            "msg": "",
            "log_dict": log_dict,
            "pay_info": {"pay_statu": pay_statu, "amount": amount},
        }

    def submit_payment_order(self, pay_order_id: str = "", trx_id: str = ""):
        """
        提交支付数据（补单/提交水单等）
        URL: /admin-api/payment/v1/pay/submit
        """
        path = "/admin-api/payment/v1/pay/submit"
        pay_order_id = pay_order_id or self.trxId or ""
        if not pay_order_id:
            return {"status": False, "msg": "pay_order_id required"}
        trx_id = trx_id or self.trxId or ""
        if not trx_id:
            return {"status": False, "msg": "trx_id required"}

        data = {
            "mchNo": self.mch_id,
            "appId": self.app_id,
            "payOrderId": pay_order_id,
            "trxId": trx_id,
            "reqTime": self._now_ms(),
            "version": "1.0",
        }
        res = self._sign_and_post(path, data)
        if not res.get("status"):
            return res
        resp_json = res["resp_json"]
        log_dict = res["log_dict"]
        if str(resp_json.get("code")) != "0":
            msg = resp_json.get("msg") or "payment submit failed"
            log_dict["error_text"] = msg
            log_dict["note"] = ""
            return {"status": False, "msg": msg, "log_dict": log_dict}

        data_node = resp_json.get("data") or {}
        success = bool(data_node.get("success"))
        result = data_node.get("result")
        log_dict["error_text"] = ""
        log_dict["note"] = ""
        return {
            "status": True,
            "msg": "",
            "log_dict": log_dict,
            "submit_result": {
                "success": success,
                "result": result,
                "payOrderId": data_node.get("payOrderId"),
            },
        }
