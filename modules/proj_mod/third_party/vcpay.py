import requests, json, datetime, hashlib, shortuuid
from .baseCls import PayBaseCls



class vcpayCls(PayBaseCls):
    apiHost = 'https://ph.vcpay.org'

    def __init__(self, channel_data, data_json={}):
        self.channel_data = channel_data
        self.mch_id = channel_data.get('mch_id')
        self.mch_account = channel_data.get('mch_account')
        self.secret_key = channel_data.get('secret_key')
        self.country = channel_data.get('country')

        self.orderId = data_json.get('orderId', '')
        self.amount = int(data_json.get('amount', 0))
        self.notifyUrl = data_json.get('notifyUrl', '')
        self.callbackUrl = data_json.get('callbackUrl', '') or 'https://shijiepay.vip'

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

    def generate_signature(self, data: dict, secret: str) -> str:
        """
        生成 VcPay 签名

        :param data: 请求参数字典（不含 sign 字段）
        :param app_key: 分配给商户的 APP_KEY
        :return: 签名字符串（大写MD5）
        """
        # 1. 排除为空的字段、code 和 msg（针对回调）
        filtered_data = {k: v for k, v in data.items() if v not in [None, '', ' '] and k not in ['code', 'msg', 'sign']}

        # 2. ASCII 字典序排序
        sorted_items = sorted(filtered_data.items())

        # 3. 拼接为 key=value&key2=value2...
        stringA = '&'.join(f"{k}={v}" for k, v in sorted_items)

        # 4. 拼接 APP_KEY
        stringSignTemp = f"{stringA}&key={secret}"

        # 5. 进行 MD5 运算并转为大写
        md5_hash = hashlib.md5(stringSignTemp.encode('utf-8')).hexdigest().upper()

        return md5_hash

    def get_balance(self):
        _req_log = {}
        url = '/pay/balance'
        url = self.apiHost + url
        data = {
            'app_id': self.mch_id,
            'nonce_str': shortuuid.uuid(),
        }
        data['sign'] = self.generate_signature(data, self.secret_key)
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
            if data_josn.get('code') != '200':
                _req_log.update({'response_code': resp.status_code, 'error_text': '余额获取失败！', 'note': ''})
                return {'status': False, 'msg': '请求失败！', 'log_dict': _req_log}

            balance = data_josn.get('balance') or 0
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'balance': balance}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': str(e)[:300], 'log_dict': _req_log}

    def create_payment_order(self):
        '''
            {
                'code': '200', 'msg': 'success', 'sign': 'F9AFB8D681D4A9F752F656C3F18DB882',
                'app_id': '1234567890000000', 'nonce_str': '56535f2152dd44869afb0ebb308b08d5',
                'trade_no': '1000000000000000000', 'trade_type': 'PHT001', 'out_trade_no': 'R78754286987591308136',
                'pay_url': 'https://ph.vcpay.org/test', 'trade_state': 0,
                'order_amount': 10000, 'order_fee': 0, 'notify_url': 'https://api.shijiepay.vip/api/pay/callback/Gpq4w9yxhVv3Dc9dwsPbHz'
            }
        '''
        url = '/pay/save'
        url = self.apiHost + url
        data = {
            "app_id": self.mch_id,
            'nonce_str': shortuuid.uuid(),
            'trade_type': self.type,
            'order_amount': self.amount * 100,
            'out_trade_no': self.orderId,
            'notify_url': self.notifyUrl,
            'back_url': self.callbackUrl,
        }
        data['sign'] = self.generate_signature(data, self.secret_key)
        _req_log = {}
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
            if data_josn.get('code') != '200':
                _req_log.update({'error_text': f'下单失败！{data_josn.get("message") or ""}', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}

            payment_url = data_josn.get('pay_url') or ''
            channel_order_id = data_josn.get('trade_no') or ''
            if not payment_url:
                _req_log.update({'error_text': f'下单失败！无支付地址！', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}

            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'payUrl': payment_url, 'channel_order_id': channel_order_id}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payment_order_query(self, order_id):
        _req_log = {}
        url = '/pay/query'
        url = self.apiHost + url
        data = {
            'app_id': self.mch_id,
            'nonce_str': shortuuid.uuid(),
            'out_trade_no': order_id,
        }
        data['sign'] = self.generate_signature(data, self.secret_key)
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
            if data_josn.get('code') != '200':
                _req_log.update({'error_text': f'查询失败！{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': '查询失败！', 'log_dict': _req_log}

            merchantOrderNo = data_josn.get('out_trade_no') or ''
            status = data_josn.get('trade_state') or ''
            amount = data_josn.get('order_amount') or 0
            pay_statu = 0
            if str(status) == '1':
                pay_statu = 1
            try:
                amount = round(amount / 100, 2)
            except:
                _req_log.update({'error_text': f'查询失败！返回金额错误', 'note': ''})
                return {'status': False, 'msg': '查询失败！返回金额错误！', 'log_dict': _req_log}

            pay_info = {
                'pay_statu': pay_statu, 'amount': amount, 'order_id': merchantOrderNo,
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '查询出错!','log_dict': _req_log}

    def payment_callback(self, request_data):
        orderid = request_data.get('out_trade_no', '') or ''
        status = request_data.get('trade_state', '') or ''
        amount = request_data.get('order_amount', '')
        sign = request_data.get('sign', '') or ''
        _sgin = self.generate_signature(request_data, self.secret_key)
        if _sgin != sign:
            return False, '签名验证失败！'
        try:
            amount = round(float(amount or 0) / 100, 2)
        except:
            return False, '金额错误!'

        _data = {
            'amount': amount,
            'order_id': orderid,
            'statu': True if str(status) == '1' else False,
            'return_data': 'success',
        }
        return True, _data

    def create_payout_order(self):
        _req_log = {}
        url = '/wd/save'
        url = self.apiHost + url
        data = {
            'app_id': self.mch_id,
            'nonce_str': shortuuid.uuid(),
            'trade_type': 'PHT001',
            'order_amount': self.amount * 100,
            'out_trade_no': self.orderId,
            'notify_url': self.notifyUrl,
            'bank_code': self.bankCode,
            'bank_owner': self.username,
            'bank_account': self.bankCardNumber,
            'bank_attach': '',
            'identity_type': 'PHONE',
            'identity': '9876543210',
        }
        data['sign'] = self.generate_signature(data, self.secret_key)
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
            if data_josn.get('code') != '200':
                _req_log.update({'error_text': f'{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("msg")}', 'log_dict': _req_log}


            channel_order_id = data_josn.get('trade_no')
            order_info = {
                'channel_order_id': channel_order_id,
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log, 'order_info': order_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payout_callback(self, request_data):
        orderid = request_data.get('out_trade_no', '') or ''
        amount = request_data.get('order_amount', '') or ''
        status = request_data.get('trade_state', '') or ''
        sign = request_data.get('sign', '') or ''
        _sgin = self.generate_signature(request_data, self.secret_key)
        if _sgin != sign:
            return False, '签名验证失败！'
        try:
            amount = round(float(amount or 0) / 100, 2)
        except:
            return False, '金额错误!'
        _data = {
            'msg': request_data.get('msg') or '',
            'amount': amount,
            'order_id': orderid,
            'statu': True if str(status)== '1' else False,
            'return_data': 'success',
        }
        return True, _data

    def payout_order_query(self, order_id):
        _req_log = {}
        url = '/api/open/flex/order/payment/get'
        url = self.apiHost + url
        data = {
            'merchantNo': self.mch_account,
            'merchantOrderNo': order_id,
        }
        data['sign'] = self.generate_signature(data, self.secret_key)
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
            if not data_josn.get('success'):
                _req_log.update({'error_text': f'查询失败！{data_josn.get("message")}', 'note': ''})
                return {'status': False, 'msg': '查询失败！', 'log_dict': _req_log}

            p_data = data_josn.get('data') or ''
            merchantOrderNo = p_data.get('merchantOrderNo') or ''
            status = p_data.get('status') or ''
            amount = p_data.get('amount') or 0
            pay_statu = 0
            if status == 'PAID':
                pay_statu = 1
            try:
                amount = round(amount / 100, 2)
            except:
                _req_log.update({'error_text': f'查询失败！返回金额错误', 'note': ''})
                return {'status': False, 'msg': '查询失败！返回金额错误！', 'log_dict': _req_log}

            pay_info = {
                'pay_statu': pay_statu, 'amount': amount, 'order_id': merchantOrderNo,
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '查询出错!','log_dict': _req_log}



