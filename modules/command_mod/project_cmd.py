import datetime, time, threading, requests, json
from . import mainFunc
from constants import (
    CallbackState, PAY_STATUS, COUNTRYS, PH_BANKS, BILL_STATEMEN_TYPES, SF_CREATE_ORDER_STATU, TelegramMsgTypes
)
from models.pay_table import BankTable, CollectionOrderTable
from models.mer_table import (
    MerchantTable, consume_fund_changes_log_table, MerFundflowTable, RechargeMoneyTable, reduceMoneyTable, WithdrawTable
)
from modules.view_helpres.view_func import callback_payOrder, payment_add_amount, payoutCallbackOrderFunc, payout_goback
from models.payout_table import payoutOrderTable
from .command_func import payout_sf_create_order_func
from models.site_table import TelegramSendMessageTable, SiteConfigTable



def format_money(data):
    try:
        if '.' in str(data):
            _V = round(float(data), 2)
            return format(float(_V), ",")
        return format(int(data), ",")
    except:
        return data


# 项目初始化
@mainFunc.command(name="init_proj")
def init_proj():
    bank_url = 'https://api.vietqr.io/v2/banks'
    req = requests.get(bank_url)
    data_json = req.json().get('data') or []
    if data_json:
        for dj in data_json:
            _code = dj.get('code') or ''
            if BankTable.find_one({'code': _code, 'country': COUNTRYS.VN}):
                continue
            dj['logo'] = dj.get('logo')
            dj['local_logo'] = ''
            dj['country'] = COUNTRYS.VN
            BankTable.insert_one(dj)

    for bank in PH_BANKS:
        if BankTable.find_one({'code': bank.get('code'), "country": COUNTRYS.PH,}):
            continue
        _data = {
            "name": bank.get('name'),
            "code": bank.get('code'),
            "country": COUNTRYS.PH,
        }
        BankTable.insert_one(_data)

    # for WALLET_TYPE in WALLET_TYPES.name_all:
    #     for COUNTRY in COUNTRYS.name_all:
    #         bank_datas = BankTable.find_many({'country': COUNTRY})
    #         for data in bank_datas:
    #             if walletCountryPayoutBankTable.find_one({
    #                 'wallet_type': WALLET_TYPE,
    #                 'country': COUNTRY,
    #                 'bank_code': data.get('code'),
    #                 'bank_uuid': data.get('uuid'),
    #             }):
    #                 continue
    #             walletCountryPayoutBankTable.insert_one({
    #                 'wallet_type': WALLET_TYPE,
    #                 'country': COUNTRY,
    #                 'rate': 0,
    #                 'bank_code': data.get('code'),
    #                 'bank_uuid': data.get('uuid'),
    #                 'single_fee_amount': 0,
    #                 'update_time': datetime.datetime.now(),
    #             })

    print('success!')


# 监控掉单数据
@mainFunc.command(name="update_loseorder")
def update_loseorder():
    '''
    掉单
    '''
    from proj_pay4.config import configSF_MAIN
    cache_time = time.time()
    site_data = SiteConfigTable.find_one({'project_name': configSF_MAIN.get('PROJECT_NAME')}) or {}
    while True:
        print('order polling...')
        if time.time() - cache_time > 120:
            site_data = SiteConfigTable.find_one({'project_name': configSF_MAIN.get('PROJECT_NAME')}) or {}
        crr_time = datetime.datetime.now() - datetime.timedelta(minutes=25)
        datas = CollectionOrderTable.find_many({
            'is_lose': False,
            'pay_statu': PAY_STATUS.ispay,
            'callback_statu': {'$in': [CallbackState.FAILED, CallbackState.NOT_CALLEDBACK]},
            'order_time': {'$gte': crr_time}
        })
        if not datas:
            time.sleep(5)
            continue
        for da in datas:
            pay_time = da.get('pay_time')
            if pay_time:
                pay_time = pay_time + datetime.timedelta(minutes=3)
                if pay_time < datetime.datetime.now():
                    fff = {
                        'is_lose': True, 'lose_reason': '订单已支付，未回调成功!'
                    }
                    if site_data.get('payment_timeout_callbank'):
                        fff['timeout_callback'] = True
                    CollectionOrderTable.update_one({'uuid': da.get('uuid')}, {'$set': fff})

                    text = '【代收订单进入掉单】\n'
                    text += f"商户Id: {da.get('merchant_id')}\n"
                    text += f"订单号: {da.get('order_id')}\n"
                    text += f"商户订单号: {da.get('merchant_order_id')}\n"
                    text += f"订单金额: { format_money(da.get('order_amount')) }\n"
                    text += f"订单时间: { da.get('order_time').strftime('%m-%d %H:%M:%S') }\n"
                    text += f"原因: 订单已支付，未回调成功!"
                    _ddl = {
                        'text': text,
                        'sned_state': False,
                        'send_monitor_group': True,
                    }
                    TelegramSendMessageTable.insert_one(_ddl)
        time.sleep(5)


