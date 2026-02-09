import hashlib
import json
import requests
import datetime
from models.third_party_table import ThreePartyAPiConfigTable, ChannelApiLogTable, ThreePartyPaymentConfigTable
from constants import EncryptTypes, ThreepartyApiTypes, BalanceAmountApiParames, REQUEST_METHOD, fieldTypes, PaymentParames



# 生成签名函数
def md5_generate_sign(data, MERCHANT_SECRET, sign_k='sign'):
    sorted_items = sorted(data.items())
    sign_str = '&'.join([f"{k}={v}" for k, v in sorted_items])
    sign_str += f"&{sign_k}={MERCHANT_SECRET}"
    return hashlib.md5(sign_str.encode('utf-8')).hexdigest()


def get_json_value(json_data, path, separator='/'):
    """
    获取多层嵌套 JSON（字典）中指定路径的键值

    :param json_data: 多层嵌套的字典（JSON 对象）
    :param path: 路径字符串，如 "a/b/c"
    :param separator: 路径分隔符，默认为 '/'
    :return: 对应的值，如果路径不存在则返回 None
    """
    try:
        keys = path.split(separator)
        current = json_data
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return ''  # 路径不存在
        return current
    except:
        return ''



def get_payment_fields_col(three_party_data, fields_col, is_null_value_encrypt, order_data):
    data = ThreePartyPaymentConfigTable.find_many({
        'three_party_uuid': '',
    })

    _body = {}
    sgin_field = ''
    encrypt_data = {}
    for _ff in fields_col:
        # 系统字段参数
        sys_fields = _ff.get('sys_fields') or ''
        # 映射接口字段参数
        api_field = _ff.get('api_field') or ''
        # 参数固定值
        value = _ff.get('value') or ''
        # 字段类型
        field_type = _ff.get('field_type') or ''
        # 是否参与加密
        is_encrypt = _ff.get('is_encrypt') or False
        if not api_field:
            api_field = sys_fields
        if not value:
            if sys_fields == PaymentParames.amount:
                value = order_data.get('amount') or 0
                if not value:
                    return False, '金额未设置！'
            if sys_fields == PaymentParames.pay_type:
                value = order_data.get('amount') or 0
                if not value:
                    return False, '支付类型未设置！'
            if sys_fields == PaymentParames.mch_order_id:
                value = order_data.get('order_id') or 0
                if not value:
                    return False, '订单号未设置！'
            if sys_fields == PaymentParames.notifyurl:
                value = order_data.get('callback_url') or 0
                if not value:
                    return False, '回调地址未设置！'
            if sys_fields == PaymentParames.callbackurl:
                value = order_data.get('back_url') or 0
                if not value:
                    return False, '跳转地址未设置！'
        try:
            if field_type == fieldTypes.Int:
                value = int(value or 0)
            if field_type == fieldTypes.Float:
                value = float(value or 0)
            if field_type == fieldTypes.String:
                value = str(value or '')
        except:
            pass
        _body[api_field] = value
        if is_encrypt:
            if not value:
                if is_null_value_encrypt:
                    encrypt_data[api_field] = value
            else:
                encrypt_data[api_field] = value
        if sys_fields == BalanceAmountApiParames.sign:
            sgin_field = api_field
    return {
        'body_data': _body,
        'sgin_field': sgin_field,
        'encrypt_data': encrypt_data,
    }


