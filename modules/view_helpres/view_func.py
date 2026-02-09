import uuid, time, json, secrets, pymongo, datetime, requests, hashlib
from models.mer_table import MerchantTable, MerFundflowTable, MchWalletTable, MerchantDayTotalTable
from models.pay_table import CollectionOrderTable, PayCallbackLogTable, paymentOrderProcessTable, TunnelTable
from constants import CallbankType, CallbackState, BILL_STATEMEN_TYPES, PAY_STATUS, ThreepartyApiTypes, GLOBAL_PROJECT_CONFIG
from models.payout_table import payoutOrderTable, payoutCallbackLogTable
from modules.proj_mod.third_party import PayModuleCls
from models.third_party_table import ChannelApiLogTable, ThreePartyPaymentConfigTable, ThreePartyBankTable
from site_exts import mcr



def generate_sign(data, MERCHANT_SECRET):
    # 过滤掉值为 None 或空字符串的字段
    filtered_items = {k: v for k, v in data.items() if v not in [None, '']}
    sorted_items = sorted(filtered_items.items())
    sign_str = '&'.join([f"{k}={v}" for k, v in sorted_items])
    sign_str += f"&key={MERCHANT_SECRET}"
    return sign_str, hashlib.md5(sign_str.encode('utf-8')).hexdigest()


# 创建代收订单号
def collection_generate_unique_order_id():
    ts = int(time.time() * 1000)
    rand = secrets.randbelow(100_000_000)   # 8位随机
    return f"R{ts}{rand:08d}"


# 创建代付订单号
def payout_generate_unique_order_id():
    ts = int(time.time() * 1000)
    rand = secrets.randbelow(100_000_000)   # 8位随机
    return f"Y{ts}{rand:08d}"


# 创建批量下发订单号
def p_payout_generate_unique_order_id():
    ts = int(time.time() * 1000)
    rand = secrets.randbelow(100_000_000)   # 8位随机
    return f"P{ts}{rand:08d}"


# 创建其他系统订单号
def system_generate_unique_order_id():
    ts = int(time.time() * 1000)
    rand = secrets.randbelow(100_000_000)   # 8位随机
    return f"P{ts}{rand:08d}"


