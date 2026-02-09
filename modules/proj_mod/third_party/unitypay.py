import requests, json, datetime, hashlib, urllib
from urllib.parse import urlencode
from urllib.parse import quote
from .baseCls import PayBaseCls




import urllib.parse

def data_encode(data):
    flat = {}
    flatten_data("", data, flat)

    if not flat:
        return ""

    out = []
    for k in sorted(flat.keys()):
        v = flat[k]
        if v == "":
            continue

        # 使用 application/x-www-form-urlencoded 规则
        k_enc = urllib.parse.quote_plus(k)
        v_enc = urllib.parse.quote_plus(v)
        out.append(f"{k_enc}={v_enc}")

    return "&".join(out)


def flatten_data(prefix, data, out):
    for k, v in data.items():
        key = k if prefix == "" else prefix + "." + k

        if isinstance(v, dict):
            flatten_data(key, v, out)
        else:
            out[key] = str(v)


class uniPayCls(PayBaseCls):
    urlBase = 'https://apix.unitypay.vip'

    def __init__(self, channel_data, data_json={}):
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

    # 生成签名函数
    def md5_generate_sign(self, data, MERCHANT_SECRET, sign_k='sign', is_upper=False):
        encoded = data_encode(data)
        sign_str = f"{encoded}&key={MERCHANT_SECRET}"
        md5Str = hashlib.md5(sign_str.encode('utf-8')).hexdigest()
        return md5Str.upper() if is_upper else md5Str

    def get_balance(self):
        _req_log = {}
        url = f'{self.urlBase}/api/balance'
        data = {
            'merid': self.mch_id,
            'cur': 'PHP',
        }
        data['sign'] = self.md5_generate_sign(data, self.secret_key, sign_k='key')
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
            parm_data = data_josn.get('data') or {}
            if not data_josn.get('data') or data_josn.get('code'):
                _req_log.update({'error_text': f'{data_josn.get("message")}', 'note': ''})
                return {'status': False, 'msg': f'下失败：{data_josn.get("message")}', 'log_dict': _req_log}

            balance = parm_data.get('bal')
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
        url = f'{self.urlBase}/api/pay'
        data = {
            'merid': self.mch_id,
            'tno': self.orderId,
            'amt': f"{self.amount:.2f}",
            'chnl': self.type,
            'notify_url': self.notifyUrl,
        }
        data['sign'] = self.md5_generate_sign(data, self.secret_key, sign_k='key')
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
            if not data_josn.get('data') or data_josn.get('code'):
                _req_log.update({'error_text': f'{data_josn.get("message")}', 'note': ''})
                return {'status': False, 'msg': f'下单失败：{data_josn.get("message")}', 'log_dict': _req_log}

            parm_data = data_josn.get('data') or {}
            payment_url = parm_data.get('url') or ''
            channel_order_id = parm_data.get('sn') or ''
            if not payment_url:
                _req_log.update({'error_text': f'下单失败！无支付地址！', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'payUrl': payment_url, 'channel_order_id': channel_order_id}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payment_callback(self, request_data):
        orderid = request_data.get('tno', '') or ''
        opstate = request_data.get('sts', '') or ''
        amt = request_data.get('amt', '') or ''
        sign = request_data.get('sign', '') or ''
        if 'sign' in request_data:
            request_data.pop('sign')
        _sgin = self.md5_generate_sign(request_data, self.secret_key, sign_k='key')
        if _sgin != sign:
            return False, '签名验证失败！'
        try:
            ovalue = float(amt or 0)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'amount': ovalue,
            'order_id': orderid,
            'statu': True if str(opstate) == 'success' else False,
            'return_data': 'success',
        }
        return True, _data

    # 最新
    def payment_order_query(self, order_id='', channel_order_id=''):
        _req_log = {}
        url = self.urlBase + '/api/pay/query'
        data = {
            'merid': self.mch_id,
            'sn': channel_order_id,
        }
        data['sign'] = self.md5_generate_sign(data, self.secret_key, sign_k='key')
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
            if not data_josn.get('data') or data_josn.get('code'):
                _req_log.update({'error_text': f'{data_josn.get("message")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("message")}', 'log_dict': _req_log}
            data = data_josn.get('data') or {}
            tno = data.get('tno') or ''
            sts = data.get('sts') or ''
            amount = data.get('amt') or 0
            try:
                amount = float(amount)
            except:
                _req_log.update({'error_text': '返回订单金额错误！', 'note': ''})
                return {'status': False, 'msg': '返回订单金额错误！', 'log_dict': _req_log}
            if tno != order_id:
                _req_log.update({'error_text': '返回订单号不一致！', 'note': ''})
                return {'status': False, 'msg': '返回订单号不一致！', 'log_dict': _req_log}
            pay_statu = False
            if sts == 'success':
                pay_statu = True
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
        url = self.urlBase + '/api/remit'
        data = {
            'merid': self.mch_id,
            'tno': self.orderId,
            'amt': f"{self.amount:.2f}",
            'cur': 'PHP',
            'notify_url': self.notifyUrl,
            'acct': {"type":"bankcard","code":self.bankCode,"number":self.bankCardNumber,"user":self.username,"name":"111111"},
        }
        data['sign'] = self.md5_generate_sign(data, self.secret_key, sign_k='key')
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
            if not data_josn.get('data') or data_josn.get('code'):
                _req_log.update({'error_text': f'{data_josn.get("message")}', 'note': ''})
                return {'status': False, 'msg': f'下单失败：{data_josn.get("message")}', 'log_dict': _req_log}

            parm_data = data_josn.get('data') or {}
            channel_order_id = parm_data.get('sn') or ''
            order_info = {
                'channel_order_id': channel_order_id,
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log, 'order_info': order_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payout_callback(self, request_data):
        orderid = request_data.get('tno', '') or ''
        opstate = request_data.get('sts', '') or ''
        amt = request_data.get('amt', '') or ''
        sign = request_data.get('sign', '') or ''
        if 'sign' in request_data:
            request_data.pop('sign')
        _sgin = self.md5_generate_sign(request_data, self.secret_key, sign_k='key')
        if _sgin != sign:
            return False, '签名验证失败！'
        try:
            ovalue = float(amt or 0)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'msg': request_data.get('sts') or '',
            'amount': ovalue,
            'order_id': orderid,
            'statu': True if str(opstate) == 'success' else False,
            'return_data': 'success',
        }
        return True, _data

    # 最新
    def payout_order_query(self, order_id='', channel_order_id=''):
        _req_log = {}
        url = self.urlBase + '/api/remit/query'
        data = {
            'merid': self.mch_id,
            'sn': channel_order_id,
        }
        data['sign'] = self.md5_generate_sign(data, self.secret_key, sign_k='key')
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
            if not data_josn.get('data') or data_josn.get('code'):
                _req_log.update({'error_text': f'{data_josn.get("message")}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("message")}', 'log_dict': _req_log}
            data = data_josn.get('data') or {}
            tno = data.get('tno') or ''
            sts = data.get('sts') or ''
            amount = data.get('amt') or 0
            try:
                amount = float(amount)
            except:
                _req_log.update({'error_text': '返回订单金额错误！', 'note': ''})
                return {'status': False, 'msg': '返回订单金额错误！', 'log_dict': _req_log}
            if tno != order_id:
                _req_log.update({'error_text': '返回订单号不一致！', 'note': ''})
                return {'status': False, 'msg': '返回订单号不一致！', 'log_dict': _req_log}
            pay_statu = False
            if sts == 'success':
                pay_statu = True
            pay_info = {
                'pay_statu': pay_statu, 'amount': amount
            }
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '查询出错!','log_dict': _req_log}

