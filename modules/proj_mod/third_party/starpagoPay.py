import requests, json, datetime, hashlib
from typing import Dict, Any
from .baseCls import PayBaseCls


class PayType:
    """代付类型"""
    GCASH = "Gcash"
    MAYA = "Maya"
    BANK = "Bank"


class RefCode:
    """业务状态码"""
    SUCCESS = "1"  # 成功
    FAILED = "2"  # 失败
    PROCESSING = "3"  # 处理中
    PENDING = "4"  # 待处理
    REJECTED = "5"  # 审核驳回
    REVIEWING = "6"  # 待审核
    NOT_EXIST = "7"  # 交易不存在
    UNKNOWN = "8"  # 未知状态



KEY_SIGN = "sign"
KEY_EXT = "extra"


class SignUtil:

    @staticmethod
    def create(app_secret: str, data: Dict[str, Any]) -> str | None:
        """
        生成签名（SHA-256）
        """
        origin_str = SignUtil.create_sign_str(app_secret, data)
        if not origin_str:
            return None
        return SignUtil.sha256(origin_str)

    @staticmethod
    def create_sign_str(app_secret: str, data: Dict[str, Any]) -> str:
        """
        生成待签名字符串
        """
        if not data:
            return ""

        keys = sorted(data.keys(), key=lambda x: str(x))

        parts = []
        for key in keys:
            value = data.get(key)

            if str(key) == KEY_EXT:
                value = SignUtil.parse_ext_info(value)

            if SignUtil.is_ignored_item(key, value):
                continue

            parts.append(f"{key}={value}")

        parts.append(f"key={app_secret}")
        return "&".join(parts)

    @staticmethod
    def is_ignored_item(key: Any, value: Any) -> bool:
        s_key = str(key).strip()

        if s_key == KEY_SIGN:
            return True

        if value is None:
            return True

        s_value = str(value).strip()
        return SignUtil.is_blank(s_value)

    @staticmethod
    def parse_ext_info(ext: Any) -> str | None:
        """
        extra 字段解析（Map -> key1=v1&key2=v2）
        """
        if not isinstance(ext, dict):
            return None

        if not ext:
            return None

        keys = sorted(ext.keys(), key=lambda x: str(x))

        parts = []
        for key in keys:
            value = ext.get(key)
            if SignUtil.is_blank(value):
                continue
            parts.append(f"{key}={value}")

        return "&".join(parts) if parts else None

    @staticmethod
    def sha256(text: str) -> str | None:
        return SignUtil.encrypt(text, "sha256")

    @staticmethod
    def sha512(text: str) -> str | None:
        return SignUtil.encrypt(text, "sha512")

    @staticmethod
    def encrypt(text: str, algorithm: str) -> str | None:
        if not text:
            return None

        hash_obj = hashlib.new(algorithm)
        hash_obj.update(text.encode("utf-8"))
        return hash_obj.hexdigest()

    @staticmethod
    def is_blank(value: Any) -> bool:
        if value is None:
            return True
        return str(value).strip() == ""