# 代收订单回调
def callback_payOrder(order_uuid, order_dict={}, is_manual=False, admin_uuid='', note=''):
    '''
    代收订单回调
    '''
    if not order_dict:
        order_dict = CollectionOrderTable.find_one({'uuid': order_uuid})
        if not order_dict:
            return False, '订单数据不存在！'

    if PayCallbackLogTable.find_one({'order_uuid': order_dict.get("uuid"), 'statu': True}):
        return False, ''

    tunnel_data = TunnelTable.find_one({'uuid': order_dict.get("tunnel_uuid")}) or {}

    callback_url = order_dict.get('callback_url')
    req_data = {
        'mchId': order_dict.get('merchant_id') or '',
        'mchOrderId': order_dict.get('merchant_order_id') or '',
        'amount':  format(order_dict.get('order_amount') or 0, ".2f"),
        'payAmount': format(order_dict.get('actual_amount') or 0, ".2f"),
        'isPaid': 1 if order_dict.get('pay_statu') == PAY_STATUS.ispay else 0,
        'payMethod': tunnel_data.get('code'),
        'systemOrderNo': order_dict.get('order_id'),
    }
    merchant_data = MerchantTable.find_one({'merchant_id': order_dict.get('merchant_id')})
    if not merchant_data:
        return False, '数据错误!'

    dataStr, sign = generate_sign(req_data,merchant_data.get('secret_key'))
    req_data['sign'] = sign

    callbackLog = {
        'order_uuid': order_uuid,
        'order_id': order_dict.get('order_id'),
        'merchant_uuid': merchant_data.get('uuid'),
        'request_text': json.dumps(req_data),
        'affidavit_text': dataStr,
        'callback_url': callback_url,
    }
    if is_manual:
        callback_type = CallbankType.MANUAL
    else:
        callback_type = CallbankType.AUTOMATIC
    callbackLog['callback_type'] = callback_type
    if admin_uuid:
        callbackLog['admin_uuid'] = admin_uuid

    crrtime = datetime.datetime.now()
    try:
        headers = {
            "User-Agent": "My User Agent 1.0",
            "Content-Type": "application/json",
        }
        res = requests.post(url=callback_url, data=json.dumps(req_data), headers=headers, timeout=20)
        callbackLog['response_code'] = res.status_code or 501
        if res.status_code == 200 and res.text in ['success', 'SUCCESS']:
            callbackLog['statu'] = True
            callbackLog['response_text'] = str(res.text)[:300]
        else:
            callbackLog['statu'] = False
            callbackLog['response_text'] = str(res.text)[:300]
        callbackLog['note'] = note
    except Exception as e:
        callbackLog['response_code'] = 500
        callbackLog['statu'] = False
        callbackLog['note'] = str(e)
        callbackLog['response_text'] = ''
    callbackLog['create_time'] = crrtime
    callbackLog['agentadmin_uuid'] = merchant_data.get('agentadmin_uuid')
    PayCallbackLogTable.insert_one(callbackLog)

    if callbackLog.get('statu'):
        if order_dict.get('callback_statu') != CallbackState.SUCCESS:
            update_dict = {
                'callback_statu': CallbackState.SUCCESS,
                'callback_time': crrtime,
                'callback_type': callback_type,
            }
            order_time = order_dict.get('order_time')
            if order_time:
                success_seconds = int((crrtime - order_time).seconds)
                update_dict['success_seconds'] = success_seconds
            if order_dict.get('is_lose'):
                update_dict['lose_note'] = '已处理'
                update_dict['lose_dealwith_statu'] = True
                update_dict['lose_dealwith_time'] = crrtime
            CollectionOrderTable.update_one({'uuid': order_uuid}, {'$set': update_dict})
        paymentOrderProcessTable.insert_one({
            'order_id': order_dict.get('order_id'),
            'text': f'订单回调成功，回调类型：{ "手动" if is_manual else "自动" }'
        })
        return True, ''
    if order_dict.get('callback_statu') in [CallbackState.NOT_CALLEDBACK, CallbackState.PROGRESS, CallbackState.FAILED]:
        callback_count = order_dict.get('callback_count') or 0
        callback_count += 1
        update_dict = {
            'callback_statu': CallbackState.FAILED,
            'callback_type': callback_type,
            "callback_time": datetime.datetime.now(),
            'callback_count': callback_count,
        }
        CollectionOrderTable.update_one({'uuid': order_uuid}, {'$set': update_dict})
        paymentOrderProcessTable.insert_one({
            'order_id': order_dict.get('order_id'),
            'text': f'订单回调失败，回调类型：{ "手动" if is_manual else "自动" }'
        })
    return False, '回调失败！'