def process_order(da):
    _res = callback_payOrder(da.get('uuid'), is_manual=False)
    if not _res:
        return
    dd = CollectionOrderTable.find_one({
        'pay_statu': PAY_STATUS.ispay, 'callback_statu': CallbackState.SUCCESS, 'uuid': da.get('uuid'),
    })
    if dd:
        # 代收金额添加
        payment_add_amount(order_uuid=da.get('uuid'))


# 代收订单回调
@mainFunc.command(name="payment_order_callback")
def payment_order_callback():
    from concurrent.futures import ThreadPoolExecutor
    from proj_pay4.config import configSF_MAIN
    executor = ThreadPoolExecutor(max_workers=20)
    while True:
        site_data = SiteConfigTable.find_one({'project_name': configSF_MAIN.get('PROJECT_NAME')}) or {}
        crr_time = datetime.datetime.now()
        print(f'{crr_time.strftime("%m-%d %H:%M:%S")} -- order polling...')
        crr_time = datetime.datetime.now() - datetime.timedelta(hours=2)
        datas1 = CollectionOrderTable.find_many({
            'is_lose': False,
            'pay_statu': PAY_STATUS.ispay,
            'callback_statu': {'$in': [CallbackState.NOT_CALLEDBACK, CallbackState.FAILED]},
            'order_time': {'$gte': crr_time},
        }, limit=300) or []

        datas2 = []
        crr_time = datetime.datetime.now() - datetime.timedelta(hours=20)
        if site_data.get('payment_timeout_callbank'):
            datas2 = CollectionOrderTable.find_many({
                'timeout_callback': True,
                'pay_statu': PAY_STATUS.ispay,
                'callback_statu': {'$in': [CallbackState.NOT_CALLEDBACK, CallbackState.FAILED]},
                'order_time': {'$gte': crr_time},
            }, limit=300) or []

        datas = []
        uuids = []
        for d in datas1+datas2:
            data_uuuid = d.get('uuid')
            if data_uuuid in uuids:
                continue
            callback_statu = d.get('callback_statu')
            callback_count = d.get('callback_count') or 0
            callback_time = d.get('callback_time')
            if callback_statu == CallbackState.FAILED:
                if not callback_time:
                    continue
                if callback_count >= 4:
                    continue
                if callback_count == 1 and callback_time > (datetime.datetime.now() - datetime.timedelta(minutes=1)):
                    continue
                if callback_count == 2 and callback_time > (datetime.datetime.now() - datetime.timedelta(minutes=3)):
                    continue
                if callback_count == 3 and callback_time > (datetime.datetime.now() - datetime.timedelta(minutes=5)):
                    continue
            datas.append(d)
            uuids.append(data_uuuid)
        if not datas:
            time.sleep(2)
            continue
        for da in datas:
            CollectionOrderTable.update_one({'_id': da.get('_id')}, {'$set': {
                'callback_statu': CallbackState.PROGRESS,
                'send_callback_time': datetime.datetime.now(),
            }})
            executor.submit(process_order, da)
        time.sleep(0.5)



def payout_process_order2(order_data):
    _res = payoutCallbackOrderFunc(order_data.get('uuid'), is_manual=False)
    if not _res:
        return