# 构造请求数据
def generate_body(three_party_data, api_data, api_config):
    mch_id = three_party_data.get('mch_id') or ''
    MERCHANT_SECRET = three_party_data.get('mch_secretkey') or ''

    # 加密配置
    encrypt_type = api_config.get('encrypt_type') or EncryptTypes.not_encrypt
    is_null_value_encrypt = api_config.get('is_null_value_encrypt') or False

    _body = {}
    encrypt_data = {}
    # api类型
    if api_data.get('api_type') == ThreepartyApiTypes.get_balance:
        sgin_field = ''
        fields_col = api_config.get('fields_col') or []
        add_fields = api_config.get('add_fields') or []
        for _ff in fields_col:
            sys_fields = _ff.get('sys_fields') or ''
            api_field = _ff.get('api_field') or ''
            value = _ff.get('value') or ''
            is_encrypt = _ff.get('is_encrypt') or False
            if not sys_fields or not api_field:
                continue
            if sys_fields == BalanceAmountApiParames.mch_id:
                if not value:
                    value = mch_id
                _body[api_field] = value
            if is_encrypt:
                if not value:
                    if is_null_value_encrypt:
                        encrypt_data[api_field] = value or mch_id
                else:
                    encrypt_data[api_field] = value or mch_id
            if sys_fields == BalanceAmountApiParames.sign:
                sgin_field = api_field
        for _ff in add_fields:
            is_encrypt = _ff.get('is_encrypt') or False
            keyl = _ff.get('key') or ''
            value = _ff.get('value') or ''
            if not keyl or not value:
                continue
            _body[keyl] = value
            if is_encrypt:
                encrypt_data[keyl] = value
        if sgin_field and encrypt_data and encrypt_type != EncryptTypes.not_encrypt:
            _mdd = ''
            if encrypt_type == EncryptTypes.md5:
                _mdd = md5_generate_sign(encrypt_data, MERCHANT_SECRET, sign_k=sgin_field)
            if _mdd:
                _body[sgin_field] = _mdd
        return True, _body

    sgin_field = ''
    fields_col = api_config.get('fields_col') or []
    add_fields = api_config.get('add_fields') or []
    _res = get_payment_fields_col(three_party_data, fields_col, is_null_value_encrypt)
    sgin_field = _res.get('sgin_field')
    _body.update(_res.get('body_data'))
    encrypt_data.update(_res.get('encrypt_data'))
    for _ff in add_fields:
        is_encrypt = _ff.get('is_encrypt') or False
        keyl = _ff.get('key') or ''
        value = _ff.get('value') or ''
        if not keyl or not value:
            continue
        _body[keyl] = value
        if is_encrypt:
            encrypt_data[keyl] = value
    if sgin_field and encrypt_data and encrypt_type != EncryptTypes.not_encrypt:
        _mdd = ''
        if encrypt_type == EncryptTypes.md5:
            _mdd = md5_generate_sign(encrypt_data, MERCHANT_SECRET, sign_k=sgin_field)
        if _mdd:
            _body[sgin_field] = _mdd
    return True, _body


# 构造header
def generate_header(api_config):
    header = {}
    header_col = api_config.get('fields_col') or []
    for vll in header_col:
        keyl = vll.get('key')
        value = vll.get('value') or ''
        if not keyl and not value:
            continue
        header[keyl] = value
    return header

# 获取三方余额
def three_party_balance(three_party_data, api_data):
    api_config = ThreePartyAPiConfigTable.find_one({
        'three_party_api_uuid': api_data.get('uuid')
    }) or {}
    if not api_config:
        return {'status': False, 'msg': "获取余额方式未配置！"}
    _req_log = {
        "three_party_api_uuid": api_data.get("uuid"),
        "three_party_uuid": api_data.get("three_party_uuid"),
    }
    url = api_config.get('api_url') or ''
    request_method = api_config.get('request_method') or ''
    return_data = api_config.get('return_data') or {}
    if not request_method or not url:
        return {'status': False, 'msg': "请求信息未配置完整！"}

    crrtime = datetime.datetime.now()
    headers = {
        "User-Agent": "My User Agent 1.0",
        "Content-Type": "application/json"
    }
    headers.update(generate_header(api_config))
    _RES, _body = generate_body(three_party_data, api_data,api_config)
    if not _RES:
        return {'status': False, 'msg': _RES}

    _req_log['request_url'] = url
    _req_log['request_type'] = request_method
    _req_log['request_data'] = json.dumps(_body)
    _req_log['create_time'] = crrtime
    try:
        if request_method == REQUEST_METHOD.POST:
            response = requests.post(url=url, data=json.dumps(_body), headers=headers, timeout=30)
        else:
            response = requests.get(url=url, params=_body, headers=headers, timeout=30)
        status_code = response.status_code
        _req_log['response_code'] = status_code
        if status_code == 200:
            data_josn = response.json()
            _req_log['response_data'] = json.dumps(data_josn)
            balance_amount_field = return_data.get('balance_amount_field') or ''
            get_statu_field = return_data.get('get_statu_field') or ''
            success_value = return_data.get('success_value') or ''
            msg_field = return_data.get('msg_field') or ''
            get_statu_vv = get_json_value(data_josn, get_statu_field, separator='<')
            balance = get_json_value(data_josn, balance_amount_field, separator='<')
            _msg_data = get_json_value(data_josn, msg_field, separator='<')
            if str(get_statu_vv) == success_value and str(balance):
                try:
                    balance = float(balance)
                except:
                    _req_log['error_text'] = f'响应金额错误！金额：{balance}'
                    _req_log['note'] = ''
                    ChannelApiLogTable.insert_one(_req_log)
                    return {'status': False, 'msg': f'响应金额错误！金额：{balance}'}
                _req_log['error_text'] = ''
                _req_log['note'] = ''
                ChannelApiLogTable.insert_one(_req_log)
                return {'status': True, 'msg': '', 'balance': balance}
            _req_log['error_text'] = _msg_data or '未请求到金额信息！'
            _req_log['note'] = ''
            ChannelApiLogTable.insert_one(_req_log)
            return {'success': False, 'msg': _msg_data or '未请求到金额信息！'}
        _req_log['response_data'] = str(response.text)[:300]
        _req_log['error_text'] = '响应错误！'
        _req_log['note'] = ''
        ChannelApiLogTable.insert_one(_req_log)
        return {'status': False, 'msg': '响应错误！'}
    except Exception as e:
        _req_log['response_code'] = 400
        _req_log['error_text'] = str(e)[:300]
        _req_log['note'] = '请求出错！'
        ChannelApiLogTable.insert_one(_req_log)
        return {'status': False, 'msg': str(e)[:300]}