# 代付订单回调
def payoutCallbackOrderFunc(order_uuid, order_dict={}, is_manual=False, admin_uuid='', msg='', note=''):
    if not order_dict:
        order_dict = payoutOrderTable.find_one({'uuid': order_uuid})
        if not order_dict:
            return False, '订单数据不存在！'

    _msg = ''
    if order_dict.get('pay_statu') == PAY_STATUS.ispay:
        isPaid = 1
        _msg = 'success'
    elif order_dict.get('pay_statu') in [PAY_STATUS.pay_reject,PAY_STATUS.pay_failed]:
        isPaid = 2
        _msg = 'error'
    else:
        _msg = 'error'
        isPaid = 0
    callback_url = order_dict.get('callback_url')
    req_data = {
        'mchId': order_dict.get('merchant_id') or '',
        'mchOrderId': order_dict.get('merchant_order_id') or '',
        'amount': format(order_dict.get('order_amount') or 0, ".2f"),
        'costFee': format(order_dict.get('repay_amount') or 0, ".2f"),
        'isPaid': isPaid,
        'msg': msg or _msg,
    }

    merchant_data = MerchantTable.find_one({'merchant_id': order_dict.get('merchant_id')})
    if not merchant_data:
        return False, '数据错误!'

    dataStr, sign = generate_sign(req_data,merchant_data.get('secret_key'))
    req_data['sign'] = sign
    callbackLog = {
        'order_uuid': order_uuid,
        'order_id': order_dict.get('order_id'),
        'merchant_uuid': merchant_data.get('uuid'),
        'request_text': json.dumps(req_data),
        'affidavit_text': dataStr,
        'callback_url': callback_url,
    }
    if is_manual:
        callback_type = CallbankType.MANUAL
    else:
        callback_type = CallbankType.AUTOMATIC
    callbackLog['callback_type'] = callback_type
    if admin_uuid:
        callbackLog['admin_uuid'] = admin_uuid

    crrtime = datetime.datetime.now()
    try:
        headers = {
            "User-Agent": "My User Agent 1.0",
            "Content-Type": "application/json"
        }
        res = requests.post(url=callback_url, data=json.dumps(req_data), headers=headers, timeout=30)
        callbackLog['response_code'] = res.status_code or 501
        if res.status_code == 200 and res.text in ['success', 'SUCCESS']:
            callbackLog['statu'] = True
            callbackLog['note'] = ''
            callbackLog['response_text'] = str(res.text)[:300]
        else:
            callbackLog['statu'] = False
            callbackLog['response_text'] = str(res.text)[:300]
            callbackLog['note'] = ''
        callbackLog['note'] = note
    except Exception as e:
        callbackLog['response_code'] = 500
        callbackLog['statu'] = False
        callbackLog['note'] = str(e)
        callbackLog['response_text'] = ''
    callbackLog['create_time'] = crrtime
    callbackLog['agentadmin_uuid'] = merchant_data.get('agentadmin_uuid')
    payoutCallbackLogTable.insert_one(callbackLog)

    if callbackLog.get('statu'):
        if order_dict.get('callback_statu') != CallbackState.SUCCESS:
            update_dict = {
                'callback_statu': CallbackState.SUCCESS,
                'callback_time': crrtime,
                'callback_type': callback_type,
            }
            order_time = order_dict.get('order_time')
            if order_time:
                success_seconds = int((crrtime - order_time).seconds)
                update_dict['success_seconds'] = success_seconds
            payoutOrderTable.update_one({'uuid': order_uuid}, {'$set': update_dict})
        return True, ''

    if order_dict.get('callback_statu') in [CallbackState.NOT_CALLEDBACK, CallbackState.FAILED]:
        callback_count = order_dict.get('callback_count') or 0
        callback_count += 1
        update_dict = {
            'callback_statu': CallbackState.FAILED,
            'callback_type': callback_type,
            'callback_count': callback_count,
            "callback_time": datetime.datetime.now(),
        }
        payoutOrderTable.update_one({'uuid': order_uuid}, {'$set': update_dict})
    return False, '回调失败！'



# 代付订单创建
def payout_channel_create(three_party_data, order_data):
    amount = order_data.get('order_amount')
    bankCode = order_data.get('payee_bank_code')

    amount_min = three_party_data.get('amount_min')
    amount_max = three_party_data.get('amount_max')
    if amount_min and amount < amount_min:
        return False, '订单金额小于最小金额！'
    if amount_max and amount > amount_max:
        return False, '订单金额大于最大金额！'

    module_code = three_party_data.get('module_code')
    if not module_code:
        return False, '无处理方式 01！'
    pay_channel_cls = PayModuleCls.module_cls.get(module_code)
    if not pay_channel_cls:
        return False, '无处理方式 02！'

    api_domain = GLOBAL_PROJECT_CONFIG.get('API_MAIN_DOMAIN') or ''
    tp_bank_data = ThreePartyBankTable.find_one({
        'three_party_uuid': three_party_data.get('uuid'),
        'bank_code': bankCode,
    }) or {}

    _channel_d = {
        "mch_id": three_party_data.get("mch_id", ""),
        "secret_key": three_party_data.get("mch_secretkey", ""),
        "secret_key2": three_party_data.get("mch_secretkey2", ""),
        "public_key": three_party_data.get("public_key", ""),
        "country": three_party_data.get("country", ""),
        "mch_account": three_party_data.get("mch_account", ""),
    }
    _info = {
        'orderId': order_data.get('order_id'),
        'amount': order_data.get('order_amount'),
        'payee_account': order_data.get('payee_account'),
        'payee_owner': order_data.get('payee_owner'),
        'bankCode': tp_bank_data.get('three_party_bank_code'),
        'notifyUrl': f'https://{api_domain}/api/payout/callback/{three_party_data.get("uuid")}',
        # 'notifyUrl': f'https://api.kj1616.com/api/payout/callback/{three_party_data.get("uuid")}',
    }
    _res = pay_channel_cls(_channel_d, _info).create_payout_order()
    _api_log = {
        "api_type": ThreepartyApiTypes.payout,
        'three_party_uuid': three_party_data.get('uuid'),
    }
    _api_log.update(_res.get('log_dict') or {})
    ChannelApiLogTable.insert_one(_api_log)
    if not _res.get('status'):
        return False, _res.get('msg') or '下单失败！'

    order_info = _res.get('order_info') or {}
    _update = {
        'three_party_uuid': three_party_data.get('uuid'),
        'pay_statu': PAY_STATUS.paying,
        'channel_order_id': order_info.get('channel_order_id'),
    }
    payoutOrderTable.update_one({'order_id': order_data.get('order_id')}, {'$set': _update})
    return True, ''



