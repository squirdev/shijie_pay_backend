import random, datetime
from models.third_party_table import (
    ChannelApiLogTable, ThreePartyPaymentConfigTable, ThreePartyTable, ThreePartyBankTable
)
from models.mer_table import MerClassifyTunnelTable, MerchantClassifyTable
from models.pay_table import TunnelRateTable
from modules.proj_mod.third_party import PayModuleCls
from constants import ThreepartyApiTypes, GLOBAL_PROJECT_CONFIG
from models.site_table import AtomCountTable


# 代收API-获取可用处理三方
def getAvailable_sf(tunnel_data, payAmount, bank_code=''):
    ppls = ThreePartyPaymentConfigTable.find_many({
        'statu': True,
        'amount_min': {'$lte': payAmount},
        'amount_max': {'$gte': payAmount},
        'tunnel_uuid': tunnel_data.get('uuid'),
    })
    if not ppls:
        return False, '暂无可用收款方式01！'

    ist_ppls = []
    for ppl in ppls:
        sf_data = ThreePartyTable.find_one({
            'uuid': ppl.get('three_party_uuid'),
        })
        if not sf_data:
            continue
        if not sf_data.get('payment_statu'):
            continue
        ppl['sf_data'] = sf_data
        ist_ppls.append(ppl)
    if not ist_ppls:
        return False, '暂无可用收款方式02！'

    return True, ist_ppls


# 代收-API检测处理
def pay_control_func(tunnel_data, merchant_data, payAmount, bank_code=''):
    if not merchant_data.get('statu'):
        return False, '当前商户已停用！'

    if not tunnel_data.get('tunnel_statu'):
        return False, '当前支付通道状态不可用!'

    MerchantClassify_data = MerchantClassifyTable.find_one({'uuid': merchant_data.get('merchant_classify_uuid')})
    if not MerchantClassify_data:
        return False, '当前商户异常！'

    MerchantClassify_t_data = MerClassifyTunnelTable.find_one({
        'classify_uuid': merchant_data.get('merchant_classify_uuid'), 'tunnel_uuid': tunnel_data.get('uuid'), 'statu': True,
    })
    if not MerchantClassify_t_data:
        return False, '当前商户支付通道不可用!'

    trt_data = TunnelRateTable.find_one({'uuid': MerchantClassify_t_data.get('tunnel_rate_uuid')}) or {}
    if not trt_data:
        return False, '当前商户支付通道不可用!'
    MerchantClassify_t_data['trt_rate'] = trt_data.get('rate') or 0

    max_amount = MerchantClassify_t_data.get('max_amount') or 0
    min_amount = MerchantClassify_t_data.get('min_amount') or 0
    if min_amount and min_amount > payAmount:
        return False, f'当前支付通道，支付金额最小{min_amount}！'
    if max_amount and max_amount < payAmount:
        return False, f'当前支付通道，支付金额最大{max_amount}！'

    # 检测是否有支持当前支付模式的三方
    state, res = getAvailable_sf(tunnel_data, payAmount, bank_code)
    if not state:
        return False, res

    result= {
        'paymentChannel_datas': res,
        'merClassify_data': MerchantClassify_data,
        'merClassify_t_data': MerchantClassify_t_data,
    }
    return True, result


# 根据权重获取三方收款通道
def get_payment_weight_random_tunnel(data_list):
    weights = [item.get('weight') or 0 for item in data_list]

    # 如果只有一个三方数据
    if len(data_list) == 1:
        return data_list[0]  # 不管权重多少都选它

    # 多个三方数据，但权重全部为 0
    if all(w == 0 for w in weights):
        # 根据你的需求，这里你可以：
        # 1. 随机选一个
        # 2. 或者 return None 表示无可选择
        return random.choice(data_list)

    # 含有正常权重，过滤掉权重为 0 的
    filtered_data = [item for item in data_list if (item.get('weight') or 0) > 0]
    filtered_weights = [item["weight"] for item in filtered_data]

    # 按权重选择
    chosen = random.choices(filtered_data, weights=filtered_weights, k=1)[0]
    return chosen


