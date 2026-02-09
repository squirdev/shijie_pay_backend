import requests, json, datetime, time, hashlib
from .baseCls import PayBaseCls



class KiliPayCls(PayBaseCls):
    urlBase = 'https://openapi-prod.kilipayment.com/ph-pay'

    def __init__(self, channel_data, data_json={}):
        self.channel_data = channel_data
        self.mch_id = channel_data.get('mch_id')
        self.secret_key = channel_data.get('secret_key')

        self.orderId = data_json.get('orderId', '')
        self.amount = int(data_json.get('amount', 0))
        self.notifyUrl = data_json.get('notifyUrl', '')
        self.callbackUrl = data_json.get('callbackUrl', '') or 'https://shijiepay.cc/'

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

    def _generate_signature(self, params) -> str:
        """
        生成签名
        按照参数名首字母a-z排序，组合成key1=value1key2=value2，使用app_secret做盐进行MD5加密

        Args:
            params: 参数字典

        Returns:
            签名字符串（小写）
        """
        # 过滤空值和sign字段
        filtered_params = {k: v for k, v in params.items() if v is not None and v != '' and k != 'sign'}

        # 按key排序
        sorted_keys = sorted(filtered_params.keys())

        # 拼接字符串: key1=value1key2=value2
        sign_str = ''.join([f"{k}={filtered_params[k]}" for k in sorted_keys])

        # 加上盐（app_secret）
        sign_str += self.secret_key

        # MD5加密并转小写
        return hashlib.md5(sign_str.encode('utf-8')).hexdigest().lower()

    def get_balance(self):
        _req_log = {}
        url = self.urlBase + '/v1/kilipay/queryBalance'
        timestamp = str(int(time.time() * 1000))
        data = {
            "timestamp": timestamp,
        }
        data["sign"] = self._generate_signature(data)
        _req_log['request_url'] = url
        _req_log['request_type'] = 'post'
        _req_log['request_data'] = json.dumps(data)
        _req_log['create_time'] = datetime.datetime.now()
        self.headers.update({"merchantNo": self.mch_id})
        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=10)
            if resp.status_code != 200:
                _req_log.update({'response_code': resp.status_code, 'error_text': '请求失败！', 'note': ''})
                return {'status': False, 'msg': '请求失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            if not data_josn.get('success'):
                _req_log.update({'response_code': resp.status_code, 'error_text': '请求失败！', 'note': ''})
                return {'status': False, 'msg': '请求失败！', 'log_dict': _req_log}
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            parm_data = data_josn.get('data')
            if 'availableAmount' not in parm_data:
                _req_log.update({'error_text': '返回数据无余额参数！', 'note': ''})
                return {'status': False, 'msg': '返回数据无余额参数！', 'log_dict': _req_log}
            balance = parm_data.get('availableAmount')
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
        if self.type == 'QRPH':
            url = self.urlBase + '/v1/kilipay/paymentLink'
        else:
            url = self.urlBase + '/v1/kilipay/payIn'
        timestamp = str(int(time.time() * 1000))
        data = {
            "tradeNo": self.orderId,
            "amount": self.amount,
            "notifyUrl": self.notifyUrl,
            "returnUrl": self.callbackUrl,
            "timestamp": timestamp,
            'payType': self.type,
        }
        data['sign'] = self._generate_signature(data)
        self.headers.update({"merchantNo": self.mch_id})
        _req_log.update({
            'request_url': url,
            'request_type': 'post',
            'request_data': json.dumps(data),
            'create_time': datetime.datetime.now(),
        })
        try:
            resp = requests.post(url, json=data, headers=self.headers, timeout=10)
            if resp.status_code != 200:
                data_josn = resp.json()
                _req_log.update({'response_code': resp.status_code, 'error_text': f'下单请求失败:{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'下单请求失败:{data_josn.get("msg")}', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('code') not in [0000, '0000']:
                _req_log.update({'error_text': f'下单失败：{data_josn.get("msg")}', 'note': ''})
                return {'status': False, 'msg': f'下单失败：{data_josn.get("msg")}', 'log_dict': _req_log}
            parm_data = data_josn.get('data') or {}
            if self.type == 'QRPH':
                payment_url = parm_data.get('paymentLink') or ''
            else:
                payment_url = parm_data.get('paymentInfo') or ''
            channel_order_id = parm_data.get('kiliTradeNo') or ''
            if not payment_url:
                _req_log.update({'error_text': f'下单失败！无支付地址！', 'note': ''})
                return {'status': False, 'msg': '下单失败！无支付地址！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'payUrl': payment_url, 'channel_order_id': channel_order_id}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payment_callback(self, request_data):
        orderid = request_data.get('tradeNo', '') or ''
        channel_order_id = request_data.get('kiliTradeNo', '') or ''
        statu = request_data.get('status', '') or ''
        amount = request_data.get('amount', '') or 0
        sign = request_data.get('sign', '') or ''
        for k in ['sign',]:
            if k in request_data:
                request_data.pop(k)
        _sgin = self._generate_signature(request_data)
        if _sgin != sign:
            return False, '签名验证失败！'
        try:
            ovalue = float(amount or 0)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'amount': ovalue,
            'order_id': orderid,
            'channel_order_id': channel_order_id,
            'statu': True if str(statu) in ['0000', 0000] else False,
            'return_data': 'OK',
        }
        return True, _data

    def create_payout_order(self):
        _req_log = {}
        url = self.urlBase + '/v1/kilipay/payOut'
        timestamp = str(int(time.time() * 1000))
        data = {
            "tradeNo": self.orderId,
            "amount": self.amount,
            "accountName": self.username,
            "bankName": self.bankCode,
            "bankNumber": self.bankCardNumber,
            "notifyUrl": self.notifyUrl,
            "timestamp": timestamp
        }
        data['sign'] = self._generate_signature(data)
        self.headers.update({"merchantNo": self.mch_id})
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
            if data_josn.get('code') not in [0000, '0000']:
                _req_log.update({'error_text': f'{data_josn.get("msg") or "反馈下单失败！"}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("msg") or "反馈下单失败！"}', 'log_dict': _req_log}
            data = data_josn.get('data')
            if data.get('status') not in ['0000', '0015']:
                _req_log.update({'error_text': f'{data.get("desc") or "反馈下单失败！"}', 'note': ''})
                return {'status': False, 'msg': f'{data.get("desc") or "反馈下单失败！"}', 'log_dict': _req_log}
            channel_order_id = data.get('kiliTradeNo') or ''
            order_info = {
                'channel_order_id': channel_order_id
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log, 'order_info': order_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payout_callback(self, request_data):
        orderid = request_data.get('tradeNo', '') or ''
        channel_order_id = request_data.get('kiliTradeNo', '') or ''
        statu = request_data.get('status', '') or ''
        amount = request_data.get('amount', '') or 0
        sign = request_data.get('sign', '') or ''
        message = request_data.get('message', '') or ''
        for k in ['sign',]:
            if k in request_data:
                request_data.pop(k)
        _sgin = self._generate_signature(request_data)
        if _sgin != sign:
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
            'statu': True if str(statu) in ['0000', 0000] else False,
            'return_data': 'OK',
        }
        return True, _data