def get_eror_func(msg, set_rejection_information):
    if not set_rejection_information or not set_rejection_information.strip():
        return
    for t in set_rejection_information.split('\n'):
        ttl = t.split('=')
        if len(ttl) != 2:
            continue
        m1 = str(msg).replace(' ','').replace('\t','').upper()
        m2 = str(ttl[0]).replace(' ','').replace('\t','').upper()
        if m2 in m1:
            return ttl[1]


def check_is_zfsf(msg, set_rejection_information):
    if not set_rejection_information or not set_rejection_information.strip():
        return
    for t in set_rejection_information.split('\n'):
        if '===' not in t:
            continue
        m1 = str(msg).replace(' ','').replace('\t','').upper()
        m2 = str(t).replace(' ','').replace('\t','').replace('===','').upper()
        if m2 in m1:
            return True



#####################     资金变动     ############################


# 添加资金变动进程
def mch_consume_fund_changes(merchant_id, data):
    # 写入 Redis Stream 队列
    stream_key = f"fund_stream:{merchant_id}"
    mcr.xadd(stream_key, data, maxlen=3000, approximate=True)

# 商户金额调整
def MerchantUpdateAmout_func(amount, merchant_uuid, wallet_type_uuid, is_add=True, wallet_type=''):
    merchant_data = MerchantTable.find_one({'uuid': merchant_uuid}) or {}
    if not merchant_data:
        return False, ''
    if not amount:
        return False, ''
    if not is_add:
        amount = round(-1 * amount, 2)

    mw_data = MchWalletTable.find_one({'wallet_type_uuid': wallet_type_uuid, 'mch_uuid': merchant_uuid})
    mw_data = MchWalletTable.collection().find_one_and_update(
        {'_id': mw_data.get('_id')},
        {'$inc': {'balance_amount': amount, 'bill_statement_index': 1}},
        upsert=False,
        return_document=pymongo.ReturnDocument.AFTER
    ) or {}
    merchant_data = MerchantTable.collection().find_one_and_update(
        {'_id': merchant_data.get('_id')},
        {'$inc': {'bill_statement_index': 1}},
        upsert=False,
        return_document=pymongo.ReturnDocument.AFTER
    ) or {}
    balance_amount = mw_data.get('balance_amount') or 0
    freeze_amount = merchant_data.get('freeze_amount') or 0
    bill_statement_index = merchant_data.get('bill_statement_index')
    _data = {
        "balance_amount": balance_amount or 0,
        "freeze_amount": freeze_amount or 0,
        "bill_statement_index": bill_statement_index or 1,
    }
    return True, _data


