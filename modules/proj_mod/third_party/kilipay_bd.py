"""
KiliPay BD (Bangladesh) Sandbox Implementation
New implementation for sandbox environment: https://sandbox-api.kilipayment.com/bd-pay
API Documentation: http://apidoc.kilipayment.com/web/#/652399984
"""
import datetime
import hashlib
import json
import time
from typing import Any, Dict

import requests

from .baseCls import PayBaseCls


class KiliPayBDSignUtil:
    """KiliPay BD签名工具类"""
    
    @staticmethod
    def build_query(params: Dict[str, Any]) -> str:
        """
        按照KiliPay BD规则构建签名字符串
        1. 过滤空值和sign字段
        2. 参数按key排序（字典序）
        3. 拼接格式：key1=value1key2=value2（无&连接符）
        4. 所有值转为字符串
        """
        # 过滤空值和sign字段
        filtered_params = {k: v for k, v in params.items() 
                          if v is not None and v != '' and k != 'sign'}
        
        # 按key排序
        sorted_keys = sorted(filtered_params.keys())
        
        # 拼接字符串: key1=value1key2=value2（无&连接符）
        sign_str = ''.join([f"{k}={str(filtered_params[k])}" for k in sorted_keys])
        
        return sign_str
    
    @staticmethod
    def get_sign(params: Dict[str, Any], secret_key: str) -> str:
        """生成MD5签名（小写）"""
        base = KiliPayBDSignUtil.build_query(params)
        # 拼接密钥：stringA + secretKey
        sign_str = f"{base}{secret_key}"
        # MD5加密并转小写
        return hashlib.md5(sign_str.encode("utf-8")).hexdigest().lower()