# 代收创建订单
def create_order_func(payment_channel_data, order_data, tunnel_data={}, sf_data={}, is_test=False):
    if not sf_data:
        sf_data = payment_channel_data.get('sf_data') or {}
    module_code = sf_data.get('module_code')
    if not module_code:
        return False, '无处理方式！'

    pay_channel_cls = PayModuleCls.module_cls.get(module_code)
    if not pay_channel_cls:
        return False, '无处理方式！'
    api_domain = GLOBAL_PROJECT_CONFIG.get('API_MAIN_DOMAIN') or ''

    _info = {
        'orderId': order_data.get('order_id'),
        'amount': order_data.get('order_amount'),
        'bankCode': '',
        'notifyUrl': f'https://{api_domain}/api/pay/callback/{payment_channel_data.get("uuid")}',
        # 'notifyUrl': f'https://api.kj1616.com/api/pay/callback/{payment_channel_data.get("uuid")}',
        'callbackUrl': order_data.get('back_url') or '',
        'payMethod': payment_channel_data.get('mapping_param') or '',
    }
    _channel_d = {
        "mch_id": sf_data.get("mch_id", ""),
        "secret_key": sf_data.get("mch_secretkey", ""),
        "secret_key2": sf_data.get("mch_secretkey2", ""),
        "public_key": sf_data.get("public_key", ""),
        "country": sf_data.get("country", ""),
        "mch_account": sf_data.get("mch_account", ""),
    }
    _res = pay_channel_cls(_channel_d, _info).create_payment_order()
    _api_log = {
        "api_type": ThreepartyApiTypes.payment,
        'order_id': order_data.get('order_id'),
        'three_party_uuid': sf_data.get('uuid'),
    }
    _api_log.update(_res.get('log_dict') or {})
    if not _res.get('status'):
        ChannelApiLogTable.insert_one(_api_log)
        if is_test:
            return False, _res.get('msg') or '下单失败！'
        return False, '下单失败！'
    _ss = {
        'payUrl': _res.get('payUrl'),
        'channel_order_id': _res.get('channel_order_id'),
    }
    ChannelApiLogTable.insert_one(_api_log)
    return True, _ss


# 代付检测函数
def payout_control_func(merchant_data, bank_code, amount, pcsf_uuid='', automatic_zf=False):
    '''
    pcsf_uuid: 排除的三方uuid
    '''
    country = merchant_data.get('country')
    _datas1 = ThreePartyBankTable.find_many({
        'bank_code': bank_code,
        'statu': True,
    })
    if not _datas1:
        return False, '无可支付方式01！'

    sf_datas = [] # 三方数据
    sf_datasss = {} # 三方缓存数据
    for _d in _datas1:
        sf_data = sf_datasss.get(_d.get('three_party_uuid'))
        if not sf_data:
            sf_data = ThreePartyTable.find_one({'uuid': _d.get('three_party_uuid')}) or {}
            sf_datasss[_d.get('three_party_uuid')] = sf_data

        if sf_data.get('country') != country or not sf_data.get('payout_statu'):
            continue

        tpbank_amount_min = _d.get('amount_min') or 0
        tpbank_amount_max = _d.get('amount_max') or 0
        try:
            tpbank_amount_min = int(tpbank_amount_min)
            tpbank_amount_max = int(tpbank_amount_max)
        except:
            continue
        if tpbank_amount_max and _d.get('amount_min') not in ['', None]:
            if tpbank_amount_min > amount or amount > tpbank_amount_max:
                continue

        payout_amount_min = sf_data.get('payout_amount_min') or 0
        payout_amount_max = sf_data.get('payout_amount_max') or 0
        payout_ck_amount_min = sf_data.get('payout_ck_amount_min') or 0
        payout_ck_amount_max = sf_data.get('payout_ck_amount_max') or 0
        payout_znjdqjdd_statu = sf_data.get('payout_znjdqjdd_statu') or False

        if payout_znjdqjdd_statu:
            if payout_amount_max and payout_amount_min:
                if amount < payout_amount_min or amount > payout_amount_max:
                    continue
        else:
            if payout_ck_amount_min and payout_ck_amount_max:
                if amount < payout_ck_amount_min or amount > payout_ck_amount_max:
                    continue
        if pcsf_uuid and pcsf_uuid == sf_data.get('uuid'):
            continue
        crr_time = datetime.datetime.now()
        mkey = f'{sf_data.get("uuid")}_{crr_time.strftime("%Y%m%d")}'
        act_data = AtomCountTable.find_one({'mkey': mkey})
        if act_data:
            try:
                payout_daily_limit_count = sf_data.get('payout_daily_limit_count') or 0
                if payout_daily_limit_count and act_data.get('number') >= payout_daily_limit_count:
                    continue
            except:
                pass

        if automatic_zf:
            if not sf_data.get('payout_zdzf_statu'):
                continue
        sf_data['_d'] = _d
        sf_datas.append(sf_data)

    if not sf_datas:
        return False, '无可支付方式02！'

    _sfddls = []
    for sf in sf_datas:
        _d = sf.get('_d') or {}
        tpbank_amount_min = _d.get('amount_min') or 0
        tpbank_amount_max = _d.get('amount_max') or 0
        try:
            tpbank_amount_min = int(tpbank_amount_min)
            tpbank_amount_max = int(tpbank_amount_max)
        except:
            continue
        if tpbank_amount_max and tpbank_amount_min:
            if tpbank_amount_min < amount and amount < tpbank_amount_max:
                _sfddls.append(sf)
    if _sfddls:
        ccr_sf_data = random.choice(_sfddls)
    else:
        ccr_sf_data = random.choice(sf_datas)

    return True, {'sf_data': ccr_sf_data}


