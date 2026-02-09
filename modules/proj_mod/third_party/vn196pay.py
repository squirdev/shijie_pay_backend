# -*- coding: utf-8 -*-
"""
VN196Pay 三方支付适配器
对接越南196支付网关: 代收(Collection)、代付(Disbursement)、订单查询、回调验签
"""
import hashlib
import json
import requests
import datetime
from .baseCls import PayBaseCls


class VN196PayCls(PayBaseCls):
    """VN196Pay 适配 PayBaseCls 接口"""

    def __init__(self, channel_data, data_json=None):
        if data_json is None:
            data_json = {}
        self.channel_data = channel_data
        self.merchant_id = (channel_data.get('mch_id') or channel_data.get('merchant_id') or '').strip()
        self.secret_key = (channel_data.get('secret_key') or channel_data.get('mch_secretkey') or '').strip()
        self.base_url = (channel_data.get('mch_account') or '').strip() or 'https://api.shijiefuvnd.cfd'
        self.base_url = self.base_url.rstrip('/')

        self.orderId = data_json.get('orderId', '')
        self.amount = data_json.get('amount', 0)
        try:
            self.amount = float(self.amount)
        except (TypeError, ValueError):
            self.amount = 0
        self.notifyUrl = data_json.get('notifyUrl', '')
        self.callbackUrl = data_json.get('callbackUrl', '') or ''
        self.bankCode = data_json.get('bankCode', '')
        self.payee_account = data_json.get('payee_account', '')
        self.payee_owner = data_json.get('payee_owner', '')
        self.payMethod = data_json.get('payMethod', '')

    def _generate_signature(self, params, exclude_fields=None):
        """生成 MD5 签名（大写）"""
        if exclude_fields is None:
            exclude_fields = ['sign', 'pay_md5sign']
        
        filtered_params = {
            k: str(v) for k, v in params.items()
            if k not in exclude_fields and v is not None and str(v).strip() != ''
        }
        
        sorted_params = sorted(filtered_params.items())
        query_parts = [f"{key}={value}" for key, value in sorted_params]
        query_string = "&".join(query_parts) + f"&key={self.secret_key}"
        
        md5_hash = hashlib.md5(query_string.encode('utf-8')).hexdigest()
        return md5_hash.upper()

    def _post(self, path, payload):
        url = self.base_url + path
        try:
            r = requests.post(url, json=payload, headers=self.headers, timeout=30)
            return r.json()
        except Exception as e:
            return {"code": 500, "message": str(e), "error": "网络错误"}

    def create_payment_order(self):
        """创建代收订单"""
        _req_log = {
            'request_url': self.base_url + '/vn/ds_api',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }

        import time
        timestamp = str(int(time.time()))
        
        params = {
            'mer_id': self.merchant_id,
            'mer_no': self.orderId,
            'amount': str(int(self.amount)),
            'bank_name': 'VietQR',  # 固定值
            'notifyurl': self.notifyUrl,
            'timestamp': timestamp,
        }
        
        params['sign'] = self._generate_signature(params)
        _req_log['request_data'] = json.dumps(params)

        resp = self._post('/vn/ds_api', params)
        _req_log['response_code'] = resp.get('code') if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(resp) if isinstance(resp, dict) else str(resp)

        if resp.get('code') not in (200, '200', 0, '0', '00'):
            error_msg = resp.get('message') or resp.get('msg') or resp.get('returncode') or '下单失败'
            _req_log['error_text'] = str(error_msg)[:300]
            return {'status': False, 'msg': error_msg, 'log_dict': _req_log}

        data = resp.get('data') or resp
        pay_url = data.get('payUrl') or data.get('paymentUrl') or data.get('url') or data.get('qr_code') or ''
        channel_order_id = data.get('transaction_id') or data.get('orderNo') or data.get('mer_no') or self.orderId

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
        order_no = request_data.get('mer_no') or request_data.get('merchantOrderId') or ''
        amount = request_data.get('amount') or request_data.get('applyamount') or '0'
        sign = request_data.get('sign') or ''

        if not order_no:
            return False, 'mer_no 为空'

        expected_sign = self._generate_signature(request_data)
        received_sign = sign.upper()
        if expected_sign != received_sign:
            return False, '签名验证失败'

        try:
            amount = float(amount)
        except (TypeError, ValueError):
            amount = 0

        return_code = request_data.get('returncode') or request_data.get('code') or ''
        status_ok = return_code in ('00', '200', 200, 'success', 'SUCCESS')
        
        return True, {
            'amount': amount,
            'order_id': order_no,
            'statu': status_ok,
            'return_data': 'success',
        }

    def payment_order_query(self, order_id):
        """查询代收订单"""
        _req_log = {
            'request_url': self.base_url + '/mer-api/order-in/query',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }

        params = {
            'custId': self.merchant_id,
            'merchantOrderId': order_id,
        }
        
        if self.payMethod:
            params['payCode'] = self.payMethod

        params['sign'] = self._generate_signature(params)
        _req_log['request_data'] = json.dumps(params)

        resp = self._post('/mer-api/order-in/query', params)
        _req_log['response_code'] = resp.get('code') if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(resp) if isinstance(resp, dict) else str(resp)
        _req_log['error_text'] = ''
        _req_log['note'] = ''

        if resp.get('error'):
            return {'status': False, 'msg': resp.get('message', '查询失败'), 'log_dict': _req_log}

        data = resp.get('data') or resp
        pay_statu = 1 if data.get('status') in ('success', 'SUCCESS', '00', 'paid', '2') else 0
        amt = data.get('amount') or data.get('order_amount') or 0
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
                'channel_order_id': data.get('transaction_id') or data.get('platformOrderNo') or '',
            }
        }

    def create_payout_order(self):
        """创建代付订单"""
        _req_log = {
            'request_url': self.base_url + '/vn/df_api',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }

        if not self.payee_account or not self.payee_owner:
            _req_log['error_text'] = 'payee_account 或 payee_owner 为空'
            return {'status': False, 'msg': '代付参数错误', 'log_dict': _req_log}

        bank_name = self.bankCode or 'VIETCOMBANK'  # 默认银行

        params = {
            'mer_id': self.merchant_id,
            'mer_no': self.orderId,
            'amount': str(int(self.amount)),
            'bank_name': bank_name,
            'accountname': self.payee_owner,
            'cardnumber': self.payee_account,
            'notifyurl': self.notifyUrl,
        }

        params['pay_md5sign'] = self._generate_signature(params, exclude_fields=['pay_md5sign'])
        _req_log['request_data'] = json.dumps(params)

        resp = self._post('/vn/df_api', params)
        _req_log['response_code'] = resp.get('code') if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(resp) if isinstance(resp, dict) else str(resp)

        if resp.get('code') not in (200, '200', 0, '0', '00'):
            error_msg = resp.get('message') or resp.get('msg') or resp.get('returncode') or '下单失败'
            _req_log['error_text'] = str(error_msg)[:300]
            return {'status': False, 'msg': error_msg, 'log_dict': _req_log}

        data = resp.get('data') or resp
        channel_order_id = data.get('transaction_id') or data.get('orderNo') or data.get('mer_no') or self.orderId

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
        order_no = request_data.get('mer_no') or request_data.get('merchantOrderId') or ''
        amount = request_data.get('amount') or '0'
        sign = request_data.get('sign') or ''

        if not order_no:
            return False, 'mer_no 为空'

        expected_sign = self._generate_signature(request_data)
        received_sign = sign.upper()
        if expected_sign != received_sign:
            return False, '签名验证失败'

        try:
            amount = float(amount)
        except (TypeError, ValueError):
            amount = 0

        return_code = request_data.get('returncode') or request_data.get('code') or ''
        status_ok = return_code in ('00', '200', 200, 'success', 'SUCCESS')

        return True, {
            'order_id': order_no,
            'statu': status_ok,
            'amount': amount,
            'msg': request_data.get('message') or '',
            'return_data': 'success',
        }

    def payout_order_query(self, order_id):
        """查询代付订单"""
        _req_log = {
            'request_url': self.base_url + '/mer-api/order-out/query',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }

        params = {
            'custId': self.merchant_id,
            'merchantOrderId': order_id,
        }
        
        if self.payMethod:
            params['payCode'] = self.payMethod

        params['sign'] = self._generate_signature(params)
        _req_log['request_data'] = json.dumps(params)

        resp = self._post('/mer-api/order-out/query', params)
        _req_log['response_code'] = resp.get('code') if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(resp) if isinstance(resp, dict) else str(resp)
        _req_log['error_text'] = ''
        _req_log['note'] = ''

        if resp.get('error'):
            return {'status': False, 'msg': resp.get('message', '查询失败'), 'log_dict': _req_log}

        data = resp.get('data') or resp
        pay_statu = 1 if data.get('status') in ('success', 'SUCCESS', '00', 'paid', '3') else 0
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
                'channel_order_id': data.get('transaction_id') or data.get('platformOrderNo') or '',
            }
        }

    def get_balance(self):
        """查询余额"""
        _req_log = {
            'request_url': self.base_url + '/mer-api/mer-balance/query',
            'request_type': 'post',
            'request_data': '',
            'create_time': datetime.datetime.now(),
        }

        params = {
            'custId': self.merchant_id,
            'payCode': 'vn',  # 越南
        }

        params['sign'] = self._generate_signature(params)
        _req_log['request_data'] = json.dumps(params)

        resp = self._post('/mer-api/mer-balance/query', params)
        _req_log['response_code'] = resp.get('code') if isinstance(resp.get('code'), int) else 200
        _req_log['response_data'] = json.dumps(resp) if isinstance(resp, dict) else str(resp)

        if resp.get('error'):
            _req_log['error_text'] = (resp.get('message') or resp.get('error', ''))[:300]
            return {'status': False, 'msg': resp.get('message', '查询余额失败'), 'log_dict': _req_log}

        data = resp.get('data') or resp
        balance = data.get('balance') or data.get('amount') or 0
        try:
            balance = float(balance)
        except (TypeError, ValueError):
            balance = 0
        _req_log['error_text'] = ''
        _req_log['note'] = ''
        return {'status': True, 'msg': '', 'log_dict': _req_log, 'balance': balance}
