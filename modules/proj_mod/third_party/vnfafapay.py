# -*- coding: utf-8 -*-
"""
FaFaPay 三方支付适配器
对接 FaFaPay API: 代收(Cashin)、代付(Cashout)、订单查询、回调验签
"""
import hmac
import hashlib
import json
import requests
import datetime
from .baseCls import PayBaseCls


class VnFaFaPayCls(PayBaseCls):
    """FaFaPay 适配 PayBaseCls 接口"""

    def __init__(self, channel_data, data_json=None):
        if data_json is None:
            data_json = {}
        self.channel_data = channel_data
        self.api_key = (channel_data.get('mch_id')
                        or channel_data.get('api_key') or '').strip()
        self.secret_key = (channel_data.get('secret_key')
                           or channel_data.get('mch_secretkey') or '').strip()
        self.base_url = (channel_data.get('mch_account')
                         or '').strip() or 'https://api.yuenanzhifu.com'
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

    def _sign(self, payload):
        """HMAC-SHA256 签名"""
        return hmac.new(
            self.secret_key.encode("utf-8"),
            payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _post(self, path, payload):
        url = self.base_url + path
        try:
            r = requests.post(url, json=payload,
                              headers=self.headers, timeout=30)
            return r.json()
        except Exception as e:
            return {"code": 500, "message": str(e), "error": "网络错误"}

    def create_payment_order(self):
        """创建代收订单"""
        _req_log = {
            'request_url': self.base_url + '/api/pay',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }

        # payMethod 映射到 type_id: 1=Momo, 2=ZaloPay, 3=ViettelPay, 6=转卡, 8=扫码
        type_id_map = {
            'MOMO': 1,
            'ZALOPAY': 2,
            'VIETTELPAY': 3,
            'TRANSFER_CARD': 6,
            'QR_SCAN': 8,
        }
        type_id = type_id_map.get(self.payMethod.upper(), 1)  # 默认 Momo

        sign_payload = f"{type_id}|{self.amount}|{self.api_key}"
        sign = self._sign(sign_payload)
        
        body = {
            "trans_id": self.orderId,
            "type_id": type_id,
            "amount": self.amount,
            "callback": self.notifyUrl,
            "api_key": self.api_key,
            "sign": sign,
        }
        _req_log['request_data'] = json.dumps(body)

        resp = self._post('/api/pay', body)
        _req_log['response_code'] = resp.get(
            'code') if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(
            resp) if isinstance(resp, dict) else str(resp)

        if resp.get('code') != 200:
            error_msg = resp.get('message') or resp.get('msg') or '下单失败'
            _req_log['error_text'] = str(error_msg)[:300]
            return {'status': False, 'msg': error_msg, 'log_dict': _req_log}

        data = resp.get('data') or resp
        pay_url = data.get('url') or data.get(
            'payUrl') or data.get('paymentUrl') or ''
        channel_order_id = data.get('partner_id') or data.get(
            'transaction_id') or self.orderId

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
        """处理代收回调"""
        trans_id = request_data.get(
            'trans_id') or request_data.get('transaction_id') or ''
        amount = request_data.get('amount') or 0
        status = request_data.get('status') or 0
        sign = request_data.get('sign') or ''

        if not trans_id:
            return False, 'trans_id 为空'

        try:
            amount = int(float(amount))
            status = int(status)
        except (TypeError, ValueError):
            return False, 'amount 或 status 数据错误'

        # 验证签名: trans_id|amount|status
        payload = f"{trans_id}|{amount}|{status}"
        expected_sign = self._sign(payload)

        if not hmac.compare_digest(expected_sign, sign):
            return False, '签名验证失败'

        # status: 2=成功, 3=失败
        status_ok = status == 2

        return True, {
            'amount': float(amount),
            'order_id': trans_id,
            'statu': status_ok,
            'return_data': 'success',
        }

    def payment_order_query(self, order_id):
        """查询代收订单"""
        _req_log = {
            'request_url': self.base_url + '/api/pay/check',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }

        sign_payload = f"{order_id}|{self.api_key}"
        sign = self._sign(sign_payload)

        body = {
            "partner_id": order_id,
            "api_key": self.api_key,
            "sign": sign,
        }
        _req_log['request_data'] = json.dumps(body)

        resp = self._post('/api/pay/check', body)
        _req_log['response_code'] = resp.get(
            'code') if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(
            resp) if isinstance(resp, dict) else str(resp)
        _req_log['error_text'] = ''
        _req_log['note'] = ''

        if resp.get('code') != 200:
            return {'status': False, 'msg': resp.get('message', '查询失败'), 'log_dict': _req_log}

        data = resp.get('data') or resp
        # status: 1=处理中, 2=成功, 3=失败
        pay_statu = 1 if data.get('status') == 2 else 0
        amt = data.get('amount') or 0
        try:
            amt = float(amt)
        except (TypeError, ValueError):
            amt = 0

        return {
            'status': True,
            'msg': '',
            'log_dict': _req_log,
            'pay_info': {
                'order_id': order_id,
                'amount': amt,
                'pay_statu': pay_statu,
                'channel_order_id': data.get('partner_id') or data.get('transaction_id') or '',
            }
        }

    def create_payout_order(self):
        """创建代付订单"""
        _req_log = {
            'request_url': self.base_url + '/api/cashout',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }

        if not self.payee_account or not self.payee_owner:
            _req_log['error_text'] = 'payee_account 或 payee_owner 为空'
            return {'status': False, 'msg': '代付参数错误', 'log_dict': _req_log}

        # bankCode 应该是 bank_id (整数)
        try:
            bank_id = int(self.bankCode) if self.bankCode else 1
        except (TypeError, ValueError):
            bank_id = 1

        sign_payload = "|".join([
            self.orderId,
            str(bank_id),
            self.payee_account,
            self.payee_owner,
            str(self.amount),
            self.api_key,
        ])
        sign = self._sign(sign_payload)

        body = {
            "trans_id": self.orderId,
            "bank_id": bank_id,
            "account_number": self.payee_account,
            "account_name": self.payee_owner,
            "amount": self.amount,
            "callback": self.notifyUrl,
            "api_key": self.api_key,
            "sign": sign,
        }
        _req_log['request_data'] = json.dumps(body)

        resp = self._post('/api/cashout', body)
        # --- ALWAYS log first ---
        if isinstance(resp, dict):
            _req_log['response_code'] = resp.get('code', 200)
            _req_log['response_data'] = json.dumps(resp)
        else:
            _req_log['response_code'] = resp
            _req_log['response_data'] = str(resp)
        # --- SAFETY CHECK (IMPORTANT) ---
        if not isinstance(resp, dict):
            _req_log['error_text'] = f'Invalid response type: {type(resp)}'
            return {'status': False, 'msg': f'Invalid response: {resp}', 'log_dict': _req_log}

        if resp.get('code') != 200:
            error_msg = resp.get('message') or resp.get('msg') or '下单失败'
            _req_log['error_text'] = str(error_msg)[:300]
            return {'status': False, 'msg': error_msg, 'log_dict': _req_log}

        data = resp.get('data') or resp
        channel_order_id = data.get('partner_id') or data.get(
            'transaction_id') or self.orderId

        _req_log['error_text'] = ''
        _req_log['note'] = ''
        return {
            'status': True,
            'msg': '',
            'log_dict': _req_log,
            'channel_order_id': channel_order_id or self.orderId,
        }

    def payout_callback(self, request_data):
        """处理代付回调"""
        trans_id = request_data.get(
            'trans_id') or request_data.get('transaction_id') or ''
        amount = request_data.get('amount') or 0
        status = request_data.get('status') or 0
        sign = request_data.get('sign') or ''

        if not trans_id:
            return False, 'trans_id 为空'

        try:
            amount = int(float(amount))
            status = int(status)
        except (TypeError, ValueError):
            return False, 'amount 或 status 数据错误'

        # 验证签名: trans_id|amount|status
        payload = f"{trans_id}|{amount}|{status}"
        expected_sign = self._sign(payload)

        if not hmac.compare_digest(expected_sign, sign):
            return False, '签名验证失败'

        # status: 3=成功, 4=拒绝
        status_ok = status == 3

        return True, {
            'order_id': trans_id,
            'statu': status_ok,
            'amount': float(amount),
            'msg': request_data.get('message') or '',
            'return_data': 'success',
        }

    def payout_order_query(self, order_id):
        """查询代付订单"""
        _req_log = {
            'request_url': self.base_url + '/api/cashout/check',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }

        sign_payload = f"{order_id}|{self.api_key}"
        sign = self._sign(sign_payload)

        body = {
            "partner_id": order_id,
            "api_key": self.api_key,
            "sign": sign,
        }
        _req_log['request_data'] = json.dumps(body)

        resp = self._post('/api/cashout/check', body)
        _req_log['response_code'] = resp.get(
            'code') if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(
            resp) if isinstance(resp, dict) else str(resp)
        _req_log['error_text'] = ''
        _req_log['note'] = ''

        if resp.get('code') != 200:
            return {'status': False, 'msg': resp.get('message', '查询失败'), 'log_dict': _req_log}

        data = resp.get('data') or resp
        # status: 1=待处理, 2=处理中, 3=成功, 4=拒绝
        pay_statu = 1 if data.get('status') == 3 else 0
        amt = data.get('amount') or 0
        try:
            amt = float(amt)
        except (TypeError, ValueError):
            amt = 0

        return {
            'status': True,
            'msg': '',
            'log_dict': _req_log,
            'pay_info': {
                'order_id': order_id,
                'amount': amt,
                'pay_statu': pay_statu,
                'channel_order_id': data.get('partner_id') or data.get('transaction_id') or '',
            }
        }

    def get_balance(self):
        """查询余额"""
        _req_log = {
            'request_url': self.base_url + '/api/me/balance',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }

        body = {
            "api_key": self.api_key,
        }
        _req_log['request_data'] = json.dumps(body)

        resp = self._post('/api/me/balance', body)
        _req_log['response_code'] = resp.get(
            'code') if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(
            resp) if isinstance(resp, dict) else str(resp)

        if resp.get('code') != 200:
            _req_log['error_text'] = (
                resp.get('message') or resp.get('error', ''))[:300]
            return {'status': False, 'msg': resp.get('message', '查询余额失败'), 'log_dict': _req_log}

        data = resp.get('data') or resp
        # balance = data.get('balance') or data.get('amount') or 0
        balance = data.get('main_balance') or 0
        try:
            balance = float(balance)
        except (TypeError, ValueError):
            balance = 0
        _req_log['error_text'] = ''
        _req_log['note'] = ''
        return {'status': True, 'msg': '', 'log_dict': _req_log, 'balance': balance}