class KiliPayBDCls(PayBaseCls):
    """
    KiliPay BD (Bangladesh) 支付类 - 沙箱环境
    
    沙箱测试环境:
    - API地址: https://sandbox-api.kilipayment.com/bd-pay
    - 商户号: 9223731691
    - 后台地址: https://sandbox-business.kilipayment.com/admin/login
    - API文档: http://apidoc.kilipayment.com/web/#/652399984
    """
    
    default_base_url = "https://sandbox-api.kilipayment.com/bd-pay"
    
    def __init__(self, channel_data: Dict[str, Any], data_json: Dict[str, Any] = None, currency: str = ""):
        super().__init__()
        data_json = data_json or {}
        self.channel_data = channel_data or {}
        
        # 商户信息
        self.mch_id = self.channel_data.get("mch_id") or self.channel_data.get("merchantNo") or ""
        self.secret_key = self.channel_data.get("secret_key") or ""
        self.base_url = self.channel_data.get("api_domain") or self.default_base_url
        
        # 通用订单字段
        self.orderId = data_json.get("orderId", "")              # 商户订单号
        self.amount = int(data_json.get("amount", 0))            # 金额，单位是分
        self.currency = data_json.get("currency") or currency    # 币种
        self.notifyUrl = data_json.get("notifyUrl", "")
        self.callbackUrl = data_json.get("callbackUrl") or data_json.get("returnUrl") or ""
        
        # 代付收款人信息
        self.accountNo = data_json.get("accountNo") or data_json.get("payee_account") or ""      # 收款卡号
        self.accountName = data_json.get("accountName") or data_json.get("payee_owner") or ""     # 收款人姓名
        self.bankName = data_json.get("bankName") or data_json.get("bankCode") or ""             # 收款银行
        
        # 支付相关字段
        self.payType = data_json.get("payType") or data_json.get("payMethod") or ""               # 支付类型
        self.returnUrl = data_json.get("returnUrl") or self.callbackUrl
        self.extra = data_json.get("extra", "")
        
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
            # KiliPay需要在header中添加merchantNo
            headers = self.headers.copy()
            headers["merchantNo"] = self.mch_id
            
            resp = requests.post(url, json=data, headers=headers, timeout=15)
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
    
    def _sign_and_post(self, path: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        添加签名后POST请求
        """
        url = self.base_url.rstrip("/") + "/" + path.lstrip("/")
        data["sign"] = KiliPayBDSignUtil.get_sign(data, self.secret_key)
        return self._post_json(url, data)
    
    def get_balance(self):
        """
        查询商户余额
        URL: /v1/kilipayBD/queryBalance
        Header: merchantNo (required)
        Request Body: timestamp, sign
        Success: code = "0000"
        """
        path = "/v1/kilipayBD/queryBalance"
        data = {
            "timestamp": str(self._now_ms()),
        }
        res = self._sign_and_post(path, data)
        if not res.get("status"):
            return res
        
        resp_json = res["resp_json"]
        log_dict = res["log_dict"]
        
        # KiliPay BD返回格式：{"code": "0000", "success": true, "data": {"availableAmount": 1000}}
        code = resp_json.get("code")
        if code != "0000":
            msg = resp_json.get("msg") or resp_json.get("message") or "余额查询失败"
            log_dict["error_text"] = msg
            log_dict["note"] = ""
            return {"status": False, "msg": msg, "log_dict": log_dict}
        
        data_node = resp_json.get("data") or {}
        balance = data_node.get("availableAmount")
        if balance is None:
            log_dict["error_text"] = "返回数据无余额参数"
            log_dict["note"] = ""
            return {"status": False, "msg": "返回数据无余额参数", "log_dict": log_dict}
        
        try:
            balance = float(balance)
        except Exception:
            log_dict["error_text"] = f"余额数据错误: {balance}"
            log_dict["note"] = ""
            return {"status": False, "msg": "余额数据错误", "log_dict": log_dict}
        
        log_dict["error_text"] = ""
        log_dict["note"] = ""
        return {"status": True, "msg": "", "balance": balance, "log_dict": log_dict}
    
    def create_payment_order(self):
        """
        创建支付（收款）订单
        URL: /v1/kilipay/payIn 或 /v1/kilipay/paymentLink
        """
        # QRPH类型使用paymentLink，其他使用payIn
        if self.payType == "QRPH":
            path = "/v1/kilipay/paymentLink"
        else:
            path = "/v1/kilipay/payIn"
        
        data = {
            "tradeNo": self.orderId,
            "amount": self.amount,
            "notifyUrl": self.notifyUrl,
            "returnUrl": self.returnUrl or self.callbackUrl,
            "timestamp": str(self._now_ms()),
            "payType": self.payType,
        }
        
        res = self._sign_and_post(path, data)
        if not res.get("status"):
            return res
        
        resp_json = res["resp_json"]
        log_dict = res["log_dict"]
        
        # KiliPay返回格式：{"code": "0000", "msg": "success", "data": {...}}
        code = resp_json.get("code")
        if code not in ["0000", 0, "0"]:
            msg = resp_json.get("msg") or resp_json.get("message") or "下单失败"
            log_dict["error_text"] = msg
            log_dict["note"] = ""
            return {"status": False, "msg": msg, "log_dict": log_dict}
        
        data_node = resp_json.get("data") or {}
        if self.payType == "QRPH":
            payment_url = data_node.get("paymentLink") or ""
        else:
            payment_url = data_node.get("paymentInfo") or ""
        
        channel_order_id = data_node.get("kiliTradeNo") or ""
        
        if not payment_url:
            log_dict["error_text"] = "下单失败！无支付地址"
            log_dict["note"] = ""
            return {"status": False, "msg": "下单失败！无支付地址", "log_dict": log_dict}
        
        log_dict["error_text"] = ""
        log_dict["note"] = ""
        return {
            "status": True,
            "msg": "",
            "log_dict": log_dict,
            "payUrl": payment_url,
            "channel_order_id": channel_order_id,
        }
    
    def payment_callback(self, request_data: Dict[str, Any]):
        """
        处理支付回调
        成功时返回给网关："OK"
        """
        data = dict(request_data or {})
        recv_sign = data.get("sign")
        if not recv_sign:
            return False, "missing sign"
        
        # 移除sign进行验证
        data.pop("sign", None)
        calc_sign = KiliPayBDSignUtil.get_sign(data, self.secret_key)
        if calc_sign != recv_sign:
            return False, "签名验证失败"
        
        order_id = data.get("tradeNo") or ""
        channel_order_id = data.get("kiliTradeNo") or ""
        status = data.get("status") or ""
        amount = data.get("amount") or 0
        
        try:
            amount = float(amount)
        except Exception:
            return False, "金额数据错误"
        
        # 状态判断：0000表示成功
        success = str(status) in ["0000", "0"]
        
        _data = {
            "msg": data.get("message") or data.get("msg") or "",
            "amount": amount,
            "order_id": order_id,
            "channel_order_id": channel_order_id,
            "statu": success,
            "return_data": "OK",
        }
        return True, _data
    
    def create_payout_order(self):
        """
        创建代付订单
        URL: /v1/kilipay/payOut
        """
        path = "/v1/kilipay/payOut"
        data = {
            "tradeNo": self.orderId,
            "amount": self.amount,
            "accountName": self.accountName,
            "bankName": self.bankName,
            "bankNumber": self.accountNo,
            "notifyUrl": self.notifyUrl,
            "timestamp": str(self._now_ms()),
        }
        
        res = self._sign_and_post(path, data)
        if not res.get("status"):
            return res
        
        resp_json = res["resp_json"]
        log_dict = res["log_dict"]
        
        # KiliPay返回格式：{"code": "0000", "msg": "success", "data": {...}}
        code = resp_json.get("code")
        if code not in ["0000", 0, "0"]:
            msg = resp_json.get("msg") or resp_json.get("message") or "下单失败"
            log_dict["error_text"] = msg
            log_dict["note"] = ""
            return {"status": False, "msg": msg, "log_dict": log_dict}
        
        data_node = resp_json.get("data") or {}
        # 检查data中的status字段
        status = data_node.get("status")
        if status not in ["0000", "0015"]:
            desc = data_node.get("desc") or data_node.get("message") or "下单失败"
            log_dict["error_text"] = desc
            log_dict["note"] = ""
            return {"status": False, "msg": desc, "log_dict": log_dict}
        
        channel_order_id = data_node.get("kiliTradeNo") or ""
        log_dict["error_text"] = ""
        log_dict["note"] = ""
        return {
            "status": True,
            "msg": "下单成功",
            "log_dict": log_dict,
            "order_info": {"channel_order_id": channel_order_id},
        }
    
    def payout_callback(self, request_data: Dict[str, Any]):
        """
        处理代付回调
        成功时返回给网关："OK"
        """
        data = dict(request_data or {})
        recv_sign = data.get("sign")
        if not recv_sign:
            return False, "missing sign"
        
        # 移除sign进行验证
        data.pop("sign", None)
        calc_sign = KiliPayBDSignUtil.get_sign(data, self.secret_key)
        if calc_sign != recv_sign:
            return False, "签名验证失败"
        
        order_id = data.get("tradeNo") or ""
        channel_order_id = data.get("kiliTradeNo") or ""
        status = data.get("status") or ""
        amount = data.get("amount") or 0
        message = data.get("message") or data.get("msg") or ""
        
        try:
            amount = float(amount)
        except Exception:
            return False, "金额数据错误"
        
        # 状态判断：0000表示成功
        success = str(status) in ["0000", "0"]
        
        _data = {
            "msg": message,
            "amount": amount,
            "order_id": order_id,
            "channel_order_id": channel_order_id,
            "statu": success,
            "return_data": "OK",
        }
        return True, _data
    
    def payment_order_query(self, order_id: str = "", channel_order_id: str = "", order_date: str = ""):
        """
        查询支付订单
        URL: /v1/kilipay/queryOrder
        """
        path = "/v1/kilipay/queryOrder"
        order_id = order_id or self.orderId
        data = {
            "tradeNo": order_id,
            "timestamp": str(self._now_ms()),
        }
        
        res = self._sign_and_post(path, data)
        if not res.get("status"):
            return res
        
        resp_json = res["resp_json"]
        log_dict = res["log_dict"]
        
        code = resp_json.get("code")
        if code not in ["0000", 0, "0"]:
            msg = resp_json.get("msg") or "订单查询失败"
            log_dict["error_text"] = msg
            log_dict["note"] = ""
            return {"status": False, "msg": msg, "log_dict": log_dict}
        
        data_node = resp_json.get("data") or {}
        status = data_node.get("status") or ""
        amount = data_node.get("amount") or 0
        
        try:
            amount = float(amount)
        except Exception:
            log_dict["error_text"] = "金额数据错误"
            log_dict["note"] = ""
            return {"status": False, "msg": "金额数据错误", "log_dict": log_dict}
        
        # 状态映射：0000=成功，其他=失败或处理中
        if str(status) in ["0000", "0"]:
            pay_statu = self.SfOrderPayStatus.ispay
        else:
            pay_statu = self.SfOrderPayStatus.pay_failed
        
        log_dict["error_text"] = ""
        log_dict["note"] = ""
        return {
            "status": True,
            "msg": "",
            "log_dict": log_dict,
            "pay_info": {"pay_statu": pay_statu, "amount": amount},
        }
    
    def payout_order_query(self, order_id: str = "", channel_order_id: str = "", order_date: str = ""):
        """
        查询代付订单
        URL: /v1/kilipay/queryOrder
        """
        path = "/v1/kilipay/queryOrder"
        order_id = order_id or self.orderId
        data = {
            "tradeNo": order_id,
            "timestamp": str(self._now_ms()),
        }
        
        res = self._sign_and_post(path, data)
        if not res.get("status"):
            return res
        
        resp_json = res["resp_json"]
        log_dict = res["log_dict"]
        
        code = resp_json.get("code")
        if code not in ["0000", 0, "0"]:
            msg = resp_json.get("msg") or "订单查询失败"
            log_dict["error_text"] = msg
            log_dict["note"] = ""
            return {"status": False, "msg": msg, "log_dict": log_dict}
        
        data_node = resp_json.get("data") or {}
        status = data_node.get("status") or ""
        amount = data_node.get("amount") or 0
        
        try:
            amount = float(amount)
        except Exception:
            log_dict["error_text"] = "金额数据错误"
            log_dict["note"] = ""
            return {"status": False, "msg": "金额数据错误", "log_dict": log_dict}
        
        # 状态映射：0000=成功，0015=处理中，其他=失败
        if str(status) in ["0000", "0"]:
            pay_statu = self.SfOrderPayStatus.ispay
        elif str(status) in ["0015"]:
            pay_statu = self.SfOrderPayStatus.paying
        else:
            pay_statu = self.SfOrderPayStatus.pay_failed
        
        log_dict["error_text"] = ""
        log_dict["note"] = ""
        return {
            "status": True,
            "msg": "",
            "log_dict": log_dict,
            "pay_info": {"pay_statu": pay_statu, "amount": amount},
        }

