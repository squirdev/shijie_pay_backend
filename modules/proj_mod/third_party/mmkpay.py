# -*- coding: utf-8 -*-
"""
MMKPay 三方支付适配器
对接 MMKPay API: 代收(PAYIN)、代付(PAYOUT)、订单查询、回调验签
"""
import hashlib
import json
import requests
import datetime
from .baseCls import PayBaseCls


class MMKPayCls(PayBaseCls):
    """MMKPay 适配 PayBaseCls 接口"""

    def __init__(self, channel_data, data_json=None):
        if data_json is None:
            data_json = {}
        self.channel_data = channel_data
        self.merchant_no = (channel_data.get('mch_id') or channel_data.get('merchantNo') or '').strip()
        self.merchant_key = (channel_data.get('secret_key') or channel_data.get('mch_secretkey') or '').strip()
        self.base_url = (channel_data.get('mch_account') or '').strip() or 'https://api.appmmk.com'
        self.base_url = self.base_url.rstrip('/')

        self.orderId = data_json.get('orderId', '')
        self.amount = data_json.get('amount', 0)
        try:
            self.amount = int(float(self.amount))
        except (TypeError, ValueError):
            self.amount = 0
        self.notifyUrl = data_json.get('notifyUrl', '')
        self.callbackUrl = data_json.get('callbackUrl', '') or ''
        self.bankCode = data_json.get('bankCode', '')
        self.payee_account = data_json.get('payee_account', '')
        self.payee_owner = data_json.get('payee_owner', '')
        self.payMethod = data_json.get('payMethod', '')

    def _sign_payin(self, order_no, amount, channel_code):
        raw = f"{self.merchant_no}{order_no}{amount}{channel_code}{self.merchant_key}"
        return hashlib.md5(raw.encode()).hexdigest()

    def _sign_callback(self, data):
        raw = f"{data.get('merchantNo','')}{data.get('sysOrderNo','')}{data.get('orderNo','')}{data.get('amount','')}{self.merchant_key}"
        return hashlib.md5(raw.encode()).hexdigest()

    def _post(self, path, payload):
        url = self.base_url + path
        try:
            r = requests.post(url, json=payload, headers=self.headers, timeout=10)
            return r.json()
        except Exception as e:
            return {"code": 500, "message": str(e), "error": "网络错误"}

    def create_payment_order(self):
        _req_log = {
            'request_url': self.base_url + '/api/orderApi/collection',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }
        channel_code = self.payMethod or self.bankCode or ''
        if not channel_code:
            _req_log['error_text'] = 'channelCode 为空'
            return {'status': False, 'msg': '通道参数错误', 'log_dict': _req_log}

        payload = {
            "merchantNo": self.merchant_no,
            "orderNo": self.orderId,
            "merchant_user_id": self.orderId,
            "amount": self.amount,
            "channelCode": channel_code,
            "notifyUrl": self.notifyUrl,
            "sign": self._sign_payin(self.orderId, self.amount, channel_code),
        }
        _req_log['request_data'] = json.dumps(payload)

        resp = self._post("/api/orderApi/collection", payload)
        _req_log['response_code'] = resp.get('code') if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(resp) if isinstance(resp, dict) else str(resp)

        if resp.get('error'):
            _req_log['error_text'] = resp.get('message', resp.get('error', ''))[:300]
            return {'status': False, 'msg': resp.get('message', '下单失败'), 'log_dict': _req_log}

        if resp.get('code') not in (200, '200', 0, '0'):
            _req_log['error_text'] = (resp.get('message') or resp.get('msg') or '下单失败')[:300]
            return {'status': False, 'msg': resp.get('message') or resp.get('msg') or '下单失败', 'log_dict': _req_log}

        data = resp.get('data') or resp
        pay_url = data.get('payUrl') or data.get('paymentUrl') or data.get('url') or data.get('pay_url') or ''
        channel_order_id = data.get('sysOrderNo') or data.get('orderNo') or data.get('orderNo') or ''

        _req_log['error_text'] = ''
        _req_log['note'] = ''
        return {
            'status': True,
            'msg': '',
            'log_dict': _req_log,
            'payUrl': pay_url,
            'channel_order_id': channel_order_id or self.orderId,
        }

    def payment_callback(self, request_data):
        order_no = request_data.get('orderNo', '') or ''
        amount = request_data.get('amount', '') or '0'
        sign = request_data.get('sign', '') or ''

        if not order_no:
            return False, 'orderNo 为空'

        expected_sign = self._sign_callback(request_data)
        if expected_sign != sign:
            return False, '签名验证失败'

        try:
            amount = float(amount)
        except (TypeError, ValueError):
            return False, 'amount 数据错误'

        status_ok = request_data.get('status') in (1, '1', True, 'success')
        return True, {
            'amount': amount,
            'order_id': order_no,
            'statu': status_ok,
            'return_data': 'success',
        }

    def payment_order_query(self, order_id):
        _req_log = {
            'request_url': self.base_url + '/api/orderApi/checkOrderStatus',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }
        channel_code = self.payMethod or self.bankCode or ''
        payload = {
            "merchantNo": self.merchant_no,
            "orderNo": order_id,
            "amount": self.amount,
            "channelCode": channel_code,
            "sign": self._sign_payin(order_id, self.amount, channel_code),
        }
        _req_log['request_data'] = json.dumps(payload)

        resp = self._post("/api/orderApi/checkOrderStatus", payload)
        _req_log['response_code'] = resp.get('code', 200) if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(resp) if isinstance(resp, dict) else str(resp)
        _req_log['error_text'] = ''
        _req_log['note'] = ''

        if resp.get('error'):
            return {'status': False, 'msg': resp.get('message', '查询失败'), 'log_dict': _req_log}

        data = resp.get('data') or resp
        pay_statu = 1 if data.get('status') in (1, '1', 'success', 'paid') else 0
        amt = data.get('amount', 0)
        try:
            amt = float(amt)
        except (TypeError, ValueError):
            amt = 0
        pay_info = {'pay_statu': pay_statu, 'amount': amt, 'order_id': order_id}
        return {'status': True, 'msg': '', 'log_dict': _req_log, 'pay_info': pay_info}

    def create_payout_order(self):
        _req_log = {
            'request_url': self.base_url + '/api/orderApi/payment',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }
        channel_code = self.bankCode or ''
        if not channel_code:
            _req_log['error_text'] = 'channelCode 为空'
            return {'status': False, 'msg': '通道参数错误', 'log_dict': _req_log}

        payload = {
            "merchantNo": self.merchant_no,
            "orderNo": self.orderId,
            "account": self.payee_account,
            "amount": self.amount,
            "channelCode": channel_code,
            "notifyUrl": self.notifyUrl,
            "sign": self._sign_payin(self.orderId, self.amount, channel_code),
        }
        _req_log['request_data'] = json.dumps(payload)

        resp = self._post("/api/orderApi/payment", payload)
        _req_log['response_code'] = resp.get('code', 200) if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(resp) if isinstance(resp, dict) else str(resp)

        if resp.get('error'):
            _req_log['error_text'] = (resp.get('message') or resp.get('error', ''))[:300]
            return {'status': False, 'msg': resp.get('message', '代付下单失败'), 'log_dict': _req_log}

        if resp.get('code') not in (200, '200', 0, '0'):
            _req_log['error_text'] = (resp.get('message') or resp.get('msg') or '代付下单失败')[:300]
            return {'status': False, 'msg': resp.get('message') or resp.get('msg') or '代付下单失败', 'log_dict': _req_log}

        data = resp.get('data') or resp
        channel_order_id = data.get('sysOrderNo') or data.get('orderNo') or self.orderId
        _req_log['error_text'] = ''
        _req_log['note'] = ''
        return {
            'status': True,
            'msg': '',
            'log_dict': _req_log,
            'order_info': {'channel_order_id': channel_order_id},
        }

    def payout_callback(self, request_data):
        order_no = request_data.get('orderNo', '') or ''
        amount = request_data.get('amount', '') or '0'
        sign = request_data.get('sign', '') or ''
        msg = request_data.get('message', '') or request_data.get('msg', '') or ''

        if not order_no:
            return False, 'orderNo 为空'

        expected_sign = self._sign_callback(request_data)
        if expected_sign != sign:
            return False, '签名验证失败'

        try:
            amount = float(amount)
        except (TypeError, ValueError):
            amount = 0

        status_ok = request_data.get('status') in (1, '1', True, 'success')
        return True, {
            'order_id': order_no,
            'statu': status_ok,
            'amount': amount,
            'msg': msg,
            'return_data': 'success',
        }

    def payout_order_query(self, order_id):
        _req_log = {
            'request_url': self.base_url + '/api/orderApi/checkOrderStatus',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }
        channel_code = self.bankCode or ''
        payload = {
            "merchantNo": self.merchant_no,
            "orderNo": order_id,
            "amount": self.amount,
            "channelCode": channel_code,
            "sign": self._sign_payin(order_id, self.amount, channel_code),
        }
        _req_log['request_data'] = json.dumps(payload)

        resp = self._post("/api/orderApi/checkOrderStatus", payload)
        _req_log['response_code'] = resp.get('code', 200) if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(resp) if isinstance(resp, dict) else str(resp)
        _req_log['error_text'] = ''
        _req_log['note'] = ''
        return {'status': True, 'msg': '', 'log_dict': _req_log}

    def get_balance(self):
        _req_log = {
            'request_url': self.base_url + '/api/orderApi/bal',
            'request_type': 'post',
            'request_data': json.dumps({"merchantNo": self.merchant_no}),
            'create_time': datetime.datetime.now(),
        }
        resp = self._post("/api/orderApi/bal", {"merchantNo": self.merchant_no})
        _req_log['response_code'] = resp.get('code', 200) if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(resp) if isinstance(resp, dict) else str(resp)

        if resp.get('error'):
            _req_log['error_text'] = (resp.get('message') or resp.get('error', ''))[:300]
            return {'status': False, 'msg': resp.get('message', '查询余额失败'), 'log_dict': _req_log}

        data = resp.get('data') or resp
        balance = data.get('balance', data.get('amount', 0))
        try:
            balance = float(balance)
        except (TypeError, ValueError):
            balance = 0
        _req_log['error_text'] = ''
        _req_log['note'] = ''
        return {'status': True, 'msg': '', 'log_dict': _req_log, 'balance': balance}