# 代收金额添加
def payment_add_amount(order_uuid='', order_data={}, merchant_data={}):
    if not order_data:
        order_data = CollectionOrderTable.find_one({'uuid': order_uuid}) or {}
    if not order_data:
        return
    payment_channel_data = ThreePartyPaymentConfigTable.find_one({'uuid': order_data.get('payment_channel_uuid')}) or {}
    if not payment_channel_data:
        return

    actual_amount = order_data.get('actual_amount') or 0
    if not actual_amount:
        return

    if not merchant_data:
        merchant_data = MerchantTable.find_one({'merchant_id': order_data.get('merchant_id')}) or {}
    if not merchant_data:
        return

    order_id = order_data.get('order_id') or ''
    merchant_order_id = order_data.get('merchant_order_id') or ''
    if MerFundflowTable.find_one({'bill_type': BILL_STATEMEN_TYPES.INCOME_ORDER, 'order_id': order_id}):
        return
    repay_amount = order_data.get('repay_amount') or 0
    funds_amount = actual_amount - repay_amount

    unique_key = f"lock:action:payment_add_amount_{order_data.get('uuid')}"  # 每个订单一个锁
    lock_id = str(uuid.uuid4())
    # 尝试加锁（10 秒过期）
    got_lock = mcr.set(unique_key, lock_id, nx=True, ex=10)
    if not got_lock:
        return

    try:
        _ddd = {
            'order_id': order_id,
            'bill_type': BILL_STATEMEN_TYPES.INCOME_ORDER,
            'merchant_order_id': merchant_order_id,
            'merchant_uuid': merchant_data.get('uuid'),
            'merchant_id': merchant_data.get('merchant_id'),
            'amount': float(actual_amount),
            'repay_amount': repay_amount,
            'funds_amount': float(funds_amount),
            'note': '',
            "wallet_type_uuid": payment_channel_data.get('wallet_type_uuid'),
            "three_party_uuid": payment_channel_data.get('three_party_uuid'),
        }
        mch_consume_fund_changes(merchant_data.get('merchant_id'), {'data': json.dumps(_ddd)})
        return True
    finally:
        # 解锁：Lua 脚本保证原子性
        unlock_script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """
        mcr.eval(unlock_script, 1, unique_key, lock_id)


# 代付金额扣除
def payout_deduct(order_uuid='', order_data={}, merchant_data={}):
    if not order_data:
        order_data = payoutOrderTable.find_one({'uuid': order_uuid}) or {}
    if not order_data:
        return

    order_amount = order_data.get('order_amount')
    repay_amount = order_data.get('repay_amount')
    wallet_type_uuid = order_data.get('wallet_type_uuid')
    _amount = order_amount + repay_amount

    if MerFundflowTable.find_one({
        'bill_type': BILL_STATEMEN_TYPES.PAY_PAYOUT,
        'order_id': order_data.get('order_id'),
        'merchant_uuid': merchant_data.get('uuid')
    }):
        return True

    unique_key = f"lock:action:payout_deduct_{order_data.get('uuid')}"  # 每个订单一个锁
    lock_id = str(uuid.uuid4())
    # 尝试加锁（10 秒过期）
    got_lock = mcr.set(unique_key, lock_id, nx=True, ex=10)
    if not got_lock:
        return

    try:
        _ddd = {
            'merchant_uuid': merchant_data.get('uuid'),
            'merchant_id': merchant_data.get('merchant_id'),
            'amount': int(order_amount),
            'repay_amount': repay_amount,
            'funds_amount': _amount,
            'note': '',
            'bill_type': BILL_STATEMEN_TYPES.PAY_PAYOUT,
            'order_id': order_data.get('order_id'),
            'merchant_order_id': order_data.get('merchant_order_id'),
            'wallet_type_uuid': wallet_type_uuid,
        }
        mch_consume_fund_changes(merchant_data.get('merchant_id'), {'data': json.dumps(_ddd)})
        return True
    finally:
        # 解锁：Lua 脚本保证原子性
        unlock_script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """
        mcr.eval(unlock_script, 1, unique_key, lock_id)


# 代付金额退回
def payout_goback(order_uuid='', order_data={}, merchant_data={}):
    if not order_data:
        order_data = payoutOrderTable.find_one({'uuid': order_uuid}) or {}
    if not order_data:
        return
    order_amount = order_data.get('order_amount')
    repay_amount = order_data.get('repay_amount')
    wallet_type_uuid = order_data.get('wallet_type_uuid')
    _amount = order_amount + repay_amount

    if MerFundflowTable.find_one({'bill_type': BILL_STATEMEN_TYPES.PAY_BEHALF_GOBACK, 'order_id': order_data.get('order_id')}):
        return True

    unique_key = f"lock:action:payout_goback_{order_data.get('uuid')}"  # 每个订单一个锁
    lock_id = str(uuid.uuid4())
    # 尝试加锁（10 秒过期）
    got_lock = mcr.set(unique_key, lock_id, nx=True, ex=10)
    if not got_lock:
        return

    try:
        _ddd = {
            'merchant_uuid': merchant_data.get('uuid'),
            'merchant_id': merchant_data.get('merchant_id'),
            'amount': int(order_amount),
            'repay_amount': repay_amount,
            'funds_amount': _amount,
            'bill_type': BILL_STATEMEN_TYPES.PAY_BEHALF_GOBACK,
            'order_id': order_data.get('order_id'),
            'merchant_order_id': order_data.get('merchant_order_id'),
            'wallet_type_uuid': wallet_type_uuid,
            'note': '',
        }
        mch_consume_fund_changes(merchant_data.get('merchant_id'), {'data': json.dumps(_ddd)})
        return True
    finally:
        # 解锁：Lua 脚本保证原子性
        unlock_script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """
        mcr.eval(unlock_script, 1, unique_key, lock_id)
    return True


# 批量下发号码积累
