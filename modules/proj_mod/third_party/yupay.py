import requests, json, datetime, hashlib, time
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


class yuPayCls(PayBaseCls):
    urlBase = 'https://papi.yunpay.me'
    headers = {
        "User-Agent": "My User Agent 1.0",
        "Content-Type": "application/json"
    }

    def __init__(self, channel_data, data_json={}, currency='PH'):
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

    @staticmethod
    def _get_datetime() -> str:
        """获取当前时间 yyyy-MM-dd HH:mm:ss 格式"""
        return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def _get_date() -> str:
        """获取当前日期 yyyy-MM-dd 格式"""
        return datetime.datetime.now().strftime("%Y-%m-%d")

    @staticmethod
    def _generate_order_no() -> str:
        """生成商户订单号"""
        return datetime.datetime.now().strftime("%Y%m%d%H%M%S") + str(int(time.time() * 1000))[-6:]

    def verify_callback_signature(self, callback_data: Dict[str, Any]) -> bool:
        """
        验证回调签名

        Args:
            callback_data: 回调数据
        """
        # if "sign" not in callback_data:
        #     return False
        received_sign = callback_data.get('sign')
        calculated_sign = self._generate_signature(callback_data)
        return received_sign == calculated_sign

    def _generate_signature(self, params: Dict[str, Any], exclude_keys: list = None) -> str:
        """
        生成签名
        1. 排除 sign、pay_md5sign 和指定的 exclude_keys
        2. 过滤空值
        3. 按 ASCII 排序
        4. 拼接 key=value&key=value
        5. 末尾拼接 &key=密钥
        6. MD5 加密后转大写
        """
        exclude = {"sign", "pay_md5sign"}
        if exclude_keys:
            exclude.update(exclude_keys)

        filtered = {
            k: v for k, v in params.items()
            if k not in exclude and v is not None and v != ""
        }

        sorted_keys = sorted(filtered.keys())
        parts = [f"{k}={filtered[k]}" for k in sorted_keys]
        sign_str = "&".join(parts) + f"&key={self.secret_key}"
        return hashlib.md5(sign_str.encode("utf-8")).hexdigest().upper()

    def get_balance(self):
        _req_log = {}
        url = f'{self.urlBase}/Payment_Trade_balance.html'
        sign_data = {"mchid": self.mch_id}
        sign = self._generate_signature(sign_data)
        data = {
            "mchid": self.mch_id,
            "pay_md5sign": sign,
            "currency": self.currency
        }
        _req_log['request_url'] = url
        _req_log['request_type'] = 'post'
        _req_log['request_data'] = json.dumps(data)
        _req_log['create_time'] = datetime.datetime.now()
        try:
            self.headers.update({
                "Content-Type": "application/x-www-form-urlencoded"
            })
            resp = requests.post(url, data=data, headers=self.headers, timeout=10)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '请求失败！', 'note': ''})
                return {'status': False, 'msg': '请求失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            parm_data = data_josn.get('data') or {}
            if not data_josn.get('data') or data_josn.get('status') != 'success':
                _req_log.update({'error_text': f'{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("msg")}', 'log_dict': _req_log}
            balance = parm_data[0].get('balance')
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
        url = f'{self.urlBase}/Pay_Create_payinPHP.html'
        data = {
            "pay_memberid": self.mch_id,
            "pay_orderid": self.orderId,
            "pay_applydate": self._get_datetime(),
            "pay_bankcode": self.type,
            "pay_notifyurl": self.notifyUrl,
            "pay_callbackurl": self.callbackUrl,
            "pay_amount": self.amount,
            "pay_currency": self.currency,
            "pay_productname": "Payment"
        }
        data["pay_md5sign"] = self._generate_signature(data, ["pay_currency", "pay_productname"])
        _req_log.update({
            'request_url': url,
            'request_type': 'post',
            'request_data': json.dumps(data),
            'create_time': datetime.datetime.now(),
        })
        try:
            self.headers.update({
                "Content-Type": "application/x-www-form-urlencoded"
            })
            resp = requests.post(url, data=data, headers=self.headers, timeout=10)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '下单请求失败！', 'note': ''})
                return {'status': False, 'msg': '下单请求失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('status') != 'success':
                _req_log.update({'error_text': f'{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'下单失败：{data_josn.get("msg")}', 'log_dict': _req_log}

            payment_url = data_josn.get('H5_url') or ''
            channel_order_id = data_josn.get('out_trade_id') or ''
            if not payment_url:
                _req_log.update({'error_text': f'下单失败！无支付地址！', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'payUrl': payment_url, 'channel_order_id': channel_order_id}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payment_callback(self, request_data):
        orderid = request_data.get('orderid', '') or ''
        status = request_data.get('returncode', '') or ''
        amt = request_data.get('amount', '') or ''

        if not self.verify_callback_signature(request_data):
            return False, '签名验证失败！'
        try:
            ovalue = float(amt or 0)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'msg': request_data.get('msg') or '',
            'amount': ovalue,
            'order_id': orderid,
            'statu': True if str(status) == '00' else False,
            'return_data': 'OK',
        }
        return True, _data

    # 最新
    def payment_order_query(self, order_id='', channel_order_id='', order_date=''):
        _req_log = {}
        url = f'{self.urlBase}/Pay_Trade_query.html'
        sign_data = {
            "pay_memberid": self.mch_id,
            "pay_orderid": order_id,
            "pay_applydate": order_date,
        }
        sign = self._generate_signature(sign_data)
        data = {
            "pay_memberid": self.mch_id,
            "pay_orderid": order_id,
            "pay_applydate": order_date,
            "pay_md5sign": sign,
            "pay_currency": self.currency
        }
        _req_log.update({
            'request_url': url,
            'request_type': 'post',
            'request_data': json.dumps(data),
            'create_time': datetime.datetime.now(),
        })
        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=10)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '查询失败！', 'note': ''})
                return {'status': False, 'msg': '查询失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('status') != 'success':
                _req_log.update({'error_text': f'{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("msg")}', 'log_dict': _req_log}
            to_order_id = data_josn.get('out_trade_no') or ''
            status = data_josn.get('refCode') or ''
            amount = data_josn.get('amt') or 0
            try:
                amount = float(amount)
            except:
                _req_log.update({'error_text': '返回订单金额错误！', 'note': ''})
                return {'status': False, 'msg': '返回订单金额错误！', 'log_dict': _req_log}
            if to_order_id != order_id:
                _req_log.update({'error_text': '返回订单号不一致！', 'note': ''})
                return {'status': False, 'msg': '返回订单号不一致！', 'log_dict': _req_log}
            pay_statu = self.SfOrderPayStatus.notpay
            if status == '1':
                pay_statu = self.SfOrderPayStatus.ispay
            if status == '2':
                pay_statu = self.SfOrderPayStatus.pay_failed
            if status == '3':
                pay_statu = self.SfOrderPayStatus.paying
            if status == '7':
                pay_statu = self.SfOrderPayStatus.not_exist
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
        url = self.urlBase + '/Payment_CreateDF_payoutPHP.html'
        data = {
            "mchid": self.mch_id,
            "currency": self.currency,
            "out_trade_no": self.orderId,
            "money": self.amount,
            "bankcode": self.bankCode,
            "accountname": self.username,
            "cardnumber": self.bankCardNumber,
            "notifyurl": self.notifyUrl,
            "extends": '',
            "bankname": self.bankCode,
            # "type": PayType.GCASH,
        }
        if str(self.bankCode) in ['906', '907', '910']:
            data['type'] = PayType.GCASH
        elif str(self.bankCode) in ['908']:
            data['type'] = PayType.MAYA
        else:
            data['type'] = PayType.BANK

        data["pay_md5sign"] = self._generate_signature(data)
        _req_log.update({
            'request_url': url,
            'request_type': 'post',
            'request_data': json.dumps(data),
            'create_time': datetime.datetime.now(),
        })
        try:
            self.headers.update({
                "Content-Type": "application/x-www-form-urlencoded"
            })
            resp = requests.post(url, data=data, headers=self.headers, timeout=10)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '下单请求失败！', 'note': ''})
                return {'status': False, 'msg': '下单请求失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('status') != 'success':
                _req_log.update({'error_text': f'{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("msg")}', 'log_dict': _req_log}

            channel_order_id = data_josn.get('transaction_id') or ''
            order_info = {
                'channel_order_id': channel_order_id,
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log, 'order_info': order_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payout_callback(self, request_data):
        orderid = request_data.get('orderid') or ''
        status = request_data.get('returncode', '') or ''
        amount = request_data.get('amount', '') or ''

        if not self.verify_callback_signature(request_data):
            return False, '签名验证失败！'
        try:
            amount = float(amount or 0)

        except:
            return False, 'amount: 数据错误!'

        _data = {
            'msg': request_data.get('msg') or '',
            'amount': amount,
            'order_id': orderid,
            'statu': True if str(status) == '00' else False,
            'return_data': 'OK',
        }
        return True, _data

    # 最新
    def payout_order_query(self, order_id='', channel_order_id='', order_date=''):
        _req_log = {}
        url = self.urlBase + '/Payment_Trade_query.html'
        sign_data = {
            "mchid": self.mch_id,
            "out_trade_no": order_id,
            "datetime": order_date
        }
        sign = self._generate_signature(sign_data)

        data = {
            "mchid": self.mch_id,
            "out_trade_no": order_id,
            "datetime": order_date,
            "pay_md5sign": sign,
            "currency": self.currency
        }
        _req_log.update({
            'request_url': url,
            'request_type': 'post',
            'request_data': json.dumps(data),
            'create_time': datetime.datetime.now(),
        })
        try:
            self.headers.update({
                "Content-Type": "application/x-www-form-urlencoded"
            })
            resp = requests.post(url, data=data, headers=self.headers, timeout=10)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '查询失败！', 'note': ''})
                return {'status': False, 'msg': '查询失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('status') != 'success':
                _req_log.update({'error_text': f'{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("msg")}', 'log_dict': _req_log}
            to_order_id = data_josn.get('out_trade_no') or ''
            status = data_josn.get('refCode') or ''
            amount = data_josn.get('amount') or 0
            try:
                amount = float(amount)
            except:
                _req_log.update({'error_text': '返回订单金额错误！', 'note': ''})
                return {'status': False, 'msg': '返回订单金额错误！', 'log_dict': _req_log}
            if to_order_id != order_id:
                _req_log.update({'error_text': '返回订单号不一致！', 'note': ''})
                return {'status': False, 'msg': '返回订单号不一致！', 'log_dict': _req_log}
            pay_statu = self.SfOrderPayStatus.notpay
            if status == '1':
                pay_statu = self.SfOrderPayStatus.ispay
            if status == '2':
                pay_statu = self.SfOrderPayStatus.pay_failed
            if status == '3':
                pay_statu = self.SfOrderPayStatus.paying
            if status == '7':
                pay_statu = self.SfOrderPayStatus.not_exist
            pay_info = {
                'pay_statu': pay_statu, 'amount': amount
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '查询出错!','log_dict': _req_log}