# 代付回调
@mainFunc.command(name="payout_order_callback")
def payout_order_callback():
    from concurrent.futures import ThreadPoolExecutor
    executor = ThreadPoolExecutor(max_workers=15)
    while True:
        crr_time = datetime.datetime.now()
        print(f'{crr_time.strftime("%m-%d %H:%M:%S")} -- order polling...')
        crr_time = datetime.datetime.now() - datetime.timedelta(hours=1)
        datas1 = payoutOrderTable.find_many({
            'pay_statu': PAY_STATUS.ispay,
            'callback_statu': {'$in': [CallbackState.NOT_CALLEDBACK, CallbackState.FAILED]},
            'order_time': {'$gte': crr_time},
        }) or []
        datas = []
        uuids = []
        for d in datas1:
            data_uuuid = d.get('uuid')
            if data_uuuid in uuids:
                continue
            callback_statu = d.get('callback_statu')
            callback_count = d.get('callback_count') or 0
            callback_time = d.get('callback_time')
            if callback_statu == CallbackState.FAILED:
                if not callback_time:
                    continue
                if callback_count >= 4:
                    continue
                if callback_count == 1 and callback_time > (datetime.datetime.now() - datetime.timedelta(minutes=1)):
                    continue
                if callback_count == 2 and callback_time > (datetime.datetime.now() - datetime.timedelta(minutes=3)):
                    continue
                if callback_count == 3 and callback_time > (datetime.datetime.now() - datetime.timedelta(minutes=5)):
                    continue
            datas.append(d)
            uuids.append(data_uuuid)

        for da in datas:
            # _res = payoutCallbackOrderFunc(da.get('uuid'), is_manual=False)
            # if not _res:
            #     continue
            payoutOrderTable.update_one({'_id': da.get('_id')}, {'$set': {
                'callback_statu': CallbackState.PROGRESS,
                'send_callback_time': datetime.datetime.now(),
            }})
            executor.submit(payout_process_order2, da)

        crr_time = datetime.datetime.now() - datetime.timedelta(hours=2)
        datas = payoutOrderTable.find_many({
            'pay_statu': {'$in': [PAY_STATUS.pay_failed, PAY_STATUS.pay_reject]},
            'automatic_rejection': True,
            'callback_statu': CallbackState.NOT_CALLEDBACK,
            'order_time': {'$gte': crr_time},
        }) or []

        for da in datas:
            data_uuuid = da.get('uuid')
            if data_uuuid in uuids:
                continue
            _res = payoutCallbackOrderFunc(da.get('uuid'), is_manual=False, msg=da.get('rejection_msg'))
            if not _res:
                return
            merchant_data = MerchantTable.find_one({'merchant_id': da.get('merchant_id')}) or {}
            payout_goback(order_uuid=da.get('uuid'), merchant_data=merchant_data)
        time.sleep(1)


# 代付自动向三方下单
@mainFunc.command(name="payout_sf_create_order")
def payout_sf_create_order():
    task_ls = []
    while True:
        crr_time = datetime.datetime.now()
        print(f'{crr_time.strftime("%m-%d %H:%M:%S")} -- sf create order...')
        crr_time = datetime.datetime.now() - datetime.timedelta(hours=2)
        datas = payoutOrderTable.find_many({
            'pay_statu': PAY_STATUS.notpay,
            'three_party_create_order': False,
            'is_test_order': False,
            'callback_statu': CallbackState.NOT_CALLEDBACK,
            'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_progress,
            'order_time': {'$gte': crr_time}
        })
        for _v in task_ls:
            if not _v.is_alive():
                del task_ls[0]
        if len(task_ls) >= 80:
            time.sleep(2)
            continue
        if not datas:
            time.sleep(1)
            continue
        for data in datas:
            if len(task_ls) >= 80:
                break
            payoutOrderTable.update_one({'_id': data['_id']}, {'$set': {'three_party_create_order': True}})
            t = threading.Thread(target=payout_sf_create_order_func, args=(data,))
            task_ls.append(t)
            t.start()
        time.sleep(0.2)



def add_xf_log(order_id, merchant_uuid, bill_type, statu, amount, note=''):
    consume_fund_changes_log_table.insert_one({
        'bill_type': bill_type or '',
        'statu': statu or False,
        'order_id': order_id or '',
        'merchant_uuid': merchant_uuid or '',
        'note': note or '',
        'amount': amount or 0,
    })


