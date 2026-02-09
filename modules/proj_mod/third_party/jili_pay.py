import requests, json, datetime
from .baseCls import PayBaseCls



class JiLiPayCls(PayBaseCls):
    urlBase = 'https://ceshi.shijie6.com'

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
        url = self.urlBase + '/payment/query/balance'
        data = {
            'parter': self.mch_id,
        }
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
            parm_data = data_josn.get('param') or {}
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
        url = self.urlBase + '/payment/create'
        data = {
            'parter': self.mch_id,
            'value': self.amount,
            'type': self.type,
            'orderid': self.orderId,
            'notifyurl': self.notifyUrl,
            'callbackurl': self.callbackUrl,
        }
        print('data:', data)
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
            if data_josn.get('code') not in [200, '200']:
                _req_log.update({'error_text': f'下单失败！{data_josn.get("info")}', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            parm_data = data_josn.get('param') or {}
            payment_url = parm_data.get('payment_url') or ''
            if not payment_url:
                _req_log.update({'error_text': f'下单失败！无支付地址！', 'note': ''})
                return {'status': False, 'msg': '下单失败！', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '', 'log_dict': _req_log, 'payUrl': payment_url}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payment_callback(self, request_data):
        orderid = request_data.get('orderid', '') or ''
        opstate = request_data.get('opstate', '') or ''
        ovalue = request_data.get('ovalue', '') or ''
        remark = request_data.get('remark', '') or ''
        sign = request_data.get('sign', '') or ''
        _edata = {}
        for k in ['parter', 'orderid', 'remark', 'opstate', 'ovalue']:
            v = request_data.get(k)
            if not v:
                continue
            _edata[k] = v
        _sgin = self.md5_generate_sign(_edata, self.secret_key, sign_k='key')
        if _sgin != sign:
            return False, '签名验证失败！'
        try:
            ovalue = float(ovalue or 0)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'amount': ovalue,
            'order_id': orderid,
            'statu': True if str(opstate) in ['1', 1] else False,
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
        url = self.urlBase + '/pay/transfer'
        data = {
            'parter': self.mch_id,
            'order_no': self.orderId,
            'type': self.bankCode,
            'name': self.username,
            'account_number': self.bankCardNumber,
            'money': str(self.amount),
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
            if data_josn.get('code') not in [200, '200']:
                _req_log.update({'error_text': f'{data_josn.get("info") or "反馈下单失败！"}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("info") or "反馈下单失败！"}', 'log_dict': _req_log}
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    def payout_callback(self, request_data):
        '''
            {'opstate': '1', 'orderid': 'Y58751821449651967111', 'ovalue': '100.00', 'parter': '1a0imin1000da54gbbyoaxl9003nytew', 'sign': '747dababd95a8b740099a22980353628'}
        '''
        orderid = request_data.get('orderid', '') or ''
        opstate = request_data.get('opstate', '') or ''
        ovalue = request_data.get('ovalue', '') or ''
        info = request_data.get('info', '') or ''
        sign = request_data.get('sign', '') or ''
        _edata = {}
        for k in ['parter', 'orderid', 'opstate', 'ovalue']:
            v = request_data.get(k)
            if not v:
                continue
            _edata[k] = v
        _sgin = self.md5_generate_sign(_edata, self.secret_key, sign_k='key')
        if _sgin != sign:
            return False, '签名验证失败！'
        try:
            ovalue = float(ovalue or 0)
        except:
            return False, 'ovalue: 数据错误!'
        _data = {
            'msg': info,
            'amount': ovalue,
            'order_id': orderid,
            'statu': True if str(opstate) in ['1', 1] else False,
            'return_data': 'success',
        }
        return True, _data

    def payout_certificate(self, order_id):
        _req_log = {}
        url = f'{self.urlBase}/credentials?uorderid={order_id}'
        data = {}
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
            if data_josn.get('code') not in [200, '200']:
                _req_log.update({'error_text': f'{data_josn.get("info") or "查询凭证失败！"}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("info") or "查询凭证失败！"}', 'log_dict': _req_log}
            datall = data_josn.get('param')
            url = datall.get('url')
            print('url:', url)
            url = self.image_url_to_base64(url)
            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log, 'payImg': url}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}

    # 最新
    def payout_order_query(self, order_id):
        url = f'{self.urlBase}/pay/transfer/query/detail'
        _req_log = {}
        data = {
            'parter': self.mch_id,
            'order_no': self.orderId,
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
                _req_log.update({'response_code': resp.status_code, 'error_text': '请求查询失败！', 'note': ''})
                return {'status': False, 'msg': '请求查询失败！', 'log_dict': _req_log}
            data_josn = resp.json()
            _req_log['response_code'] = resp.status_code
            _req_log['response_data'] = json.dumps(data_josn)
            if data_josn.get('code') not in [200, '200']:
                _req_log.update({'error_text': f'{data_josn.get("info") or "反馈查询失败！"}', 'note': ''})
                return {'status': False, 'msg': f'{data_josn.get("info") or "反馈查询失败！"}', 'log_dict': _req_log}
            datall = data_josn.get('param')
            status = datall.get('status')

            _req_log.update({'error_text': '', 'note': ''})
            return {'status': True, 'msg': '下单成功！', 'log_dict': _req_log}
        except Exception as e:
            _req_log.update({'response_code': 400, 'error_text': str(e)[:300], 'note': '请求出错!'})
            return {'status': False, 'msg': '下单出错!','log_dict': _req_log}