# 代收下单
def three_party_payment(three_party_data, api_data, order_data):
    # 获取API配置
    api_config = ThreePartyAPiConfigTable.find_one({
        'three_party_api_uuid': api_data.get('uuid')
    }) or {}
    if not api_config:
        return {'status': False, 'msg': "代收下单方式未配置！"}

    _req_log = {
        "three_party_api_uuid": api_data.get("uuid"),
        "three_party_uuid": api_data.get("three_party_uuid"),
    }
    url = api_config.get('api_url') or ''
    request_method = api_config.get('request_method') or ''
    return_data = api_config.get('return_data') or {}
    if not request_method or not url:
        return {'status': False, 'msg': "请求信息未配置完整！"}

    crrtime = datetime.datetime.now()
    headers = {
        "User-Agent": "My User Agent 1.0",
        "Content-Type": "application/json"
    }
    headers.update(generate_header(api_config))
    _RES, _body = generate_body(three_party_data, api_data, api_config)
    if not _RES:
        return {'status': False, 'msg': _RES}

    _req_log['request_url'] = url
    _req_log['request_type'] = request_method
    _req_log['request_data'] = json.dumps(_body)
    _req_log['create_time'] = crrtime
    try:
        if request_method == REQUEST_METHOD.POST:
            response = requests.post(url=url, data=json.dumps(_body), headers=headers, timeout=30)
        else:
            response = requests.get(url=url, params=_body, headers=headers, timeout=30)
        status_code = response.status_code
        _req_log['response_code'] = status_code
        if status_code == 200:
            data_josn = response.json()
            _req_log['response_data'] = json.dumps(data_josn)
            get_statu_field = return_data.get('get_statu_field') or ''
            success_value = return_data.get('success_value') or ''
            msg_field = return_data.get('msg_field') or ''
            pay_url_js_path = return_data.get('pay_url') or ''
            get_statu_vv = get_json_value(data_josn, get_statu_field, separator='>')
            pay_url = get_json_value(data_josn, pay_url_js_path, separator='>')
            _msg_data = get_json_value(data_josn, msg_field, separator='>')
            if str(get_statu_vv) == success_value and str(pay_url):
                if not pay_url.startswith('http'):
                    _req_log['error_text'] = f'响应支付地址错误！地址：{pay_url}'
                    _req_log['note'] = ''
                    ChannelApiLogTable.insert_one(_req_log)
                    return {'status': False, 'msg': f'响应支付地址错误！地址：{pay_url}'}
                _req_log['error_text'] = ''
                _req_log['note'] = ''
                ChannelApiLogTable.insert_one(_req_log)
                return {'status': True, 'msg': '', 'pay_url': pay_url}
            _req_log['error_text'] = _msg_data or '下单失败！'
            _req_log['note'] = ''
            ChannelApiLogTable.insert_one(_req_log)
            return {'success': False, 'msg': _msg_data or '下单失败！原因：'}
        _req_log['response_data'] = str(response.text)[:300]
        _req_log['error_text'] = '响应错误！'
        _req_log['note'] = ''
        ChannelApiLogTable.insert_one(_req_log)
        return {'status': False, 'msg': '响应错误！'}
    except Exception as e:
        _req_log['response_code'] = 400
        _req_log['error_text'] = str(e)[:300]
        _req_log['note'] = '请求出错！'
        ChannelApiLogTable.insert_one(_req_log)
        return {'status': False, 'msg': str(e)[:300]}