# 消费者线程：项目扣费队列
@mainFunc.command(name="consume_fund_changes")
def consume_fund_changes():
    """
    从 Redis Stream 顺序读取并处理资金变化
    每个商户一个 Stream，单线程循环处理
    """
    from site_exts import mcr
    from modules.view_helpres.view_func import MerchantUpdateAmout_func
    from models.mer_table import consume_fund_changes_log_table
    while True:
        streams = [key for key in mcr.scan_iter(match="fund_stream:*")]
        print(datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), ':', len(streams))
        if not streams:
            time.sleep(0.5)
            continue
        for stream_key in streams:
            # 读取一条消息
            msgs = mcr.xread({stream_key: "0-0"}, count=1)
            if not msgs:
                continue
            stream, messages = msgs[0]
            print(len(messages))
            msg_id, fields = messages[0]
            fields = json.loads(fields.get('data'))
            bill_type = fields.get('bill_type')
            order_id = fields.get('order_id')
            merchant_uuid = fields.get('merchant_uuid')
            funds_amount = fields.get('funds_amount')
            wallet_type_uuid = fields.get('wallet_type_uuid')

            if not bill_type or not order_id or not merchant_uuid:
                mcr.xdel(stream_key, msg_id)
                add_xf_log(order_id, merchant_uuid, bill_type, False, 0, '缺少数据！')
                continue

            ccr_time = datetime.datetime.now()
            # 内充
            if bill_type == BILL_STATEMEN_TYPES.RECHARGE:
                recharge_money_data = fields.get('recharge_money_data')
                if not recharge_money_data:
                    add_xf_log(order_id, merchant_uuid, bill_type, False, funds_amount, '缺少内充存储数据！')
                    mcr.xdel(stream_key, msg_id)
                    continue
                recharge_money_data['create_time'] = ccr_time
                RechargeMoneyTable.insert_one(recharge_money_data)

                _state, _result_data = MerchantUpdateAmout_func(funds_amount, merchant_uuid, wallet_type_uuid)
                if not _state:
                    add_xf_log(order_id, merchant_uuid, bill_type, False, funds_amount, '资金变动失败！')
                    mcr.xdel(stream_key, msg_id)
                    continue
                _bill_data = {
                    'create_time': ccr_time,
                    'balance_amount': _result_data.get("balance_amount"),
                    'bill_statement_index': _result_data.get("bill_statement_index"),
                }
                _bill_data.update(fields)
                if 'recharge_money_data' in _bill_data:
                    _bill_data.pop('recharge_money_data')
                MerFundflowTable.insert_one(_bill_data)
            # 减金额
            if bill_type == BILL_STATEMEN_TYPES.REDUCE:
                reduce_money_data = fields.get('reduce_money_data')
                if not reduce_money_data or not funds_amount:
                    add_xf_log(order_id, merchant_uuid, bill_type, False, funds_amount, '缺少减金额存储数据！')
                    mcr.xdel(stream_key, msg_id)
                    continue
                reduce_money_data['create_time'] = ccr_time
                reduceMoneyTable.insert_one(reduce_money_data)
                _state, _result_data = MerchantUpdateAmout_func(funds_amount, merchant_uuid, wallet_type_uuid, is_add=False)
                if not _state:
                    add_xf_log(order_id, merchant_uuid, bill_type, False, funds_amount, '资金变动失败！')
                    mcr.xdel(stream_key, msg_id)
                    continue
                _bill_data = {
                    'create_time': ccr_time,
                    'balance_amount': _result_data.get("balance_amount"),
                    'bill_statement_index': _result_data.get("bill_statement_index"),
                }
                _bill_data.update(fields)
                if 'reduce_money_data' in _bill_data:
                    _bill_data.pop('reduce_money_data')
                MerFundflowTable.insert_one(_bill_data)
            # 申请结算
            if bill_type == BILL_STATEMEN_TYPES.SETTLEMENT:
                withdraw_data = fields.get('withdraw_data')
                if not withdraw_data or not funds_amount:
                    add_xf_log(order_id, merchant_uuid, bill_type, False, funds_amount, '缺少申请结算存储数据！')
                    mcr.xdel(withdraw_data, msg_id)
                    continue
                withdraw_data['create_time'] = ccr_time
                WithdrawTable.insert_one(withdraw_data)

                _state, _result_data = MerchantUpdateAmout_func(funds_amount, merchant_uuid, wallet_type_uuid, is_add=False)
                if not _state:
                    add_xf_log(order_id, merchant_uuid, bill_type, False, funds_amount, '资金变动失败！')
                    mcr.xdel(stream_key, msg_id)
                    continue
                _bill_data = {
                    'create_time': ccr_time,
                    'balance_amount': _result_data.get("balance_amount"),
                    'bill_statement_index': _result_data.get("bill_statement_index"),
                }
                _bill_data.update(fields)
                if 'withdraw_data' in _bill_data:
                    _bill_data.pop('withdraw_data')
                MerFundflowTable.insert_one(_bill_data)
            # 退回结算
            if bill_type == BILL_STATEMEN_TYPES.GOBACK_SETTLEMENT:
                withdraw_data = fields.get('withdraw_data') or {}
                data_uuid = withdraw_data.get('data_uuid')
                if not withdraw_data or not data_uuid:
                    add_xf_log(order_id, merchant_uuid, bill_type, False, funds_amount, '缺少退回申请结算存储数据！')
                    mcr.xdel(withdraw_data, msg_id)
                    continue
                withdraw_data['dealwith_time'] = ccr_time
                if 'data_uuid' in withdraw_data:
                    withdraw_data.pop('data_uuid')
                WithdrawTable.update_one({'uuid': data_uuid}, {'$set': withdraw_data})

                _state, _result_data = MerchantUpdateAmout_func(funds_amount, merchant_uuid, wallet_type_uuid)
                if not _state:
                    add_xf_log(order_id, merchant_uuid, bill_type, False, funds_amount, '资金变动失败！')
                    mcr.xdel(stream_key, msg_id)
                    continue
                _bill_data = {
                    'create_time': ccr_time,
                    'balance_amount': _result_data.get("balance_amount"),
                    'bill_statement_index': _result_data.get("bill_statement_index"),
                }
                _bill_data.update(fields)
                if 'withdraw_data' in _bill_data:
                    _bill_data.pop('withdraw_data')
                MerFundflowTable.insert_one(_bill_data)
            # 代付扣费
            if bill_type == BILL_STATEMEN_TYPES.PAY_PAYOUT:
                _state, _result_data = MerchantUpdateAmout_func(funds_amount, merchant_uuid, wallet_type_uuid, is_add=False)
                if not _state:
                    add_xf_log(order_id, merchant_uuid, bill_type, False, funds_amount, '资金变动失败！')
                    mcr.xdel(stream_key, msg_id)
                    continue
                _bill_data = {
                    'create_time': ccr_time,
                    'balance_amount': _result_data.get("balance_amount"),
                    'bill_statement_index': _result_data.get("bill_statement_index"),
                }
                _bill_data.update(fields)
                MerFundflowTable.insert_one(_bill_data)
            # 代付退回
            if bill_type == BILL_STATEMEN_TYPES.PAY_BEHALF_GOBACK:
                _state, _result_data = MerchantUpdateAmout_func(funds_amount, merchant_uuid, wallet_type_uuid)
                if not _state:
                    add_xf_log(order_id, merchant_uuid, bill_type, False, funds_amount, '资金变动失败！')
                    mcr.xdel(stream_key, msg_id)
                    continue
                _bill_data = {
                    'create_time': ccr_time,
                    'balance_amount': _result_data.get("balance_amount"),
                    'bill_statement_index': _result_data.get("bill_statement_index"),
                }
                _bill_data.update(fields)
                MerFundflowTable.insert_one(_bill_data)
            # 代收金额添加
            if bill_type == BILL_STATEMEN_TYPES.INCOME_ORDER:
                consume_fund_changes_log_table.insert_one({
                    'bill_type': BILL_STATEMEN_TYPES.INCOME_ORDER or '',
                    'order_id': order_id or '',
                    'note': '申请资金添加-准备执行！',
                })
                _state, _result_data = MerchantUpdateAmout_func(funds_amount, merchant_uuid, wallet_type_uuid)
                if not _state:
                    add_xf_log(order_id, merchant_uuid, bill_type, False, funds_amount, '资金变动失败！')
                    mcr.xdel(stream_key, msg_id)
                    continue
                _bill_data = {
                    'create_time': ccr_time,
                    'balance_amount': _result_data.get("balance_amount"),
                    'bill_statement_index': _result_data.get("bill_statement_index"),
                }
                _bill_data.update(fields)
                MerFundflowTable.insert_one(_bill_data)

            # 标记消息已处理
            mcr.xdel(stream_key, msg_id)
            add_xf_log(order_id, merchant_uuid, bill_type, True, funds_amount, '资金变动成功！')

            length = mcr.xlen(stream_key)
            if length > 5000:
                # 告警 or 主动裁剪
                mcr.xtrim(stream_key, maxlen=5000, approximate=True)

        # 避免CPU占用过高
        time.sleep(0.5)


