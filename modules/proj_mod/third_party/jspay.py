import requests, json, datetime
from .baseCls import PayBaseCls



class JsPayCls(PayBaseCls):
    urlBase = 'https://api.jspay.xyz'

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
        url = 'https://api.jspay.xyz/v1/balance'
        data = {
            'merchant_id': self.mch_id,
        }
        data['sign'] = self.md5_generate_sign(data, self.secret_key, 'key', is_upper=True)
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
            if data_josn.get('code') != 0:
                _msg = data_josn.get('msg') or '返回余额失败！'
                _req_log.update({'response_code': resp.status_code, 'error_text': _msg, 'note': ''})
                return {'status': False, 'msg': _msg, 'log_dict': _req_log}
            parm_data = data_josn.get('data') or {}
            if 'balance' not in parm_data:
                _req_log.update({'error_text': '返回数据无余额参数！', 'note': ''})
                return {'status': False, 'msg': '返回数据无余额参数！', 'log_dict': _req_log}
            balance = parm_data.get('balance')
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
        url = 'https://api.jspay.xyz/v1/order'
        data = {
            'merchant_id': self.mch_id,
            'out_order_number': self.orderId,
            'amount': self.amount,
            'gate_id': '10024',
            'notify_url': self.notifyUrl,
        }
        data['sign'] = self.md5_generate_sign(data, self.secret_key, sign_k='key', is_upper=True)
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
                _req_log.update({'error_text': f'下单失败！{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            parm_data = data_josn.get('data') or {}
            payment_url = parm_data.get('pay_url') or ''
            status = parm_data.get('status') or ''
            order_number = parm_data.get('order_number') or ''
            if status != 2:
                _req_log.update({'error_text': f'下单失败！{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            if not payment_url:
                _req_log.update({'error_text': f'下单失败！无支付地址！', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'payUrl': payment_url, 'channel_order_id': order_number}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payment_callback(self, request_data):
        order_id = request_data.get('out_order_number', '') or ''
        channel_order_id = request_data.get('order_number', '') or ''
        amount = request_data.get('amount', '') or 0
        status = request_data.get('status', '') or ''
        sign = request_data.get('sign', '') or ''
        if 'sign' in request_data:
            request_data.pop('sign')

        _sgin = self.md5_generate_sign(request_data, self.secret_key, sign_k='key', is_upper=True)
        if _sgin != sign:
            return False, '签名验证失败！'

        try:
            amount = float(amount or 0)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'amount': amount,
            'order_id': order_id,
            'statu': True if str(status) in ['2', 2] else False,
            'return_data': 'success',
        }
        return True, _data

    def payment_order_query(self, order_id):
        _req_log = {}
        url = self.urlBase + '/pay/query'
        data = {
            'parter': self.mch_id,
            'orderid': order_id,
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
            if data_josn.get('code') not in [200, '200']:
                if 'unpaid' in {data_josn.get("msg")}:
                    _req_log.update({'error_text': '', 'note': ''})
                    return {'status': True, 'msg': '查询成功！订单未支付', 'log_dict': _req_log}
                _req_log.update({'error_text': f'查询失败！{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': '查询失败！', 'log_dict': _req_log}

            price = data_josn.get('price') or ''
            pay_info = {
                'pay_statu': 1 if price else 0, 'amount': price, 'order_id': '',
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '查询出错!','log_dict': _req_log}

    def create_payout_order(self):
        _req_log = {}
        url = 'https://api.jspay.xyz/v1/payout'
        data = {
            'merchant_id': self.mch_id,
            'out_order_number': self.orderId,
            'amount': self.amount,
            'gate_id': '10024',
            'name': self.username,
            'account': self.bankCardNumber,
            'bankCode': self.bankCode,
            'notify_url': self.notifyUrl,
        }
        data['sign'] = self.md5_generate_sign(data, self.secret_key, sign_k='key', is_upper=True)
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
                _req_log.update({'error_text': f'下单失败！{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            parm_data = data_josn.get('data') or {}
            channel_order_id = parm_data.get('order_number') or ''
            status = parm_data.get('status') or ''
            if status != 2:
                _req_log.update({'error_text': f'下单失败！{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            order_info = {
                'channel_order_id': channel_order_id,
            }
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log, 'order_info': order_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payout_callback(self, request_data):
        order_id = request_data.get('out_order_number', '') or ''
        channel_order_id = request_data.get('order_number', '') or ''
        status = request_data.get('status', '') or ''
        amount = request_data.get('amount', '') or 0
        info = request_data.get('info', '') or ''
        sign = request_data.get('sign', '') or ''

        kk = {}
        for k,v in request_data.items():
            if 'sign' == k:
                continue
            if not v or not str(v).strip():
                continue
            kk[k] = v

        _sgin = self.md5_generate_sign(kk, self.secret_key, sign_k='key', is_upper=True)
        if _sgin != sign:
            return False, '签名验证失败！'
        try:
            ovalue = float(amount or 0)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'msg': info,
            'amount': ovalue,
            'order_id': order_id,
            'channel_order_id': channel_order_id,
            'statu': True if str(status) in ['2', 2] else False,
            'return_data': 'success',
        }
        return True, _data


