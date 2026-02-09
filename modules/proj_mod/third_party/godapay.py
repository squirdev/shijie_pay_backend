import requests, json, datetime, time
from .baseCls import PayBaseCls



class godapayCls(PayBaseCls):
    urlBase = 'https://api.godapay.club'

    def __init__(self, channel_data, data_json={}):
        self.channel_data = channel_data
        self.mch_id = channel_data.get('mch_id')
        self.secret_key = channel_data.get('secret_key')

        self.orderId = data_json.get('orderId', '')
        self.amount = int(data_json.get('amount', 0))
        self.notifyUrl = data_json.get('notifyUrl', '')
        self.callbackUrl = data_json.get('callbackUrl', '') or ''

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
        url = self.urlBase + '/pay/balance'
        timestamp = str(int(time.time() * 1000))
        data = {
            "timestamp": timestamp,
            "merchantId": self.mch_id,
        }
        data["signature"] = self.md5_generate_sign(data, self.secret_key, sign_k='key', is_upper=True)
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
            parm_data = data_josn.get('data')
            if 'balance' not in parm_data[0]:
                _req_log.update({'error_text': '返回数据无余额参数！', 'note': ''})
                return {'status': False, 'msg': '返回数据无余额参数！', 'log_dict': _req_log}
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
        url = self.urlBase + '/pay/order/create'
        data = {
            "orderNo": self.orderId,
            "merchantId": self.mch_id,
            "amount": self.amount,
            "payType": self.type,
            "returnUrl": self.notifyUrl,
            "successUrl": self.callbackUrl,
        }
        data['signature'] = self.md5_generate_sign(data, self.secret_key, sign_k='key',is_upper=True)
        _req_log.update({
            'request_url': url,
            'request_type': 'post',
            'request_data': json.dumps(data),
            'create_time': datetime.datetime.now(),
        })
        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=6)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '下单请求失败！', 'note': ''})
                return {'status': False, 'msg': '下单请求失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('code') not in [0, '0']:
                _req_log.update({'error_text': f'三方下单失败：{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'三方下单失败：{data_josn.get("msg")}', 'log_dict': _req_log}
            parm_data = data_josn.get('data') or {}
            payment_url = parm_data.get('payUrl') or ''
            channel_order_id = parm_data.get('platformOrderNo') or ''
            if not payment_url:
                _req_log.update({'error_text': f'下单失败！无支付地址！', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'payUrl': payment_url, 'channel_order_id': channel_order_id}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payment_callback(self, request_data):
        orderid = request_data.get('orderNo', '') or ''
        channel_order_id = request_data.get('platformOrderNo', '') or ''
        statu = request_data.get('status', '') or ''
        amount = request_data.get('amount', '') or 0
        signature = request_data.get('signature', '') or ''
        for k in ['signature',]:
            if k in request_data:
                request_data.pop(k)
        _sgin = self.md5_generate_sign(request_data, self.secret_key, sign_k='key')
        if _sgin != signature:
            return False, '签名验证失败！'
        try:
            ovalue = float(amount or 0)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'amount': ovalue,
            'order_id': orderid,
            'channel_order_id': channel_order_id,
            'statu': True if str(statu) in ['1', 1] else False,
            'return_data': 'SUCCESS',
        }
        return True, _data

    def payment_order_query(self, order_id):
        _req_log = {}
        url = self.urlBase + '/pay/order/query'
        data = {
            "orderNo": self.orderId,
            "merchantId": self.mch_id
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
            if data_josn.get('code') not in [0, '0']:
                if 'unpaid' in {data_josn.get("msg")}:
                    _req_log.update({'error_text': '', 'note': ''})
                    return {'status': True, 'msg': '查询成功！订单未支付', 'log_dict': _req_log}
                _req_log.update({'error_text': f'查询失败！{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': '查询失败！{data_josn.get("msg")}', 'log_dict': _req_log}

            data = data_josn.get('data') or ''
            status = data.get('status') or ''
            amount = data.get('amount') or 0
            order_id = data.get('orderNo') or ''
            channel_order_id = data.get('platformOrderNo') or ''
            signature = data.get('signature') or ''

            for k in ['signature', ]:
                if k in data:
                    data.pop(k)
            _sgin = self.md5_generate_sign(data, self.secret_key, sign_k='key')
            if _sgin != signature:
                _req_log.update({'error_text': f'签名验证失败!', 'note': ''})
                return {'status': False, 'msg': '签名验证失败！', 'log_dict': _req_log}
            try:
                amount = float(amount or 0)
            except:
                _req_log.update({'error_text': f'查询数据，金额错误！', 'note': ''})
                return {'status': False, 'msg': '查询数据，金额错误！', 'log_dict': _req_log}
            pay_info = {
                'pay_statu': 1 if status in [1, '1'] else 0, 'amount': amount, 'order_id': order_id, 'channel_order_id': channel_order_id,
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '查询出错!','log_dict': _req_log}

    def create_payout_order(self):
        _req_log = {}
        url = self.urlBase + '/apply/create'
        data = {
            "merchantId": self.mch_id,
            "outOrderNo": self.orderId,
            "amount": self.amount,
            "param": self.bankCode,
            "userName": self.username,
            "account": self.bankCardNumber,
            "returnUrl": self.notifyUrl
        }
        if self.bankCode in ['GCASH', 'PAYMAYA', 'GRABPAY', 'COINS', 'Gotyme', 'NAGAD', 'BKASH']:
            data['bankType'] = self.bankCode
        else:
            data['bankType'] = "instapay"
            data['param'] = self.bankCode
        data['signature'] = self.md5_generate_sign(data, self.secret_key, sign_k='key')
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
            if data_josn.get('code') not in [0, '0']:
                _req_log.update({'error_text': f'{data_josn.get("msg") or "反馈下单失败！"}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("msg") or "反馈下单失败！"}', 'log_dict': _req_log}
            data = data_josn.get('data')
            channel_order_id = data['platformOrderNo']
            order_info = {
                'channel_order_id': channel_order_id
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log, 'order_info': order_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payout_callback(self, request_data):
        orderid = request_data.get('outOrderNo', '') or ''
        channel_order_id = request_data.get('platformOrderNo', '') or ''
        statu = request_data.get('status', '') or ''
        amount = request_data.get('amount', '') or 0
        signature = request_data.get('signature', '') or ''
        message = request_data.get('message', '') or ''
        for k in ['signature',]:
            if k in request_data:
                request_data.pop(k)
        _sgin = self.md5_generate_sign(request_data, self.secret_key, sign_k='key')
        if _sgin != signature:
            return False, '签名验证失败！'
        try:
            amount = float(amount or 0)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'msg': message,
            'amount': amount,
            'order_id': orderid,
            'channel_order_id': channel_order_id,
            'statu': True if str(statu) in ['1', 1] else False,
            'return_data': 'SUCCESS',
        }
        return True, _data


