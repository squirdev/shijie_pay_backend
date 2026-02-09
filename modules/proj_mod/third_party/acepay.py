import urllib.parse
import requests, json, datetime, urllib, hashlib, time
from .baseCls import PayBaseCls



class acepayCls(PayBaseCls):
    urlBase = 'https://api.acelink.cc'

    def __init__(self, channel_data, data_json={}):
        self.channel_data = channel_data
        self.mch_id = channel_data.get('mch_id')
        self.secret_key = channel_data.get('secret_key')
        self.secret_key2 = channel_data.get('secret_key2')

        self.orderId = data_json.get('orderId', '')
        self.amount = int(data_json.get('amount', 0))
        self.notifyUrl = data_json.get('notifyUrl', '')
        self.callbackUrl = data_json.get('callbackUrl', '') or 'https://www.google.com'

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

    def _generate_signature(self, data) -> str:
        """
        MD5 签名
        排除：signature / callbackUrl / extend
        """
        sign_data = {}

        for k, v in data.items():
            if k in ("signature", "callbackUrl", "extend"):
                continue
            sign_data[k] = "" if v is None else str(v)

        items = sorted(sign_data.items(), key=lambda x: x[0])
        query = "&".join(
            f"{k}={urllib.parse.quote_plus(str(v), encoding='utf-8').replace('~', '%7E')}" for k, v in items
        )
        raw = f"{query}{self.secret_key}"
        return hashlib.md5(raw.encode("utf-8")).hexdigest()

    def get_balance(self):
        _req_log = {}
        url = f'{self.urlBase}/balance/query'
        data = {
            "merchantNo": self.mch_id,
            "dateTime": time.strftime("%y%m%d%H%M%S", time.localtime()),
        }
        data["signature"] = self._generate_signature(data)
        _req_log['request_url'] = url
        _req_log['request_type'] = 'post'
        _req_log['request_data'] = json.dumps(data)
        _req_log['create_time'] = datetime.datetime.now()
        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=6)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '请求失败！', 'note': ''})
                return {'status': False, 'msg': '请求失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            if data_josn.get('code') not in [0, '0']:
                _req_log.update({'response_code': resp.status_code, 'error_text': data_josn.get("message"), 'note': ''})
                return {'status': False, 'msg': data_josn.get("message"), 'log_dict': _req_log}
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            parm_data = data_josn.get('data') or {}
            if not parm_data or 'available_balance' not in parm_data:
                _req_log.update({'error_text': '返回数据无余额参数！', 'note': ''})
                return {'status': False, 'msg': '返回数据无余额参数！', 'log_dict': _req_log}
            balance = parm_data.get('available_balance')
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
        url = self.urlBase + '/deposit/apply'
        data = {
            "merchantNo": self.mch_id,
            "merchantOrder": self.orderId,
            "channel": 'QRPH_GCASH',
            "amount": self.amount,
            "currency": "PHP",
            "dateTime": time.strftime("%y%m%d%H%M%S", time.localtime()),
            "payerName": '',
            "callbackUrl": self.notifyUrl,
            "extend": '',
        }
        data["signature"] = self._generate_signature(data)
        _req_log.update({
            'request_url': url,
            'request_type': 'post',
            'request_data': json.dumps(data),
            'create_time': datetime.datetime.now(),
        })
        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=10)
            data_josn = resp.json()
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': f'下单请求失败！{data_josn.get("message")}', 'note': ''})
                return {'status': False, 'msg': f'下单请求失败！{data_josn.get("message")}', 'log_dict': _req_log}
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('code') not in [0, '0']:
                _req_log.update({'error_text': f'{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("msg")}', 'log_dict': _req_log}
            parm_data = data_josn.get('data') or {}
            channel_order_id = parm_data.get('system_order_no') or ''
            payment_url = parm_data.get('url') or ''
            if not payment_url:
                _req_log.update({'error_text': f'下单失败！无支付地址！', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'payUrl': payment_url, 'channel_order_id':channel_order_id}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payment_callback(self, request_data):
        orderid = request_data.get('merchantOrder', '') or ''
        channel_order_id = request_data.get('orderNo', '') or ''
        amount = request_data.get('actual_amount', '') or ''
        signature = request_data.get('signature', '') or ''
        status = request_data.get('status', '') or ''

        request_data.pop('signature')
        _signature = self._generate_signature(request_data)
        if _signature != signature:
            return False, '签名验证失败！'
        try:
            ovalue = float(amount or 0)
        except:
            return False, '金额数据错误!'
        _data = {
            'amount': ovalue,
            'order_id': orderid,
            'channel_order_id': channel_order_id,
            'statu': True if str(status) in ['4', 4] else False,
            'return_data': 'success',
        }
        return True, _data

    def payment_order_query(self, order_id):
        url = self.urlBase + '/deposit/query'
        _req_log = {}
        data = {
            "merchantNo": self.mch_id,
            "merchantOrder": self.orderId,
            "dateTime": time.strftime("%y%m%d%H%M%S", time.localtime()),
        }
        data["signature"] = self._generate_signature(data)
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
            if data_josn.get('code') not in [0, '0']:
                _req_log.update({'error_text': f'{data_josn.get("message")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("message")}', 'log_dict': _req_log}
            data = data_josn.get('data') or {}
            _order_id = data.get('merchantOrder') or ''
            _channel_order_id = data.get('orderNo') or ''
            status = data.get('status') or ''
            amount = data.get('amount') or 0
            pay_amount = data.get('actual_amount') or 0
            signature = data.get('signature') or ''

            data.pop('signature')
            _signature = self._generate_signature(data)
            if _signature != signature:
                _req_log.update({'error_text': '签名验证失败！', 'note': ''})
                return {'status': False, 'msg': '签名验证失败！', 'log_dict': _req_log}
            try:
                amount = float(amount)
                pay_amount = float(pay_amount)
            except:
                _req_log.update({'error_text': '返回订单金额错误！', 'note': ''})
                return {'status': False, 'msg': '返回订单金额错误！', 'log_dict': _req_log}
            if _order_id != order_id:
                _req_log.update({'error_text': '返回订单号不一致！', 'note': ''})
                return {'status': False, 'msg': '返回订单号不一致！', 'log_dict': _req_log}

            pay_statu = self.SfOrderPayStatus.notpay
            if status in [4, '4']:
                pay_statu = self.SfOrderPayStatus.ispay

            pay_info = {
                'pay_statu': pay_statu, 'amount': amount, 'pay_amount': pay_amount
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '查询出错!','log_dict': _req_log}

    def create_payout_order(self):
        _req_log = {}
        url = f'{self.urlBase}/withdraw/apply'
        data = {
            "merchantNo": self.mch_id,
            "merchantOrder": self.orderId,
            "channel": 'BANK_CARD',
            "amount": self.amount,
            "currency": 'PHP',
            "bankCode": self.bankCode,
            "bankAccountName": self.username,
            "bankAccountNo": self.bankCardNumber,
            "bankBranch": 'GCASH',
            "dateTime": time.strftime("%y%m%d%H%M%S", time.localtime()),
            "callbackUrl": self.notifyUrl,
            "extend": '',
        }
        data["signature"] = self._generate_signature(data)
        _req_log.update({
            'request_url': url,
            'request_type': 'post',
            'request_data': json.dumps(data),
            'create_time': datetime.datetime.now(),
        })
        # try:
        resp = requests.post(url, json=data, headers=self.headers, timeout=10)
        data_josn = resp.json()
        if resp.status_code != 200:
            _req_log.update({'response_code': resp.status_code, 'error_text': f'{data_josn.get("message")}', 'note': ''})
            return {'status': False, 'msg': f'{data_josn.get("message")}', 'log_dict': _req_log}
        _req_log['response_code'] = resp.status_code
        _req_log['response_data'] = json.dumps(data_josn)
        if data_josn.get('code') not in [0, '0']:
            _req_log.update({'error_text': f'{data_josn.get("message") or "反馈下单失败！"}', 'note': ''})
            return {'status': False, 'msg': f'{data_josn.get("message") or "反馈下单失败！"}', 'log_dict': _req_log}
        data = data_josn.get('data')
        channel_order_id = data.get('system_order_no')
        order_info = {
            'channel_order_id': channel_order_id,
        }
        _req_log.update({'error_text': '', 'note': ''})
        return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log, 'order_info':order_info}
        # except Exception as e:
        #     _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
        #     return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payout_callback(self, request_data):
        orderid = request_data.get('merchantOrder', '') or ''
        channel_order_id = request_data.get('orderNo', '') or ''
        amount = request_data.get('amount', '') or ''
        info = request_data.get('message', '') or ''
        signature = request_data.get('signature', '') or ''
        status = request_data.get('status', '') or ''

        request_data.pop('signature')
        _signature = self._generate_signature(request_data)
        if _signature != signature:
            return False, '签名验证失败！'

        try:
            ovalue = float(amount or 0)
        except:
            return False, '金额数据错误!'
        _data = {
            'msg': info,
            'amount': ovalue,
            'order_id': orderid,
            'channel_order_id': channel_order_id,
            'statu': True if str(status) in ['4', 4] else False,
            'return_data': 'SUCCESS',
        }
        return True, _data

    # 最新
    def payout_order_query(self, order_id='', channel_order_id=''):
        url = f'{self.urlBase}/api/payment/query'
        _req_log = {}
        data = {
            "mch_no": self.mch_id,
            "mch_order_no": order_id,
        }
        data["signature"] = self._generate_signature(data)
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
            if data_josn.get('code') not in [0, '0']:
                _req_log.update({'error_text': f'{data_josn.get("message")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("message")}', 'log_dict': _req_log}
            data = data_josn.get('data') or {}
            _order_id = data.get('mch_order_no') or ''
            _channel_order_id = data.get('mch_order_no') or ''
            status = data.get('status') or ''
            amount = data.get('amount') or 0
            signature = data.get('signature') or ''

            data.pop('signature')
            _signature = self._generate_signature(data)
            if _signature != signature:
                _req_log.update({'error_text': '签名验证失败！', 'note': ''})
                return {'status': False, 'msg': '签名验证失败！', 'log_dict': _req_log}
            try:
                amount = float(amount)
            except:
                _req_log.update({'error_text': '返回订单金额错误！', 'note': ''})
                return {'status': False, 'msg': '返回订单金额错误！', 'log_dict': _req_log}
            if _order_id != order_id:
                _req_log.update({'error_text': '返回订单号不一致！', 'note': ''})
                return {'status': False, 'msg': '返回订单号不一致！', 'log_dict': _req_log}
            # 0:未支付，1：已支付，2：支付失败
            pay_statu = self.SfOrderPayStatus.notpay
            if status in [1, '1']:
                pay_statu = self.SfOrderPayStatus.ispay
            if status in [-1, '-1']:
                pay_statu = self.SfOrderPayStatus.pay_failed

            pay_info = {
                'pay_statu': pay_statu, 'amount': amount
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '查询出错!','log_dict': _req_log}


