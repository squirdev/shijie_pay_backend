import requests, json, datetime, hashlib, shortuuid
from .baseCls import PayBaseCls



class colaPayCls(PayBaseCls):
    urlBase = 'https://awsphpay.colapayments.com'

    def __init__(self, channel_data, data_json={}):
        self.channel_data = channel_data
        self.mch_id = channel_data.get('mch_id')
        self.secret_key = channel_data.get('secret_key')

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

    def get_balance(self):
        _req_log = {}
        url = self.urlBase + '/payment/payout/getPayOutAmount'
        data = {
            "merchantId": self.mch_id,
        }
        data['sign'] = self.md5_generate_sign(data, self.secret_key, sign_k='key')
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
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            parm_data = data_josn.get('data') or {}
            if 'payOutAmount' not in parm_data:
                _req_log.update({'error_text': '返回数据无余额参数！', 'note': ''})
                return {'status': False, 'msg': '返回数据无余额参数！', 'log_dict': _req_log}
            balance = parm_data.get('payOutAmount')
            try:
                balance = float(balance)
            except Exception as e:
                _req_log.update({'error_text': f'余额数据错误！{str(e)}', 'note': ''})
                return {'status': False, 'msg': f'余额数据错误！{str(e)}', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'balance': balance}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': str(e)[:300], 'log_dict': _req_log}

    def create_payment_order(self):
        _req_log = {}
        url = f'{self.urlBase}/payment/phpayin/order'
        data = {
            'userId': self.mch_id,
            'orderID': self.orderId,
            'amount': self.amount,
            'email': shortuuid.uuid(),
            'phone': shortuuid.uuid(),
            'username': shortuuid.uuid(),
            'method': self.type,
            'appName': shortuuid.uuid(),
            'merchantId': self.mch_id,
            'notifyUrl': self.notifyUrl,
            'callBackUrl': self.callbackUrl or '',
        }
        _cc = {
            'userId': self.mch_id,
            'orderID': self.orderId,
            'amount': self.amount,
            'email': data.get('email'),
            'phone': data.get('phone'),
            'username': data.get('username'),
            'method': self.type,
            'appName': data.get('appName'),
            'merchantId': self.mch_id,
        }
        data['sign'] = self.md5_generate_sign(_cc, self.secret_key, sign_k='key')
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
                _req_log.update({'response_code': resp.status_code, 'error_text': f'下单请求失败！{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'下单请求失败！{data_josn.get("msg")}', 'log_dict': _req_log}
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('code') not in [0, '0']:
                _req_log.update({'error_text': f'下单失败！{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'下单失败！{data_josn.get("msg")}', 'log_dict': _req_log}
            parm_data = data_josn.get('data') or {}
            channel_order_id = parm_data.get('platformOrderId') or ''
            payment_url = parm_data.get('link') or ''
            if not payment_url:
                _req_log.update({'error_text': f'下单失败！无支付地址！', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'payUrl': payment_url, 'channel_order_id':channel_order_id}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payment_callback(self, request_data):
        orderId = request_data.get('orderId', '') or ''
        channel_order_id = request_data.get('transId', '') or ''
        amount = request_data.get('amount', '') or ''
        status = request_data.get('status', '') or ''
        sign = request_data.get('sign', '') or ''
        if 'sign' in request_data:
            request_data.pop('sign')
        if 'reason' in request_data:
            request_data.pop('reason')
        _sign = self.md5_generate_sign(request_data, self.secret_key, sign_k='key', is_upper=True)
        if sign != _sign:
            return False, '签名验证失败！'
        try:
            ovalue = float(amount or 0)
        except:
            return False, '金额数据错误!'
        _data = {
            'amount': ovalue,
            'order_id': orderId,
            'channel_order_id': channel_order_id,
            'statu': True if str(status) in ['SUCCESS'] else False,
            'return_data': 'success',
        }
        return True, _data

    def create_payout_order(self):
        _req_log = {}
        url = f'{self.urlBase}/payment/phpayout/order'
        data = {
            'orderID': self.orderId,
            'userId': self.mch_id,
            'email': shortuuid.uuid(),
            'phone': shortuuid.uuid(),
            'username': self.username,
            'amount': self.amount,
            'account': self.bankCardNumber,
            'bank': self.bankCode,
            'merchantId': self.mch_id,
            'notifyUrl': self.notifyUrl,
        }
        _cc = {
            'orderID': self.orderId,
            'userId': self.mch_id,
            'email': data.get('email'),
            'phone': data.get('phone'),
            'username': self.username,
            'amount': self.amount,
            'account': self.bankCardNumber,
            'bank': self.bankCode,
            'merchantId': self.mch_id,
        }
        data['sign'] = self.md5_generate_sign(_cc, self.secret_key, sign_k='key')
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
                _req_log.update({'response_code': resp.status_code, 'error_text': f'下单请求失败！{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'下单请求失败！{data_josn.get("msg")}', 'log_dict': _req_log}
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('code') not in [0, '0']:
                _req_log.update({'error_text': f'{data_josn.get("msg") or "反馈下单失败！"}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("msg") or "反馈下单失败！"}', 'log_dict': _req_log}
            data = data_josn.get('data')
            channel_order_id = data.get('transId')
            order_info = {
                'channel_order_id': channel_order_id,
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log, 'order_info':order_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payout_callback(self, request_data):
        orderid = request_data.get('orderId', '') or ''
        channel_order_id = request_data.get('transId', '') or ''
        amount = request_data.get('amount', '') or ''
        info = request_data.get('reason', '') or ''
        sign = request_data.get('sign', '') or ''
        status = request_data.get('status', '') or ''
        if 'sign' in request_data:
            request_data.pop('sign')
        if 'reason' in request_data:
            request_data.pop('reason')
        _sign = self.md5_generate_sign(request_data, self.secret_key, sign_k='key', is_upper=True)
        if sign != _sign:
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
            'statu': True if str(status) in ['SUCCESS'] else False,
            'return_data': 'success',
        }
        return True, _data


