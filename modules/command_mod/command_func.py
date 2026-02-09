import datetime
from modules.view_helpres.view_func import payout_channel_create, get_eror_func, check_is_zfsf
from models.third_party_table import ThreePartyTable
from models.payout_table import payoutOrderTable, payoutOrderProcessTable
from constants import SF_CREATE_ORDER_STATU, PAY_STATUS, CallbackState, ManualVerificationTypes
from models.site_table import TelegramSendMessageTable
from models.mer_table import MerchantTable
from modules.view_helpres.api_func import payout_control_func



def payout_sf_create_order_func(order_data):
    manual_verification_type = order_data.get('manual_verification_type')
    if manual_verification_type:
        if manual_verification_type == ManualVerificationTypes.Unverified:
            if order_data.get('order_time') < (datetime.datetime.now() - datetime.timedelta(minutes=10)):
                payoutOrderTable.update_one({'_id': order_data.get('_id')}, {'$set': {
                    'pay_statu': PAY_STATUS.pay_reject,
                    'automatic_rejection': True,
                    'rejection_msg': '审核超时！',
                    'sf_create_error_msg': '审核超时',
                    'tp_create_order_statu': SF_CREATE_ORDER_STATU.not_create,
                }})
                payoutOrderProcessTable.insert_one({
                    'order_id': order_data.get('order_id'),
                    'text': f'订单审核超时！自动驳回',
                })
                return
        if manual_verification_type == ManualVerificationTypes.VerificationFailed:
            payoutOrderTable.update_one({'_id': order_data.get('_id')}, {'$set': {
                'pay_statu': PAY_STATUS.pay_reject,
                'automatic_rejection': True,
                'rejection_msg': '审核拒绝支付！',
                'sf_create_error_msg': '审核拒绝支付',
                'tp_create_order_statu': SF_CREATE_ORDER_STATU.not_create,
            }})
            payoutOrderProcessTable.insert_one({
                'order_id': order_data.get('order_id'),
                'text': f'审核拒绝支付！自动驳回',
            })
            return
        if manual_verification_type != ManualVerificationTypes.Verified:
            payoutOrderTable.update_one({'_id': order_data['_id']}, {'$set': {'three_party_create_order': False}})
            return

    sf_data = ThreePartyTable.find_one({'uuid': order_data.get('three_party_uuid')}) or {}
    _start, _res = payout_channel_create(sf_data, order_data)
    if _start:
        payoutOrderTable.update_one({'_id': order_data.get('_id')}, {'$set': {
            'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_success,
            'sf_create_error_msg': '',
        }})
        payoutOrderProcessTable.insert_one({
            'order_id': order_data.get('order_id'),
            'text': f'三方支付下单成功(异步自动下单)，三方名称：{sf_data.get("name")}',
        })
        return True

    payoutOrderProcessTable.insert_one({
        'order_id': order_data.get('order_id'),
        'text': f'三方支付下单失败，三方名称：{sf_data.get("name")}，原因：{_res}'
    })
    set_rejection_information = sf_data.get('set_rejection_information') or ''
    automatic_rejection_msg = get_eror_func(_res, set_rejection_information)
    if automatic_rejection_msg:
        payoutOrderTable.update_one({'_id': order_data.get('_id')}, {'$set': {
            'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_fail,
            'sf_create_error_msg': _res or '下单失败',
            'automatic_rejection': True,
            'rejection_msg': automatic_rejection_msg,
            'pay_statu': PAY_STATUS.pay_failed,
        }})
        text = '【代付支付失败自动驳回】\n\n'
        text += f"商户Id: {order_data.get('merchant_id')}\n"
        text += f"订单号: {order_data.get('order_id')}\n"
        text += f"商户订单号: {order_data.get('merchant_order_id')}\n"
        text += f"订单金额: {order_data.get('order_amount')}\n"
        text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
        text += f"驳回原因: {automatic_rejection_msg or ''}"
        _ddl = {
            'sned_state': False,
            'text': text,
            'send_mch_group': True,
            'merchant_id': order_data.get('merchant_id'),
        }
        TelegramSendMessageTable.insert_one(_ddl)
        return False

    cs_statu = True
    if order_data.get('order_time') + datetime.timedelta(hours=20) < datetime.datetime.now():
        cs_statu = False
    sf_count = order_data.get('sf_count') or 0
    if sf_count >= 3:
        cs_statu = False
    if check_is_zfsf(_res, set_rejection_information) and cs_statu:
        amount = order_data.get('order_amount')
        bankCode = order_data.get('payee_bank_code')
        merchant_data = MerchantTable.find_one({'merchant_id': order_data.get('merchant_id')}) or {}
        _statu, _Res = payout_control_func(merchant_data, bankCode, amount, pcsf_uuid=order_data.get('three_party_uuid'), automatic_zf=True)
        if _statu:
            sf_data = _Res.get('sf_data')
            payoutOrderProcessTable.insert_one({
                'order_id': order_data.get('order_id'),
                'text': f'自动转其他三方支付，三方名称：{sf_data.get("name")}',
            })
            sf_count += 1
            _update_data = {}
            _update_data.update({
                'three_party_uuid': sf_data.get('uuid'),
                'pay_statu': PAY_STATUS.notpay,
                'three_party_create_order': False,
                'channel_callback_statu': False,
                'is_test_order': False,
                'callback_statu': CallbackState.NOT_CALLEDBACK,
                'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_progress,
                'sf_count': sf_count,
            })
            payoutOrderTable.update_one({'_id': order_data.get('_id')}, {'$set': _update_data})
            return True
        else:
            payoutOrderProcessTable.insert_one({
                'order_id': order_data.get('order_id'),
                'text': f'自动转其他三方支付，获取支付三方失败，备注："{_Res or ""}"',
            })
    payoutOrderTable.update_one({'_id': order_data.get('_id')}, {'$set': {
        'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_fail,
        'sf_create_error_msg': _res or '下单失败',
    }})
    text = '【代付三方下单失败】\n\n'
    text += f"商户Id: {order_data.get('merchant_id')}\n"
    text += f"订单号: {order_data.get('order_id')}\n"
    text += f"商户订单号: {order_data.get('merchant_order_id')}\n"
    text += f"订单金额: {order_data.get('order_amount')}\n"
    text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
    text += f"三方名称: {sf_data.get('name')}\n"
    text += f"失败原因: {_res or '下单失败'}"
    _ddl = {
        'sned_state': False,
        'text': text,
        'send_monitor_group': True,
    }
    TelegramSendMessageTable.insert_one(_ddl)
    return False

