import requests, json, datetime, hashlib, time
from typing import Dict, Any
from .baseCls import PayBaseCls



class SignUtil:

    @staticmethod
    def build_query(params: Dict[str, str]) -> str:
        """
        参数排序并拼接成 query 字符串
        排除 sign，值为空的不参与
        """
        items = []
        for key in sorted(params.keys()):
            value = params.get(key)
            if key != "sign" and value:
                items.append(f"{key}={value}")
        return "&".join(items)

    @staticmethod
    def get_sign(params: Dict[str, str], key: str) -> str:
        """
        生成 MD5 签名（小写）
        """
        query_str = f"{SignUtil.build_query(params)}&key={key}"
        md5 = hashlib.md5()
        md5.update(query_str.encode("utf-8"))
        return md5.hexdigest()



class h88PayCls(PayBaseCls):
    urlBase = 'https://pay.h88pay.com'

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
        received_sign = callback_data.get('sign')
        callback_data.pop('sign')
        calculated_sign = SignUtil.get_sign(callback_data, self.secret_key)
        return received_sign == calculated_sign

    def get_balance(self):
        _req_log = {}
        url = f'{self.urlBase}/proxy/order/balance'
        data = {
            "merchant_id": self.mch_id,
            "time": int(time.time()),
        }
        data['sign'] = SignUtil.get_sign(data, self.secret_key)
        _req_log['request_url'] = url
        _req_log['request_type'] = 'post'
        _req_log['request_data'] = json.dumps(data)
        _req_log['create_time'] = datetime.datetime.now()
        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=10)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '请求失败！', 'note': ''})
                return {'status': False, 'msg': '请求失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('status') == 0:
                _req_log.update({'error_text': f'{data_josn.get("info")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("info")}', 'log_dict': _req_log}
            parm_data = data_josn.get('data') or {}
            balance = parm_data.get('balance')
            try:
                balance = float(balance)
            except Exception as e:
                _req_log.update({'error_text': f'余额数据错误！{str(e )}', 'note': ''})
                return {'status': False, 'msg': '余额数据错误！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'balance': balance}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': str(e)[:300], 'log_dict': _req_log}

    def create_payment_order(self):
        _req_log = {}
        url = f'{self.urlBase}/pay/order'
        data = {
            "merchant_id": self.mch_id,
            "order_no": self.orderId,
            "pay_type": self.type,
            "amount": self.amount,
            "notify_url": self.notifyUrl,
            "return_type": 'json',
            "client_ip": '47.237.77.53',
        }
        data['sign'] = SignUtil.get_sign(data, self.secret_key)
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
            if data_josn.get('status') != 1:
                _req_log.update({'error_text': f'{data_josn.get("info")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("info")}', 'log_dict': _req_log}

            data = data_josn.get('data') or {}
            channel_order_id = data.get('orderNo') or ''
            payment_url = data.get('url') or ''
            if not payment_url:
                payment_url = data.get('pay_url') or ''
            if not payment_url:
                _req_log.update({'error_text': f'下单失败！无支付地址！', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'payUrl': payment_url, 'channel_order_id': channel_order_id}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payment_callback(self, request_data):
        orderid = request_data.get('order_no', '') or ''
        channel_order_id = request_data.get('trade_no', '') or ''
        status = request_data.get('state', '') or ''
        amt = request_data.get('money', '') or ''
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
            'channel_order_id': channel_order_id,
            'statu': True if status == '1' else False,
            'return_data': 'success',
        }
        return True, _data

    # 最新
    def payment_order_query(self, order_id='', channel_order_id='', order_date=''):
        _req_log = {}
        url = f'{self.urlBase}/pay/order/trade'
        data = {
            "merchant_id": self.mch_id,
            "order_no": order_id,
        }
        data['sign'] = SignUtil.get_sign(data, self.secret_key)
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
            if data_josn.get('status') != 1:
                _req_log.update({'error_text': f'{data_josn.get("info")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("info")}', 'log_dict': _req_log}

            data = data_josn.get('data') or ''
            status = data.get('state') or ''
            amount = data.get('money') or 0
            to_order_id = data.get('order_no') or ''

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

            if status == 1:
                pay_statu = self.SfOrderPayStatus.ispay
            elif status == 0:
                pay_statu = self.SfOrderPayStatus.notpay
            else:
                pay_statu = self.SfOrderPayStatus.pay_failed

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
        url = self.urlBase + '/proxy/order'
        data = {
            "merchant_id": self.mch_id,
            "order_no": self.orderId,
            "bank_id": self.bankCode,
            "bank_number": self.bankCardNumber,
            "amount": self.amount,
            "notify_url": self.notifyUrl,
            "realname": self.username,
        }
        data['sign'] = SignUtil.get_sign(data, self.secret_key)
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
            if data_josn.get('status') != 1:
                _req_log.update({'error_text': f'{data_josn.get("info")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("info")}', 'log_dict': _req_log}

            print('data_josn:', data_josn)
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
        orderid = request_data.get('order_no', '') or ''
        status = request_data.get('state', '') or ''
        amount = request_data.get('amount', '') or ''
        channel_order_id = request_data.get('trade_no', '') or ''
        if not self.verify_callback_signature(request_data):
            return False, '签名验证失败！'
        try:
            amount = float(amount or 0)
        except:
            return False, 'ovalue: 数据错误!'

        _data = {
            'msg': request_data.get('remark') or '',
            'amount': amount,
            'order_id': orderid,
            'channel_order_id': channel_order_id,
            'statu': True if status == '2' else False,
            'return_data': 'success',
        }
        return True, _data

    # 最新
    def payout_order_query(self, order_id='', channel_order_id='', order_date=''):
        _req_log = {}
        url = self.urlBase + '/proxy/order/trade'
        data = {
            "merchant_id": self.mch_id,
            "order_no": order_id,
        }
        data['sign'] = SignUtil.get_sign(data, self.secret_key)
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
            if data_josn.get('status') != 1:
                _req_log.update({'error_text': f'{data_josn.get("info")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("info")}', 'log_dict': _req_log}

            data = data_josn.get('data') or {}
            to_order_id = data.get('order_no') or ''
            status = data.get('state') or ''
            amount = data.get('amount') or 0
            try:
                amount = float(amount)
            except:
                _req_log.update({'error_text': '返回订单金额错误！', 'note': ''})
                return {'status': False, 'msg': '返回订单金额错误！', 'log_dict': _req_log}
            if to_order_id != order_id:
                _req_log.update({'error_text': '返回订单号不一致！', 'note': ''})
                return {'status': False, 'msg': '返回订单号不一致！', 'log_dict': _req_log}

            if status == 0:
                pay_statu = self.SfOrderPayStatus.paying
            elif status == 1:
                pay_statu = self.SfOrderPayStatus.paying
            elif status == -1:
                pay_statu = self.SfOrderPayStatus.paying
            elif status == 2:
                pay_statu = self.SfOrderPayStatus.ispay
            elif status == -2:
                pay_statu = self.SfOrderPayStatus.pay_failed
            else:
                pay_statu = self.SfOrderPayStatus.not_exist
            pay_info = {
                'pay_statu': pay_statu, 'amount': amount
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '查询出错!','log_dict': _req_log}


