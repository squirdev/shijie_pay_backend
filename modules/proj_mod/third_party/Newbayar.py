import requests, json, datetime, hashlib
from .baseCls import PayBaseCls
from constants import COUNTRYS



def generate_signature(params: dict, secret: str) -> str:
    """
    根据指定规则生成签名
    :param params: 字典形式的参数（包含请求参数）
    :param secret: 签名密钥
    :return: 32位小写MD5签名字符串
    """

    # 1. 去除空值和 sign 字段
    filtered_params = {k: v for k, v in params.items() if v not in [None, ""] and k != "sign"}

    # 2. 按照 ASCII 升序排序（按键名）
    sorted_items = sorted(filtered_params.items(), key=lambda x: x[0])

    # 3. 拼接成字符串 K1=V1&K2=V2...
    param_str = "&".join(f"{k}={v}" for k, v in sorted_items)

    # 4. 拼接密钥
    final_str = f"{param_str}&secret={secret}"

    # 5. 计算 MD5，转小写
    signature = hashlib.md5(final_str.encode("utf-8")).hexdigest().lower()

    return signature


class NewbayarCls(PayBaseCls):
    apiHost = 'https://api.danapay.me'

    def __init__(self, channel_data, data_json={}):
        self.channel_data = channel_data
        self.mch_id = channel_data.get('mch_id')
        self.mch_account = channel_data.get('mch_account')
        self.secret_key = channel_data.get('secret_key')
        self.country = channel_data.get('country')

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
        url = '/api/open/flex/account/balance/get'
        url = self.apiHost + url
        data = {
            'merchantNo': self.mch_account,
        }
        data['sign'] = generate_signature(data, self.secret_key)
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
            parm_data = data_josn.get('data') or []
            country_data = COUNTRYS.COUNTRY_DICT.get(self.country)
            balance = 0
            for d in parm_data:
                if d.get('currency') == country_data.get('countryCode'):
                    balance = d.get('balance')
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
        url = '/api/open/flex/order/trade/add'
        url = self.apiHost + url
        data = {
            "merchantNo": self.mch_account,
            'merchantOrderNo': self.orderId,
            'amount': self.amount * 100,  # 以分为单位，130金额应该填写13000
            'code': self.type,
            'currency': COUNTRYS.COUNTRY_DICT.get(self.country).get('countryCode'),
            'content': '123456',  # 随意写
            'clientIp': '47.236.12.1',
            'callback': self.notifyUrl,
        }
        data['sign'] = generate_signature(data, self.secret_key)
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
            if not data_josn.get('success'):
                _req_log.update({'error_text': f'下单失败！{data_josn.get("message")}', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}

            parm_data = data_josn.get('data') or {}
            payment_url = parm_data.get('payInfo') or ''
            channel_order_id = parm_data.get('orderNo') or ''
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
        url = '/api/open/flex/order/trade/get'
        url = self.apiHost + url
        data = {
            'merchantNo': self.mch_account,
            'merchantOrderNo': order_id,
        }
        data['sign'] = generate_signature(data, self.secret_key)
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

    def payment_callback(self, request_data):
        orderid = request_data.get('merchantOrderNo', '') or ''
        status = request_data.get('status', '') or ''
        amount = request_data.get('amount', '')
        sign = request_data.get('sign', '') or ''
        _sgin = generate_signature(request_data, self.secret_key)
        if _sgin != sign:
            return False, '签名验证失败！'
        try:
            amount = round(float(amount or 0) / 100, 2)
        except:
            return False, '返回金额错误！'

        _data = {
            'amount': amount,
            'order_id': orderid,
            'statu': True if str(status) == 'PAID' else False,
            'return_data': 'success',
        }
        return True, _data

    def create_payout_order(self):
        _req_log = {}
        url = '/api/open/flex/order/payment/add'
        url = self.apiHost + url
        data = {
            'merchantNo': self.mch_account,
            'merchantOrderNo': self.orderId,
            'amount': self.amount * 100,
            'currency': COUNTRYS.COUNTRY_DICT.get(self.country).get('countryCode'),
            'accountType': 'GCASH',
            'bankCode': self.bankCode,
            'account': self.bankCardNumber,
            'accountName': self.username,
            'callback': self.notifyUrl,
        }
        data['sign'] = generate_signature(data, self.secret_key)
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
            if not data_josn.get('success'):
                _req_log.update({'error_text': f'下单失败！{data_josn.get("message")}', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}

            pdata = data_josn.get('data')
            order_info = {
                'channel_order_id': pdata.get('orderNo'),
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log, 'order_info': order_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payout_callback(self, request_data):
        '''
            {'opstate': '1', 'orderid': 'Y58751821449651967111', 'ovalue': '100.00', 'parter': '1a0imin1000da54gbbyoaxl9003nytew', 'sign': '747dababd95a8b740099a22980353628'}
        '''
        orderid = request_data.get('merchantOrderNo', '') or ''
        amount = request_data.get('amount', '') or ''
        status = request_data.get('status', '') or ''
        sign = request_data.get('sign', '') or ''
        _sgin = generate_signature(request_data, self.secret_key)
        if _sgin != sign:
            return False, '签名验证失败！'
        try:
            amount = round(float(amount or 0) / 100, 2)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'msg': request_data.get('errorMsg') or '',
            'amount': amount,
            'order_id': orderid,
            'statu': True if str(status)== 'PAID' else False,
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
        data['sign'] = generate_signature(data, self.secret_key)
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

