# 订单监控
import datetime
from models.payout_table import payoutOrderTable
from models.mer_table import MerFundflowTable
from models.pay_table import CollectionOrderTable
from common_utils.utils_funcs import getDayDateSilce
from constants import BILL_STATEMEN_TYPES, CallbackState, PAY_STATUS
from constants import OrderTypes, OrderAbnormalTypes



class OrderMonitor:

    # 代付商户订单ID重复监控
    @classmethod
    def payout_mch_order_id_check(cls, start_time='', end_time=''):
        _s, _e = getDayDateSilce()
        if not start_time:
            start_time = _s
        if not end_time:
            end_time = _e
        _fff = {
            'create_time': {'$gte': start_time, '$lte': end_time}
        }
        _datas = payoutOrderTable.find_many(_fff) or []
        _d1ls, _d2ls = [], []
        for d in _datas:
            merchant_order_id = d.get('merchant_order_id')
            if merchant_order_id not in _d1ls:
                _d1ls.append(merchant_order_id)
            else:
                if merchant_order_id not in _d2ls:
                    _d2ls.append(merchant_order_id)

        print('result datas:', len(_d2ls))
        return _d2ls

    # 代付，未扣除费用、重复扣费
    @classmethod
    def payout_amount_deducted(cls, start_time='', end_time=''):
        _s, _e = getDayDateSilce()
        if not start_time:
            start_time = _s
        if not end_time:
            end_time = _e
        _fff = {
            'create_time': {'$gte': start_time, '$lte': end_time}
        }
        _datas = payoutOrderTable.find_many(_fff) or []
        _d1ls = [] # 未扣费
        payout_repeat_deducted = [] # 重复扣费
        for d in _datas:
            order_id = d.get('order_id')
            end_time = end_time + datetime.timedelta(days=1)
            _fff2 = {
                'order_id': order_id,
                'bill_type': BILL_STATEMEN_TYPES.PAY_PAYOUT,
                'create_time': {'$gte': start_time, '$lte': end_time}
            }
            _md = MerFundflowTable.count(_fff2)
            _d = {
                'order_id': d.get('order_id'),
                'merchant_id': d.get('merchant_id'),
                'merchant_order_id': d.get('merchant_order_id'),
                'update_time': datetime.datetime.now(),
                'order_time': d.get('create_time'),
            }
            if not _md and _d not in _d1ls:
                _d1ls.append(_d)
            elif _md > 1 and _d not in payout_repeat_deducted:
                payout_repeat_deducted.append(_d)
        return _d1ls, payout_repeat_deducted

    # 代付,未退款退款、重复退款
    @classmethod
    def payout_repeat_refund(cls, start_time='', end_time=''):
        _s, _e = getDayDateSilce()
        if not start_time:
            start_time = _s
        if not end_time:
            end_time = _e

        _fff = {
            'create_time': {'$gte': start_time, '$lte': end_time},
            'pay_statu': {'$in': [PAY_STATUS.pay_failed, PAY_STATUS.pay_reject]},
        }
        _datas = payoutOrderTable.find_many(_fff) or []
        # 未退款退款
        payout_not_refund_datas = []
        # 重复退款
        payout_repeat_refund_datas = []
        for d in _datas:
            order_id = d.get('order_id')
            end_time = end_time + datetime.timedelta(days=1)
            _fff2 = {
                'order_id': order_id,
                'bill_type': BILL_STATEMEN_TYPES.PAY_BEHALF_GOBACK,
                'create_time': {'$gte': start_time, '$lte': end_time},
            }
            _md = MerFundflowTable.count(_fff2)
            _d = {
                'order_id': d.get('order_id'),
                'merchant_id': d.get('merchant_id'),
                'merchant_order_id': d.get('merchant_order_id'),
                'update_time': datetime.datetime.now(),
                'order_time': d.get('create_time'),
            }
            if not _md:
                payout_not_refund_datas.append(_d)
            if _md > 1:
                payout_repeat_refund_datas.append(_d)
        return payout_not_refund_datas, payout_repeat_refund_datas

    # 代收, 未添加金额、重复添加
    @classmethod
    def payment_not_add_money(cls, start_time='', end_time=''):
        _s, _e = getDayDateSilce()
        if not start_time:
            start_time = _s
        if not end_time:
            end_time = _e

        _fff = {
            'create_time': {'$gte': start_time, '$lte': end_time},
            'pay_statu': PAY_STATUS.ispay,
            'callback_statu': CallbackState.SUCCESS,
        }
        _datas = CollectionOrderTable.find_many(_fff) or []
        # 未添加金额
        payment_not_refund_datas = []
        # 重复添加
        payment_repeat_refund_datas = []
        for d in _datas:
            order_id = d.get('order_id')
            merchant_order_id = d.get('merchant_order_id')
            end_time = end_time + datetime.timedelta(days=1)
            _fff2 = {
                'order_id': order_id,
                'merchant_order_id': merchant_order_id,
                'bill_type': BILL_STATEMEN_TYPES.INCOME_ORDER,
                'create_time': {'$gte': start_time, '$lte': end_time},
            }
            _md = MerFundflowTable.count(_fff2)
            _d = {
                'order_id': d.get('order_id'),
                'merchant_id': d.get('merchant_id'),
                'merchant_order_id': d.get('merchant_order_id'),
                'update_time': datetime.datetime.now(),
                'order_time': d.get('create_time'),
            }
            if not _md:
                payment_not_refund_datas.append(_d)
            if _md > 1:
                payment_repeat_refund_datas.append(_d)
        return payment_not_refund_datas, payment_repeat_refund_datas