class starpagoPayCls(PayBaseCls):
    urlBase = 'https://ph.api.starpago.com'

    def __init__(self, channel_data, data_json={}, currency='PHP'):
        self.channel_data = channel_data
        self.mch_id = channel_data.get('mch_id')
        self.secret_key = channel_data.get('secret_key')

        self.orderId = data_json.get('orderId', '')
        self.amount = int(data_json.get('amount', 0))
        self.notifyUrl = data_json.get('notifyUrl', '')
        self.callbackUrl = data_json.get('callbackUrl', '') or 'https://shijiepay.cc'

        # 收款卡号
        self.bankCardNumber = data_json.get('payee_account', '')
        # 收款人姓名
        self.username = data_json.get('payee_owner', '')
        # 收款银行
        self.bankCode = data_json.get('bankCode', '')

        # 支付成功或超时跳转地址
        self.redirect = data_json.get('back_url', '')
        # 额外信息
        self.extra = data_json.get('extra', '')

        # 支付类型
        self.type = data_json.get('payMethod')
        # 国家
        self.currency = currency

    def verify_callback_signature(self, callback_data: Dict[str, Any]) -> bool:
        """
        验证回调签名

        Args:
            callback_data: 回调数据
        """
        # if "sign" not in callback_data:
        #     return False
        received_sign = callback_data.get('sign')
        callback_data.pop('sign')
        calculated_sign = SignUtil.create(self.secret_key, callback_data)
        return received_sign == calculated_sign

    def get_balance(self):
        _req_log = {}
        url = f'{self.urlBase}/api/v2/merchant/balance'
        sign_data = {"appId": self.mch_id}
        sign = SignUtil.create(self.secret_key, sign_data)
        data = {
            "appId": self.mch_id,
            "sign": sign,
        }
        _req_log['request_url'] = url
        _req_log['request_type'] = 'post'
        _req_log['request_data'] = json.dumps(data)
        _req_log['create_time'] = datetime.datetime.now()
        try:
            resp = requests.get(url, params=data, timeout=10)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '请求失败！', 'note': ''})
                return {'status': False, 'msg': '请求失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('code') != 0:
                _req_log.update({'error_text': f'{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("msg")}', 'log_dict': _req_log}
            parm_data = data_josn.get('data') or {}
            balance = parm_data.get('payoutValue')
            try:
                balance = float(balance)
            except Exception as e:
                _req_log.update({'error_text': f'余额数据错误！{str(e)}', 'note': ''})
                return {'status': False, 'msg': '余额数据错误！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'balance': balance}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': str(e)[:300], 'log_dict': _req_log}

    def create_payment_order(self):
        _req_log = {}
        url = f'{self.urlBase}/api/v2/payment/order/create'
        data = {
            "appId": self.mch_id,
            "merOrderNo": self.orderId,
            "notifyUrl": self.notifyUrl,
            "currency": self.currency,
            "amount": f"{self.amount:.2f}",
            "payMethod": self.type,
            "extra": {
                "email": "GEWGEWGE56464@google.com",
                "mobile": "26595656",
                "accountName": "ASDFGG15",
            }
        }
        data['sign'] = SignUtil.create(self.secret_key, data)
        _req_log.update({
            'request_url': url,
            'request_type': 'post',
            'request_data': json.dumps(data),
            'create_time': datetime.datetime.now(),
        })
        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=10)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '下单请求失败！', 'note': ''})
                return {'status': False, 'msg': '下单请求失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('code') != 0:
                _req_log.update({'error_text': f'{data_josn.get("error")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("error")}', 'log_dict': _req_log}

            data = data_josn.get('data') or {}
            params = data.get('params') or ''
            channel_order_id = data.get('orderNo') or ''
            payment_url = params.get('paymentLink') or ''
            if not payment_url:
                _req_log.update({'error_text': f'下单失败！无支付地址！', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'payUrl': payment_url, 'channel_order_id': channel_order_id}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payment_callback(self, request_data):
        orderid = request_data.get('merOrderNo', '') or ''
        status = request_data.get('orderStatus', '') or ''
        amt = request_data.get('amount', '') or ''

        if not self.verify_callback_signature(request_data):
            return False, '签名验证失败！'
        try:
            ovalue = float(amt or 0)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'msg': request_data.get('message') or '',
            'amount': ovalue,
            'order_id': orderid,
            'statu': True if status in [2, 3] else False,
            'return_data': 'success',
        }
        return True, _data

    # 最新
    def payment_order_query(self, order_id='', channel_order_id='', order_date=''):
        _req_log = {}
        url = f'{self.urlBase}/api/v2/payment/order/query'
        data = {
            "appId": self.mch_id,
            "merOrderNo": order_id,
        }
        data['sign'] = SignUtil.create(self.secret_key, data)
        _req_log.update({
            'request_url': url,
            'request_type': 'post',
            'request_data': json.dumps(data),
            'create_time': datetime.datetime.now(),
        })
        try:
            resp = requests.get(url, params=data, timeout=10)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '查询失败！', 'note': ''})
                return {'status': False, 'msg': '查询失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('code') != 0:
                _req_log.update({'error_text': f'{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("msg")}', 'log_dict': _req_log}
            data = data_josn.get('data') or ''
            status = data.get('orderStatus') or ''
            amount = data.get('amount') or 0
            to_order_id = data.get('merOrderNo') or ''

            if not self.verify_callback_signature(data):
                _req_log.update({'error_text': '签名验证失败！', 'note': ''})
                return {'status': False, 'msg': '签名验证失败！', 'log_dict': _req_log}
            try:
                amount = float(amount)
            except:
                _req_log.update({'error_text': '返回订单金额错误！', 'note': ''})
                return {'status': False, 'msg': '返回订单金额错误！', 'log_dict': _req_log}
            if to_order_id != order_id:
                _req_log.update({'error_text': '返回订单号不一致！', 'note': ''})
                return {'status': False, 'msg': '返回订单号不一致！', 'log_dict': _req_log}
            pay_statu = self.SfOrderPayStatus.notpay
            if status == [2, 3]:
                pay_statu = self.SfOrderPayStatus.ispay
            if status == [-1, -2, -3]:
                pay_statu = self.SfOrderPayStatus.pay_failed
            if status == [0, 1, -4]:
                pay_statu = self.SfOrderPayStatus.paying
            pay_info = {
                'pay_statu': pay_statu, 'amount': amount
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '查询出错!','log_dict': _req_log}

    def create_payout_order(self):
        _req_log = {}
        url = self.urlBase + '/api/v2/payout/order/create'
        data = {
            "appId": self.mch_id,
            "merOrderNo": self.orderId,
            "currency": self.currency,
            "amount": f"{self.amount:.2f}",
            "notifyUrl": self.notifyUrl,
            # "payMethod": "PH_DF_BANK",
            "extra": {
                "bankCode": self.bankCode,
                "accountNo": self.bankCardNumber,
                "accountName": self.username,
                "email": "GEWGEWGE56464@google.com",
                "mobile": "26595656",
            }
        }
        if self.bankCode in ['GCash', 'maya']:
            data['payMethod'] = 'PH_DF_WALLET'
        else:
            data['payMethod'] = 'PH_DF_BANK'

        data['sign'] = SignUtil.create(self.secret_key, data)
        _req_log.update({
            'request_url': url,
            'request_type': 'post',
            'request_data': json.dumps(data),
            'create_time': datetime.datetime.now(),
        })
        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=10)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '下单请求失败！', 'note': ''})
                return {'status': False, 'msg': '下单请求失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('code') != 0:
                _req_log.update({'error_text': f'{data_josn.get("error")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("error")}', 'log_dict': _req_log}

            orderStatus = data_josn.get('data').get('orderStatus')
            if orderStatus != 1:
                _req_log.update({'error_text': f'订单创建失败！', 'note': ''})
                return {'status': False, 'msg': f'订单创建失败！', 'log_dict': _req_log}

            channel_order_id = data_josn.get('orderNo') or ''
            order_info = {
                'channel_order_id': channel_order_id,
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log, 'order_info': order_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payout_callback(self, request_data):
        orderid = request_data.get('merOrderNo', '') or ''
        status = request_data.get('orderStatus', '') or ''
        amt = request_data.get('amount', '') or ''

        if not self.verify_callback_signature(request_data):
            return False, '签名验证失败！'
        try:
            amount = float(amt or 0)
        except:
            return False, 'ovalue: 数据错误!'

        _data = {
            'msg': request_data.get('message') or '',
            'amount': amount,
            'order_id': orderid,
            'statu': True if status in [2, 3] else False,
            'return_data': 'success',
        }
        return True, _data

    # def payout_order_query(self, order_id='', channel_order_id='', order_date=''):
    #     _req_log = {}
    #     url = self.urlBase + '/Payment_Trade_query.html'
    #     sign_data = {
    #         "appId": self.mch_id,
    #         "out_trade_no": order_id,
    #         "datetime": order_date
    #     }
    #     data['sign'] = SignUtil.create(self.secret_key, data)
    #
    #     data = {
    #         "mchid": self.mch_id,
    #         "out_trade_no": order_id,
    #         "datetime": order_date,
    #         "pay_md5sign": sign,
    #         "currency": self.currency
    #     }
    #     _req_log.update({
    #         'request_url': url,
    #         'request_type': 'post',
    #         'request_data': json.dumps(data),
    #         'create_time': datetime.datetime.now(),
    #     })
    #     try:
    #         self.headers.update({
    #             "Content-Type": "application/x-www-form-urlencoded"
    #         })
    #         resp = requests.post(url, data=data, headers=self.headers, timeout=10)
    #         if resp.status_code != 200:
    #             _req_log.update({'response_code': resp.status_code, 'error_text': '查询失败！', 'note': ''})
    #             return {'status': False, 'msg': '查询失败！', 'log_dict': _req_log}
    #         data_josn = resp.json()
    #         _req_log['response_code'] = resp.status_code
    #         _req_log['response_data'] = json.dumps(data_josn)
    #         if data_josn.get('status') != 'success':
    #             _req_log.update({'error_text': f'{data_josn.get("msg")}', 'note': ''})
    #             return {'status': False, 'msg': f'{data_josn.get("msg")}', 'log_dict': _req_log}
    #         to_order_id = data_josn.get('out_trade_no') or ''
    #         status = data_josn.get('refCode') or ''
    #         amount = data_josn.get('amount') or 0
    #         try:
    #             amount = float(amount)
    #         except:
    #             _req_log.update({'error_text': '返回订单金额错误！', 'note': ''})
    #             return {'status': False, 'msg': '返回订单金额错误！', 'log_dict': _req_log}
    #         if to_order_id != order_id:
    #             _req_log.update({'error_text': '返回订单号不一致！', 'note': ''})
    #             return {'status': False, 'msg': '返回订单号不一致！', 'log_dict': _req_log}
    #         pay_statu = self.SfOrderPayStatus.notpay
    #         if status == '1':
    #             pay_statu = self.SfOrderPayStatus.ispay
    #         if status == '2':
    #             pay_statu = self.SfOrderPayStatus.pay_failed
    #         if status == '3':
    #             pay_statu = self.SfOrderPayStatus.paying
    #         if status == '7':
    #             pay_statu = self.SfOrderPayStatus.not_exist
    #         pay_info = {
    #             'pay_statu': pay_statu, 'amount': amount
    #         }
    #         _req_log.update({'error_text': '', 'note': ''})
    #         return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}
    #     except Exception as e:
    #         _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
    #         return {'status': False, 'msg': '查询出错!','log_dict': _req_log}


