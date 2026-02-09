import time, asyncio, datetime
from constants import PAY_STATUS, CallbackState, WITHDRAW_STATUS
from models.site_table import AtomCountTable
from common_utils.utils_funcs import get_cpu_info, format_money
from models.mer_table import MerchantTable, WithdrawTable, RechargeMoneyTable, MerFundflowTable, reduceMoneyTable
from models.statistics_table import merchantFormHourTotalTable, FormTotalCacheTable
from models.pay_table import CollectionOrderTable
from models.payout_table import payoutOrderTable, BatchDistributionTable



class Serial_number:

    @staticmethod
    def pay_day_order_count(crrtime=''):
        '''
        代收今天订单计数
        '''
        if not crrtime or not isinstance(crrtime, datetime.datetime):
            crrtime = datetime.datetime.now()
        mkey = f'pay4_pay_day_order_count_{crrtime.strftime("%Y%m%d")}'
        _cdata = AtomCountTable.collection().find_one_and_update(
            {'mkey': mkey},
            {'$inc': {'number': 1}},
            upsert=True,
        )

    @staticmethod
    def pay_day_order_amount_count(amount, crrtime=''):
        '''
        代收今天订单金额计数
        '''
        if not crrtime or not isinstance(crrtime, datetime.datetime):
            crrtime = datetime.datetime.now()
        mkey = f'pay4_pay_day_order_amount_count_{crrtime.strftime("%Y%m%d")}'
        _cdata = AtomCountTable.collection().find_one_and_update(
            {'mkey': mkey},
            {'$inc': {'number': amount}},
            upsert=True,
        )

    @staticmethod
    def pay_day_success_order_count(crrtime=''):
        '''
        代收今天支付成功订单计数
        '''
        if not crrtime or not isinstance(crrtime, datetime.datetime):
            crrtime = datetime.datetime.now()
        mkey = f'pay4_pay_day_success_order_count_{crrtime.strftime("%Y%m%d")}'
        _cdata = AtomCountTable.collection().find_one_and_update(
            {'mkey': mkey},
            {'$inc': {'number': 1}},
            upsert=True,
        )

    @staticmethod
    def pay_day_success_order_amount_count(amount, crrtime=''):
        '''
        代收今天支付成功订单金额计数
        '''
        if not crrtime or not isinstance(crrtime, datetime.datetime):
            crrtime = datetime.datetime.now()
        mkey = f'pay4_pay_day_success_order_amount_count_{crrtime.strftime("%Y%m%d")}'
        _cdata = AtomCountTable.collection().find_one_and_update(
            {'mkey': mkey},
            {'$inc': {'number': amount}},
            upsert=True,
        )

    @staticmethod
    def pay_day_callback_count(crrtime=''):
        '''
        代收今天支付成功回调订单计数
        '''
        if not crrtime or not isinstance(crrtime, datetime.datetime):
            crrtime = datetime.datetime.now()
        mkey = f'pay4_pay_day_callback_count_{crrtime.strftime("%Y%m%d")}'
        _cdata = AtomCountTable.collection().find_one_and_update(
            {'mkey': mkey},
            {'$inc': {'number': 1}},
            upsert=True,
        )

    @staticmethod
    def pay_day_callback_amount_count(amount, crrtime=''):
        '''
        代收今天支付成功回调订单金额计数
        '''
        if not crrtime or not isinstance(crrtime, datetime.datetime):
            crrtime = datetime.datetime.now()
        mkey = f'pay4_pay_day_callback_amount_count_{crrtime.strftime("%Y%m%d")}'
        _cdata = AtomCountTable.collection().find_one_and_update(
            {'mkey': mkey},
            {'$inc': {'number': amount}},
            upsert=True,
        )


# 商户端统计
class MchTotalCls:

    # 商户端，代收统计
    @staticmethod
    def mb_collection_total_func(filter_dict):
        qurey_datas_t1_1 = CollectionOrderTable.collection().aggregate([
            {"$match": filter_dict},
            {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}, "repay_amount": {"$sum": '$repay_amount'}}},
        ])
        qurey_datas_t1_2 = list(qurey_datas_t1_1)
        order_amount_tota, repay_amount_total = 0, 0
        if qurey_datas_t1_2:
            # 订单金额统计
            order_amount_tota = qurey_datas_t1_2[0].get('order_amount')
            # 订单手续费统计
            repay_amount_total = qurey_datas_t1_2[0].get('repay_amount')

        fff2 = {}
        fff2.update(filter_dict)
        dd_time = fff2.get('order_time') or {}
        if dd_time:
            fff2.pop('order_time')
        fff2.update({
            'callback_statu': CallbackState.SUCCESS,
        })
        if dd_time:
            fff2['callback_time'] = dd_time
        qurey_datas_t2_1 = CollectionOrderTable.collection().aggregate([
            {"$match": fff2},
            {"$group": {"_id": None, "actual_amount": {"$sum": '$actual_amount'}, "repay_amount": {"$sum": '$repay_amount'}}},
        ])
        qurey_datas_t2_2 = list(qurey_datas_t2_1)
        # 回调金额统计
        callback_amount_tota = 0
        # 回调笔数
        callback_amount_count = 0
        # 订单手续费统计
        hd_repay_amount_total = 0
        if qurey_datas_t2_2:
            callback_amount_tota = qurey_datas_t2_2[0].get('actual_amount')
            hd_repay_amount_total = qurey_datas_t2_2[0].get('repay_amount')
            callback_amount_count = CollectionOrderTable.count(fff2)

        _result_data = {
            # 订单金额
            "order_amount_total": format_money(order_amount_tota),
            # 订单手续费金额
            "repay_amount_total": format_money(repay_amount_total),
            # 回调金额
            "callback_amount_total": format_money(callback_amount_tota),
            # 回调手续费
            "hd_repay_amount_total": format_money(hd_repay_amount_total),
            # 回调笔数
            "callback_amount_count": callback_amount_count,
        }
        return _result_data

    # 商户端，代付统计
    @staticmethod
    def mb_payBehalf_totak_func(filter_dict):
        qurey_datas_t1_1 = payoutOrderTable.collection().aggregate([
            {"$match": filter_dict},
            {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}, "repay_amount": {"$sum": '$repay_amount'}, "actual_amount": {"$sum": '$actual_amount'}}},
        ])
        # 总订单金额
        order_amount_tota = 0
        # 总支付金额
        actual_amount_tota = 0
        # 总支付手续费
        repay_amount_tota = 0
        qurey_datas_t1_2 = list(qurey_datas_t1_1)
        if qurey_datas_t1_2:
            order_amount_tota = qurey_datas_t1_2[0].get('order_amount')
            actual_amount_tota = qurey_datas_t1_2[0].get('actual_amount')
            repay_amount_tota = qurey_datas_t1_2[0].get('repay_amount')

        _data = {
            # 总订单金额
            'order_amount_tota': format_money(order_amount_tota),
            # 总支付金额
            'actual_amount_tota': format_money(actual_amount_tota),
            # 总支付手续费
            'repay_amount_tota': format_money(repay_amount_tota),
        }
        return _data


# 管理端统计
class MgrTotalCls:

    # 管理端，提现统计
    @staticmethod
    def sys_withdraw_total_func(filter_dict):
        # 下发总笔数
        number_count = WithdrawTable.count(filter_dict) or 0

        # 下发总金额
        amount_total_ll = WithdrawTable.collection().aggregate([
            {"$match": filter_dict},
            {"$group": {"_id": None, "amount": {"$sum": '$amount'}}},
        ])
        amount_total_l = list(amount_total_ll)
        amount_total = 0
        if amount_total_l:
            amount_total = amount_total_l[0].get('amount')

        _data = {
            # 总金额
            'amount_total': format_money(amount_total),
            # 总笔数
            'number_count': number_count,
        }
        return _data


# 管理端，代收统计
class Mgr_CollectionTotal2:

    # 总订单金额统计
    @staticmethod
    async def total1(filter_dict):
        fff_d1 = {}
        fff_d1.update(filter_dict)
        _order_amount_total_ll = CollectionOrderTable.collection().aggregate([
            {"$match": filter_dict},
            {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}}},
        ])
        order_amount_total_ll = list(_order_amount_total_ll)
        order_amount_tota = 0
        if order_amount_total_ll:
            order_amount_tota = order_amount_total_ll[0].get('order_amount')
        return {'order_amount_tota': order_amount_tota}

    # 实付金额统计+实付金额总手续费
    @staticmethod
    async def total2(filter_dict):
        fff1 = {}
        fff1.update(filter_dict)
        fff1.update({
            'pay_statu': PAY_STATUS.ispay,
        })
        _actual_amount_total_ll = CollectionOrderTable.collection().aggregate([
            {"$match": fff1},
            {"$group": {"_id": None, "actual_amount": {"$sum": '$actual_amount'},"repay_amount": {'$sum': '$repay_amount'}}},
        ])
        actual_amount_total_ll = list(_actual_amount_total_ll)
        actual_amount_tota = 0
        repay_amount_total = 0
        if actual_amount_total_ll:
            actual_amount_tota = actual_amount_total_ll[0].get('actual_amount')
            repay_amount_total = actual_amount_total_ll[0].get('repay_amount')
        actual_amount_count = CollectionOrderTable.count(fff1)
        return {'actual_amount_tota': actual_amount_tota, 'actual_amount_count': actual_amount_count, 'repay_amount_total': repay_amount_total}

    # 回调金额统计
    @staticmethod
    async def total3(filter_dict):
        fff2 = {}
        fff2.update(filter_dict)
        fff2.update({
            'pay_statu': PAY_STATUS.ispay,
            'callback_statu': CallbackState.SUCCESS,
        })
        _callback_amount_total_ll = CollectionOrderTable.collection().aggregate([
            {"$match": fff2},
            {"$group": {"_id": None, "actual_amount": {"$sum": '$actual_amount'}}},
        ])
        callback_amount_total_ll = list(_callback_amount_total_ll)
        callback_amount_tota = 0
        if callback_amount_total_ll:
            callback_amount_tota = callback_amount_total_ll[0].get('actual_amount')
        callback_amount_count = CollectionOrderTable.count(fff2)
        return {'callback_amount_tota': callback_amount_tota, 'callback_amount_count': callback_amount_count}

    # 掉单金额统计
    @staticmethod
    async def total4(filter_dict):
        fff3 = {}
        fff3.update(filter_dict)
        fff3.update({
            'is_lose': True,
        })
        _lose_amount_total_ll = CollectionOrderTable.collection().aggregate([
            {"$match": fff3},
            {"$group": {"_id": None, "actual_amount": {"$sum": '$actual_amount'}, "count": {"$sum": 1}}},
        ])
        lose_amount_total_ll = list(_lose_amount_total_ll)
        lose_amount_tota, lose_amount_count = 0, 0
        if lose_amount_total_ll:
            lose_amount_tota = lose_amount_total_ll[0].get('actual_amount')
            lose_amount_count = lose_amount_total_ll[0].get('count')
        return {'lose_amount_tota': lose_amount_tota, 'lose_amount_count': lose_amount_count}

    @staticmethod
    async def run_calculate(filter_dict):
        functions = [
            Mgr_CollectionTotal2.total1(filter_dict),
            Mgr_CollectionTotal2.total2(filter_dict),
            Mgr_CollectionTotal2.total3(filter_dict),
            Mgr_CollectionTotal2.total4(filter_dict),
        ]

        results = {}
        # 异步执行所有任务
        _results = await asyncio.gather(*functions)
        for v in _results:
            results.update(v)

        _result_data = {
            # 订单金额
            'order_amount_total': results['order_amount_tota'],
            # 实际付款金额
            'actual_amount_total': results['actual_amount_tota'],
            # 实付付款笔数
            'actual_amount_count': results.get('actual_amount_count'),
            # 实付手续费
            'repay_amount_total': results.get('repay_amount_total'),
            # 回调金额
            'callback_amount_total': results.get('callback_amount_tota'),
            # 回调笔数
            'callback_amount_count': results.get('callback_amount_count'),
            # 掉单金额
            'lose_amount_total': results.get('lose_amount_tota'),
            # 掉单笔数
            'lose_amount_count': results.get('lose_amount_count'),
        }
        return _result_data

    # 运行主函数并获取结果
    @staticmethod
    def run_main(filter_dict):
        return asyncio.run(Mgr_CollectionTotal2.run_calculate(filter_dict))


# 系统端，代付统计
class Mgr_PayBehalfTotal2:

    # 总订单金额 + 总订单手续费 + 总订单笔数
    @staticmethod
    async def total1(filter_dict):
        qurey_datas_t1_1 = payoutOrderTable.collection().aggregate([
            {"$match": filter_dict},
            {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}, "repay_amount": {"$sum": '$repay_amount'}, "count": {"$sum": 1}}},
        ])
        qurey_datas_t1_2 = list(qurey_datas_t1_1)
        order_amount_tota, repay_amount_total, total_order_count = 0, 0, 0
        if qurey_datas_t1_2:
            # 总订单金额
            order_amount_tota = qurey_datas_t1_2[0].get('order_amount')
            # 总订单手续费
            repay_amount_total = qurey_datas_t1_2[0].get('repay_amount')
            # 总订单笔数
            total_order_count = qurey_datas_t1_2[0].get('count')
        return {'order_amount_tota': order_amount_tota, 'repay_amount_total': repay_amount_total, 'total_order_count': total_order_count}

    # 总支付笔数 + 总支付金额 + 总支付手续费
    @staticmethod
    async def total2(filter_dict):
        _fff = {'pay_statu': PAY_STATUS.ispay}
        _fff.update(filter_dict)
        qurey_datas_t2_1 = payoutOrderTable.collection().aggregate([
            {"$match": _fff},
            {"$group": {"_id": None, "actual_amount": {"$sum": '$actual_amount'}, "repay_amount": {"$sum": '$repay_amount'}, "count": {"$sum": 1}}},
        ])
        # 总支付笔数
        total_pay_count = 0
        qurey_datas_t2_2 = list(qurey_datas_t2_1)
        actual_amount_tota, repay_amount_tota = 0, 0
        if qurey_datas_t2_2:
            # 总支付金额
            actual_amount_tota = qurey_datas_t2_2[0].get('actual_amount')
            # 总支付手续费
            repay_amount_tota = qurey_datas_t2_2[0].get('repay_amount')
            # 总支付笔数
            total_pay_count = qurey_datas_t2_2[0].get('count')
        return {'total_pay_count': total_pay_count, 'actual_amount_tota': actual_amount_tota, 'repay_amount_tota': repay_amount_tota}

    # 回调笔数 + 回调金额
    @staticmethod
    async def total3(filter_dict):
        fff11 = {}
        fff11.update(filter_dict)
        if 'pay_statu' not in fff11:
            fff11['pay_statu'] = PAY_STATUS.ispay
        if 'callback_statu' not in fff11:
            fff11['callback_statu'] = CallbackState.SUCCESS
        qurey_datas_t3_1 = payoutOrderTable.collection().aggregate([
            {"$match": fff11},
            {"$group": {"_id": None, "actual_amount": {"$sum": '$actual_amount'}, "count": {"$sum": 1}}}
        ])
        # 回调笔数
        callback_order_count = 0
        # 回调金额
        callback_amount_tota = 0
        qurey_datas_t3_2 = list(qurey_datas_t3_1)
        if qurey_datas_t3_2:
            callback_amount_tota = qurey_datas_t3_2[0].get('actual_amount')
            callback_order_count = qurey_datas_t3_2[0].get('count')
        return {'callback_order_count': callback_order_count, 'callback_amount_tota': callback_amount_tota}

    # 支付成功未回调或回调失败 + 回调笔数 + 回调金额
    @staticmethod
    async def total4(filter_dict):
        fff22 = {}
        fff22.update(filter_dict)
        if 'pay_statu' not in fff22:
            fff22['pay_statu'] = PAY_STATUS.ispay
        if 'callback_statu' not in fff22:
            fff22['callback_statu'] = {'$in': [CallbackState.NOT_CALLEDBACK, CallbackState.FAILED]}
        # 支付成功未回调或回调失败
        qurey_datas_t4_1 = payoutOrderTable.collection().aggregate([
            {"$match": fff22},
            {"$group": {"_id": None, "actual_amount": {"$sum": '$actual_amount'}, "count": {"$sum": 1}}}
        ])
        # 回调笔数
        nf_callback_count = 0
        # 回调金额
        nf_callback_amount = 0
        qurey_datas_t4_2 = list(qurey_datas_t4_1)
        if qurey_datas_t4_2:
            nf_callback_amount = qurey_datas_t4_2[0].get('actual_amount')
            nf_callback_count =qurey_datas_t4_2[0].get('count')
        return {'nf_callback_count': nf_callback_count, 'nf_callback_amount': nf_callback_amount}

    @staticmethod
    async def run_total(filter_dict):
        # 定义函数列表和参数
        functions = [
            Mgr_PayBehalfTotal2.total1(filter_dict),
            Mgr_PayBehalfTotal2.total2(filter_dict),
            Mgr_PayBehalfTotal2.total3(filter_dict),
            Mgr_PayBehalfTotal2.total4(filter_dict)
        ]

        results = {}
        # 异步执行所有任务
        _results = await asyncio.gather(*functions)
        for v in _results:
            results.update(v)

        _data = {
            # 总订单金额
            'order_amount_total': format_money(results.get('order_amount_tota')),
            # 总订单手续费
            'repay_amount_total': format_money(results.get('repay_amount_total')),
            # 总订单笔数
            'total_order_count': results.get('total_order_count'),

            # 总支付金额
            'actual_amount_total': format_money(results.get('actual_amount_tota')),
            # 总支付手续费
            'pay_repay_amount_total': format_money(results.get('repay_amount_tota')),
            # 总支付笔数
            'total_pay_count': results.get('total_pay_count'),
            # 回调成功笔数
            'callback_order_count': results.get('callback_order_count'),
            # 回调成功金额
            'callback_amount_total': format_money(results.get('callback_amount_tota')),
            # 回调失败笔数
            'nf_callback_count': results.get('nf_callback_count'),
            # 回调失败金额
            'nf_callback_amount': format_money(results.get('nf_callback_amount')),
        }
        return _data

    # 运行主函数并获取结果
    @staticmethod
    def run_main(filter_dict):
        return asyncio.run(Mgr_PayBehalfTotal2.run_total(filter_dict))


# 系统端，批量下发统计
class Mgr_PayBehalfTotal3:

    # 总订单金额  + 总订单笔数
    @staticmethod
    async def total1(filter_dict):
        qurey_datas_t1_1 = BatchDistributionTable.collection().aggregate([
            {"$match": filter_dict},
            {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}, "count": {"$sum": 1}}},
        ])
        qurey_datas_t1_2 = list(qurey_datas_t1_1)
        order_amount_tota, total_order_count = 0, 0
        if qurey_datas_t1_2:
            # 总订单金额
            order_amount_tota = qurey_datas_t1_2[0].get('order_amount')
            # 总订单笔数
            total_order_count = qurey_datas_t1_2[0].get('count')
        return {'order_amount_total': order_amount_tota, 'total_order_count': total_order_count}

    # 支付成功金额、支付成功笔数
    @staticmethod
    async def total2(filter_dict):
        _fff = {'pay_statu': PAY_STATUS.ispay}
        _fff.update(filter_dict)
        qurey_datas_t2_1 = BatchDistributionTable.collection().aggregate([
            {"$match": _fff},
            {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}, "count": {"$sum": 1}}},
        ])
        qurey_datas_t2_2 = list(qurey_datas_t2_1)
        order_amount_total, total_order_count = 0, 0
        if qurey_datas_t2_2:
            order_amount_total = qurey_datas_t2_2[0].get('order_amount')
            total_order_count = qurey_datas_t2_2[0].get('count')
        return {'pay_success_count': total_order_count, 'pay_success_amount': order_amount_total}


    @staticmethod
    async def run_total(filter_dict):
        # 定义函数列表和参数
        functions = [
            Mgr_PayBehalfTotal3.total1(filter_dict),
            Mgr_PayBehalfTotal3.total2(filter_dict),
        ]

        results = {}
        # 异步执行所有任务
        _results = await asyncio.gather(*functions)
        for v in _results:
            results.update(v)

        _data = {
            # 总订单金额
            'order_amount_total': format_money(results.get('order_amount_total')),
            # 总订单笔数
            'total_order_count': results.get('total_order_count'),
            # 支付成功金额
            'pay_success_amount': format_money(results.get('pay_success_amount')),
            # 支付成功笔数
            'pay_success_count': results.get('pay_success_count'),
        }
        return _data

    # 运行主函数并获取结果
    @staticmethod
    def run_main(filter_dict):
        return asyncio.run(Mgr_PayBehalfTotal3.run_total(filter_dict))



# 商户报表统计
class MerchantForm():

    # 判断系统CPU
    @classmethod
    def is_total_statu(cls):
        if get_cpu_info() >= 75:
            return
        return True

    # 获取小时时间段
    @classmethod
    def get_hourly_intervals(cls, start_date, end_date, kd=False):
        date_format = "%Y-%m-%d %H:%M:%S"
        if isinstance(start_date, str):
            start_date = datetime.datetime.strptime(start_date, date_format)
        if isinstance(end_date, str):
            end_date = datetime.datetime.strptime(end_date, date_format)

        # 初始化时间段列表
        intervals = []
        # 循环直到结束时间（不包含）
        if start_date.strftime('%M%S') == '0000':
            current_hour = datetime.datetime(start_date.year, start_date.month, start_date.day, start_date.hour)
        else:
            current_hour = datetime.datetime(start_date.year, start_date.month, start_date.day, start_date.hour) + datetime.timedelta(hours=1)
        end_hour = datetime.datetime(end_date.year, end_date.month, end_date.day, end_date.hour)
        if start_date < current_hour and kd:
            end_of_hour = datetime.datetime(current_hour.year, current_hour.month, current_hour.day, current_hour.hour, 59, 59,999999)
            intervals.append((start_date, end_of_hour))

        if current_hour >= end_hour:
            return
        while current_hour < end_hour:
            # 构造当前小时的开始时间和结束时间（下一个小时的开始之前）
            end_of_hour = datetime.datetime(current_hour.year, current_hour.month, current_hour.day, current_hour.hour, 59, 59, 999999)
            intervals.append((current_hour, end_of_hour))

            # 更新当前时间为下一个小时的开始
            current_hour += datetime.timedelta(hours=1)

        if end_date > end_hour and kd:
            intervals.append((end_hour, end_date))

        return intervals

    @classmethod
    def aggregate_sum(cls, collection, match, sum_fields: dict):
        """
        :param collection: mongo collection
        :param match: $match 条件
        :param sum_fields: {'字段名': '返回key'}
        :return: dict
        """
        group_fields = {'_id': None}
        for field, alias in sum_fields.items():
            group_fields[alias] = {'$sum': f'${field}'}

        pipeline = [
            {'$match': match},
            {'$group': group_fields}
        ]
        result = list(collection.aggregate(pipeline))
        return result[0] if result else {}

    # 根据日期统计数据
    @classmethod
    def merchantForm_total(cls, start_time, end_time, mdata):
        result = {
            'merchant_uuid': mdata.get('uuid'),
            'merchant_id': mdata.get('merchant_id'),
            'merchant_name': mdata.get('merchant_name'),
            'start_time': start_time,
            'end_time': end_time,
        }

        # 是否小时数据
        if (
                start_time.strftime('%Y%m%d%H') == end_time.strftime('%Y%m%d%H')
                and start_time.strftime('%M%S') == '0000'
                and end_time.strftime('%M%S') == '5959'
        ):
            result['is_hour_data'] = True

        merchant_id = mdata.get('merchant_id')
        merchant_uuid = mdata.get('uuid')

        # ==================== 代收 ====================
        ds_match = {
            'callback_time': {'$gte': start_time, '$lte': end_time},
            'pay_statu': PAY_STATUS.ispay,
            'callback_statu': CallbackState.SUCCESS,
            'merchant_id': merchant_id,
        }
        ds_data = cls.aggregate_sum(
            CollectionOrderTable.collection(),
            ds_match,
            {
                'actual_amount': 'ds_aomunt_total',
                'repay_amount': 'dssxf_aomunt_total',
            }
        )

        # ==================== 代付 ====================
        df_match = {
            'callback_time': {'$gte': start_time, '$lte': end_time},
            'pay_statu': PAY_STATUS.ispay,
            'merchant_id': merchant_id,
        }
        df_data = cls.aggregate_sum(
            payoutOrderTable.collection(),
            df_match,
            {
                'order_amount': 'df_aomunt_total',
                'repay_amount': 'dfsxf_aomunt_total',
            }
        )

        # ==================== 手动下发 ====================
        sdxf_match = {
            'dealwith_time': {'$gte': start_time, '$lte': end_time},
            'statu': WITHDRAW_STATUS.success,
            'merchant_uuid': merchant_uuid,
        }
        sdxf_data = cls.aggregate_sum(
            WithdrawTable.collection(),
            sdxf_match,
            {
                'amount': 'sdxf_aomunt_total',
                'repay_amount': 'sdxfsxf_aomunt_total',
            }
        )

        # ==================== 内部费用 ====================
        internal_match = {
            'create_time': {'$gte': start_time, '$lte': end_time},
            'merchant_id': merchant_id,
        }
        internal_data = cls.aggregate_sum(
            RechargeMoneyTable.collection(),
            internal_match,
            {
                'amount': 'internal_charge_amount',
                'repay_amount': 'internal_fee_amount',
            }
        )

        # 合并结果（默认 0）
        result.update({
            # 代收金额
            'ds_aomunt_total': ds_data.get('ds_aomunt_total', 0),
            # 代收手续费
            'dssxf_aomunt_total': ds_data.get('dssxf_aomunt_total', 0),

            # 代付金额
            'df_aomunt_total': df_data.get('df_aomunt_total', 0),
            # 代付手续费
            'dfsxf_aomunt_total': df_data.get('dfsxf_aomunt_total', 0),

            # 手动下发
            'sdxf_aomunt_total': sdxf_data.get('sdxf_aomunt_total', 0),
            # 手动下发手续费
            'sdxfsxf_aomunt_total': sdxf_data.get('sdxfsxf_aomunt_total', 0),

            # 内充金额
            'internal_charge_amount': internal_data.get('internal_charge_amount', 0),
            # 内充收费
            'internal_fee_amount': internal_data.get('internal_fee_amount', 0),
        })
        return result

    # 商户报表每小时统计
    @classmethod
    def merchantForm_hour_total(cls, start_time, end_time, mdatas=[]):
        if not mdatas:
            filter_dict = {}
            mdatas = MerchantTable.find_many(filter_dict)

        for mdata in mdatas:
            hour_ls = MerchantForm.get_hourly_intervals(start_time, end_time) or []
            for hll in hour_ls:
                mkey = hll[0].strftime('%Y%m%d%H')
                if mkey >= datetime.datetime.now().strftime('%Y%m%d%H'):
                    continue
                _ddl = merchantFormHourTotalTable.find_one({'mkey': mkey, 'merchant_uuid': mdata.get('uuid')})
                if _ddl:
                    continue
                _dd = cls.merchantForm_total(hll[0], hll[1], mdata)
                _dd['mkey'] = mkey
                merchantFormHourTotalTable.insert_one(_dd)

    # 获取商户报表数据
    @classmethod
    def merchantForm_func(cls, mdatas, start_time, end_time):
        if not MerchantForm.is_total_statu():
            total_data = {
                'total_dsje': 0,
                'total_dssxf': 0,
                'total_sfje': 0,
                'total_sfsxf': 0,
                'total_sdxfje': 0,
                'total_sdxfjxf': 0,
                'total_incharge_amount': 0,
                'total_incharge_fee': 0,
            }
            return total_data, []

        # 代收金额
        total_dsje = 0
        # 代收手续费
        total_dssxf = 0
        # 代付金额
        total_sfje = 0
        # 代付手续费
        total_sfsxf = 0
        # 代付处理中金额
        total_sfclzje = 0
        # 代付处理中手续费
        total_sfclzsxf = 0
        # 手动下发金额
        total_sdxfje = 0
        # 手动下发手续费
        total_sdxfjxf = 0
        # 内部费用金额
        total_incharge_amount = 0
        # 内部收费
        total_incharge_fee = 0

        print(301)
        c = 0
        datas = []
        for mdata in mdatas:
            c += 1
            print('c:', c)
            _dd = FormTotalCacheTable.find_one({
                'merchant_uuid': mdata.get('uuid'),
                'date': start_time.strftime('%Y%m%d'),
            })
            if _dd:
                datas.append(_dd.get('data'))
                continue
            _dd = {
                'merchant_id': mdata.get('merchant_id'),
                'merchant_name': mdata.get('merchant_name'),
            }
            hour_ls = MerchantForm.get_hourly_intervals(start_time, end_time, kd=True) or []

            ds_aomunt_total = 0
            dssxf_aomunt_total = 0
            df_aomunt_total = 0
            dfsxf_aomunt_total = 0
            sdxf_aomunt_total = 0
            sdxfsxf_aomunt_total = 0
            internal_charge_amount = 0
            internal_fee_amount = 0

            for hll in hour_ls:
                mkey = hll[0].strftime('%Y%m%d%H')
                if mkey > datetime.datetime.now().strftime('%Y%m%d%H'):
                    continue

                bft_data = merchantFormHourTotalTable.find_one({'mkey': mkey, 'merchant_uuid': mdata.get('uuid')}) or {}
                if not bft_data:
                    bft_data = cls.merchantForm_total(hll[0], hll[1], mdata)
                    bft_data['mkey'] = mkey
                    if bft_data.get('is_hour_data') and mkey < datetime.datetime.now().strftime('%Y%m%d%H'):
                        merchantFormHourTotalTable.insert_one(bft_data)
                # bft_data = cls.merchantForm_total(hll[0], hll[1], mdata)

                ds_aomunt_total += bft_data.get('ds_aomunt_total') or 0
                dssxf_aomunt_total += bft_data.get('dssxf_aomunt_total') or 0
                df_aomunt_total += bft_data.get('df_aomunt_total') or 0
                dfsxf_aomunt_total += bft_data.get('dfsxf_aomunt_total') or 0
                sdxf_aomunt_total += bft_data.get('sdxf_aomunt_total') or 0
                sdxfsxf_aomunt_total += bft_data.get('sdxfsxf_aomunt_total') or 0
                internal_charge_amount += bft_data.get('internal_charge_amount') or 0
                internal_fee_amount += bft_data.get('internal_fee_amount') or 0

            total_dsje += ds_aomunt_total
            total_dssxf += dssxf_aomunt_total
            total_sfje += df_aomunt_total
            total_sfsxf += dfsxf_aomunt_total
            total_sdxfje += sdxf_aomunt_total
            total_sdxfjxf += sdxfsxf_aomunt_total
            total_incharge_amount += internal_charge_amount
            total_incharge_fee += internal_fee_amount

            # 计算误差值
            print(11)
            end_mb_data = MerFundflowTable.find_one({'merchant_uuid': mdata.get('uuid'), 'create_time': {'$gte': start_time, '$lte': end_time}},sort=[['bill_statement_index', -1]]) or {}
            if not end_mb_data:
                print(22)
                end_mb_data = MerFundflowTable.find_one(
                    {'merchant_uuid': mdata.get('uuid'), 'create_time': {'$lte': start_time}},
                    sort=[['bill_statement_index', -1]],
                    hint="idx_mch_ctime_desc_billidx_desc",
                ) or {}
            print(33)
            end_balance_amount = 0
            if end_mb_data:
                end_balance_amount = format_money(end_mb_data.get('balance_amount') or 0)
            _dd['end_balance_amount'] = end_balance_amount

            print(44)
            start_mb_data = MerFundflowTable.find_one(
                {'merchant_uuid': mdata.get('uuid'), 'create_time': {'$lt': start_time}},
                sort=[['bill_statement_index', -1]],
                hint="idx_mch_ctime_desc_billidx_desc"
            ) or {}
            start_balance_amount = 0
            print(55)
            if start_mb_data:
                start_balance_amount = format_money(start_mb_data.get('balance_amount') or 0)
            _dd['start_balance_amount'] = start_balance_amount

            end_balance_amount = float(str(_dd.get('end_balance_amount')).replace(',', ''))
            start_balance_amount = float(str(_dd.get('start_balance_amount')).replace(',', ''))

            fff333 = {
                'create_time': {'$gte': start_time, '$lte': end_time},
                '$or': [
                    {'callback_time': {'$gt': end_time}},
                    {'callback_statu': {'$in': [CallbackState.NOT_CALLEDBACK, CallbackState.FAILED]}},
                ],
                'merchant_id': mdata.get('merchant_id'),
            }
            qurey_datas_t2_1 = payoutOrderTable.collection().aggregate([
                {"$match": fff333},
                {"$project": {"repay_amount": 1, "order_amount": 1}},
                {"$group": {"_id": None, "repay_amount": {"$sum": '$repay_amount'},"order_amount": {"$sum": '$order_amount'}}},
            ])
            # 今天代付处理中
            payout_clz_aomunt_total, payout_clzsxf_aomunt_total = 0, 0
            qurey_datas_t2_2 = list(qurey_datas_t2_1)
            if qurey_datas_t2_2:
                payout_clz_aomunt_total = qurey_datas_t2_2[0].get('order_amount')
                payout_clzsxf_aomunt_total = qurey_datas_t2_2[0].get('repay_amount')
            _dd['dfclz_aomunt_total'] = format_money(payout_clz_aomunt_total or 0)
            _dd['dfclzsxf_aomunt_total'] = format_money(payout_clzsxf_aomunt_total or 0)

            fff335 = {
                "callback_time": {"$gte": start_time, "$lt": end_time},  # 回调时间在今天
                "create_time": {"$lt": start_time},  # 订单时间早于今天
                'merchant_id': mdata.get('merchant_id'),
            }
            qurey_datas_t9 = payoutOrderTable.collection().aggregate([
                {"$match": fff335},
                {"$project": {"repay_amount": 1, "order_amount": 1}},
                {"$group": {"_id": None, "repay_amount": {"$sum": '$repay_amount'}, "order_amount": {"$sum": '$order_amount'}}},
            ])
            # 起始代付处理中
            payout_clz_aomunt_total_a1, payout_clzsxf_aomunt_total_a2 = 0, 0
            qurey_datas_t9_2 = list(qurey_datas_t9)
            if qurey_datas_t9_2:
                payout_clz_aomunt_total_a1 = qurey_datas_t9_2[0].get('order_amount')
                payout_clzsxf_aomunt_total_a2 = qurey_datas_t9_2[0].get('repay_amount')
            _dd['payout_clz_aomunt_total_a1'] = format_money(payout_clz_aomunt_total_a1 or 0)
            _dd['payout_clzsxf_aomunt_total_a2'] = format_money(payout_clzsxf_aomunt_total_a2 or 0)

            # 减金额
            fff7 = {
                'create_time': {'$gte': start_time, '$lt': end_time},
                'merchant_id': mdata.get('merchant_id'),
            }
            qurey_datas_t4_1 = reduceMoneyTable.collection().aggregate([
                {"$match": fff7},
                {"$project": {"amount": 1}},
                {"$group": {"_id": None, "amount": {"$sum": '$amount'}}},
            ])
            reduce_money_amount = 0
            qurey_datas_t4_2 = list(qurey_datas_t4_1)
            if qurey_datas_t4_2:
                reduce_money_amount = qurey_datas_t4_2[0].get('amount')

            # 计算误差值
            wc_vv = 0
            # 起始金额
            wc_vv += start_balance_amount
            print('起始金额:', start_balance_amount)
            # 代收金额
            wc_vv += ds_aomunt_total
            print('代收金额:', ds_aomunt_total)
            # 代收手续费
            wc_vv -= abs(dssxf_aomunt_total)
            print('代收手续费:', dssxf_aomunt_total)

            # 代付金额
            wc_vv -= abs(df_aomunt_total)
            print('代付金额:', df_aomunt_total)
            # 代付手续费
            wc_vv -= abs(dfsxf_aomunt_total)
            print('代付手续费:', dfsxf_aomunt_total)

            # 手动下发金额
            wc_vv -= abs(sdxf_aomunt_total)
            print('手动下发金额:', sdxf_aomunt_total)
            # 手动下发手续费
            wc_vv += sdxfsxf_aomunt_total
            print('手动下发手续费:', sdxfsxf_aomunt_total)
            # 内充金额
            wc_vv += internal_charge_amount
            print('内充金额:', internal_charge_amount)
            # 内充费率
            wc_vv -= abs(internal_fee_amount)
            print('内充费率:', internal_fee_amount)
            # 减金额
            wc_vv -= abs(reduce_money_amount)
            print('减金额:', reduce_money_amount)

            # 代付今日处理中金额
            wc_vv -= abs(payout_clz_aomunt_total)
            print('代付今日处理中金额:', payout_clz_aomunt_total)
            # 代付今日处理中手续费
            wc_vv -= abs(payout_clzsxf_aomunt_total)
            print('代付今日处理中手续费:', payout_clzsxf_aomunt_total)

            # 代付昨天处理中金额
            wc_vv += payout_clz_aomunt_total_a1
            print('代付昨天处理中金额:', payout_clz_aomunt_total_a1)
            # 代付昨天处理中手续费
            wc_vv += payout_clzsxf_aomunt_total_a2
            print('代付昨天处理中手续费:', payout_clzsxf_aomunt_total_a2)

            # 减去最终余额，做对比
            wc_vv -= end_balance_amount

            if round(float(wc_vv), 2) == 0:
                wc_vv = 0
            _dd['wc_vv'] = format_money(wc_vv or 0)

            if not _dd.get('merchant_id'):
                continue

            _dd.update({
                'ds_aomunt_total': format_money(ds_aomunt_total),
                'dssxf_aomunt_total': format_money(dssxf_aomunt_total),
                'df_aomunt_total': format_money(df_aomunt_total),
                'dfsxf_aomunt_total': format_money(dfsxf_aomunt_total),
                'sdxf_aomunt_total': format_money(sdxf_aomunt_total),
                'sdxfsxf_aomunt_total': format_money(sdxfsxf_aomunt_total),
                'internal_charge_amount': format_money(internal_charge_amount),
                'internal_fee_amount': format_money(internal_fee_amount),
            })
            datas.append(_dd)
            FormTotalCacheTable.insert_one({
                'merchant_uuid': mdata.get('uuid'),
                'date': start_time.strftime('%Y%m%d'),
                'data': _dd,
            })

        total_data = {
            # 合计：代收金额
            'total_dsje': format_money(total_dsje),
            # 合计：代收手续费
            'total_dssxf': format_money(total_dssxf),
            # 合计：代付金额
            'total_sfje': format_money(total_sfje),
            # 合计：代付手续费
            'total_sfsxf': format_money(total_sfsxf),
            # 合计：代付处理中金额
            'total_sfclzje': format_money(total_sfclzje),
            # 合计：代付处理中手续费
            'total_sfclzsxf': format_money(total_sfclzsxf),
            # 合计：下发金额
            'total_sdxfje': format_money(total_sdxfje),
            # 合计：下发手续费
            'total_sdxfjxf': format_money(total_sdxfjxf),
            # 合计：内充金额
            'total_incharge_amount': format_money(total_incharge_amount),
            # 合计：内充手续费
            'total_incharge_fee': format_money(total_incharge_fee),
        }
        return total_data, datas



# 商户数据统计
def mch_data_total_func(mdatas, start_time, end_time):
    result_datas = []
    for mdata in mdatas:
        fff2 = {
            'merchant_id': mdata.get('merchant_id'),
            'order_time': {'$gte': start_time, '$lte': end_time},
        }
        # 代付订单量总数
        payout_order_count = payoutOrderTable.count(fff2)

        fff3 = {
            'merchant_id': mdata.get('merchant_id'),
            'order_time': {'$gte': start_time, '$lte': end_time},
        }
        # 代收订单总数
        payment_order_count = CollectionOrderTable.count(fff3)
        # if not payout_order_count and not payment_order_count:
        #     continue

        fff1 = {
            'merchant_id': mdata.get('merchant_id'),
            'pay_statu': PAY_STATUS.ispay,
            'callback_statu': CallbackState.SUCCESS,
            'order_time': {'$gte': start_time, '$lte': end_time},
        }
        p_tt_1 = payoutOrderTable.collection().aggregate([
            {"$match": fff1},
            {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'},
                        "repay_amount": {"$sum": "$repay_amount"}, "count": {"$sum": 1}}},
        ])
        p_tt_2 = list(p_tt_1)
        payout_success_order_amount, payout_success_order_count, payout_repay_amount = 0, 0, 0
        if p_tt_2:
            # 成功订单金额
            payout_success_order_amount = p_tt_2[0].get('order_amount')
            # 成功订单量
            payout_success_order_count = p_tt_2[0].get('count')

        fff3.update({
            'pay_statu': PAY_STATUS.ispay,
            'callback_statu': CallbackState.SUCCESS,
        })
        p_tt2_1 = CollectionOrderTable.collection().aggregate([
            {"$match": fff3},
            {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}, "count": {"$sum": 1}}},
        ])
        p_tt2_2 = list(p_tt2_1)
        payment_success_order_amount, payment_success_order_count = 0, 0
        if p_tt2_2:
            # 成功订单金额
            payment_success_order_amount = p_tt2_2[0].get('order_amount')
            # 成功订单量
            payment_success_order_count = p_tt2_2[0].get('count')

        payment_success_rate = 0
        if payment_order_count:
            payment_success_rate = round(payment_success_order_count / payment_order_count, 2) * 100

        _result_data = {
            'merchant_uuid': mdata.get('uuid'),
            # 商户id
            'merchant_id': mdata.get('merchant_id'),
            # 商户名称
            'merchant_name': mdata.get('merchant_name'),
            # 代付成功订单金额
            'payout_success_order_amount': payout_success_order_amount,
            # 代付成功订单量
            'payout_success_order_count': payout_success_order_count,
            # 代付订单量
            'payout_order_count': payout_order_count,
            # 代收订单量
            'payment_order_count': payment_order_count,
            # 代收成功订单金额
            'payment_success_order_amount': payment_success_order_amount,
            # 代收成功订单量
            'payment_success_order_count': payment_success_order_count,
            # 代收成功率
            'payment_success_rate': f'{payment_success_rate:.2f}%',
        }
        result_datas.append(_result_data)
    return result_datas


# 三方数据统计
def threeparty_data_total_func(sf_datas, start_time, end_time):
    result_datas = []

    for sf_data in sf_datas:
        fff1 = {
            'three_party_uuid': sf_data.get('uuid'),
            'pay_statu': PAY_STATUS.ispay,
            'callback_statu': CallbackState.SUCCESS,
            'order_time': {'$gte': start_time, '$lte': end_time},
        }
        p_tt_1 = payoutOrderTable.collection().aggregate([
            {"$match": fff1},
            {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}, "count": {"$sum": 1}}},
        ])
        p_tt_2 = list(p_tt_1)
        payout_success_order_amount, payout_success_order_count = 0, 0
        if p_tt_2:
            # 成功订单金额
            payout_success_order_amount = p_tt_2[0].get('order_amount')
            # 成功订单量
            payout_success_order_count = p_tt_2[0].get('count')
        fff2 = {
            'three_party_uuid': sf_data.get('uuid'),
            'order_time': {'$gte': start_time, '$lte': end_time},
        }
        # 代付订单量总数
        payout_order_count = payoutOrderTable.count(fff2)

        fff3 = {
            'three_party_uuid': sf_data.get('uuid'),
            'order_time': {'$gte': start_time, '$lte': end_time},
        }
        payment_order_count = CollectionOrderTable.count(fff3)
        fff3.update({
            'pay_statu': PAY_STATUS.ispay,
            'callback_statu': CallbackState.SUCCESS,
        })
        p_tt2_1 = CollectionOrderTable.collection().aggregate([
            {"$match": fff3},
            {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}, "count": {"$sum": 1}}},
        ])
        p_tt2_2 = list(p_tt2_1)
        payment_success_order_amount, payment_success_order_count = 0, 0
        if p_tt2_2:
            # 成功订单金额
            payment_success_order_amount = p_tt2_2[0].get('order_amount')
            # 成功订单量
            payment_success_order_count = p_tt2_2[0].get('count')

        payment_success_rate = 0
        if payment_order_count:
            payment_success_rate = round(payment_success_order_count / payment_order_count, 2) * 100

        _result_data = {
            'sf_uuid': sf_data.get('uuid'),
            # 三方名称
            'name': sf_data.get('name'),
            # 代付成功订单金额
            'payout_success_order_amount': payout_success_order_amount,
            # 代付成功订单量
            'payout_success_order_count': payout_success_order_count,
            # 代付订单量
            'payout_order_count': payout_order_count,
            # 代收订单量
            'payment_order_count': payment_order_count,
            # 代收成功订单金额
            'payment_success_order_amount': payment_success_order_amount,
            # 代收成功订单量
            'payment_success_order_count': payment_success_order_count,
            # 代收成功率
            'payment_success_rate': f'{payment_success_rate:.2f}%',
        }
        result_datas.append(_result_data)
    return result_datas


# 三方报表统计（高性能版）
def threeparty_form_func(sf_datas, start_time, end_time):
    """
    三方报表统计（高性能版）
    - 代收：CollectionOrderTable
    - 代付：payoutOrderTable
    """
    if not sf_datas:
        return []

    sf_uuid_list = [sf["uuid"] for sf in sf_datas]

    # =======================
    # 1️⃣ 代收统计（一次聚合）
    # =======================
    ds_pipeline = [
        {
            "$match": {
                "pay_statu": PAY_STATUS.ispay,
                "create_time": {"$gte": start_time, "$lte": end_time},
                "three_party_uuid": {"$in": sf_uuid_list}
            }
        },
        {
            "$group": {
                "_id": "$three_party_uuid",
                "ds_success_amount": {"$sum": "$order_amount"},
                "ds_repay_amount": {"$sum": "$repay_amount"},
                "ds_success_count": {"$sum": 1},
            }
        }
    ]

    ds_result = CollectionOrderTable.collection().aggregate(
        ds_pipeline, allowDiskUse=True
    )
    ds_map = {x["_id"]: x for x in ds_result}

    # =======================
    # 2️⃣ 代付统计（成功 + 处理中）
    # =======================
    processing_states = [
        CallbackState.NOT_CALLEDBACK,
        CallbackState.FAILED,
        CallbackState.PROGRESS,
        CallbackState.TIME_OUT_NOT_CALLEDBACK,
    ]

    df_pipeline = [
        {
            "$match": {
                "pay_statu": PAY_STATUS.ispay,
                "create_time": {"$gte": start_time, "$lte": end_time},
                "three_party_uuid": {"$in": sf_uuid_list}
            }
        },
        {
            "$group": {
                "_id": "$three_party_uuid",

                # ---------- 成功 ----------
                "df_success_amount": {
                    "$sum": {
                        "$cond": [
                            {"$eq": ["$callback_statu", CallbackState.SUCCESS]},
                            "$order_amount",
                            0
                        ]
                    }
                },
                "df_repay_amount": {
                    "$sum": {
                        "$cond": [
                            {"$eq": ["$callback_statu", CallbackState.SUCCESS]},
                            "$repay_amount",
                            0
                        ]
                    }
                },

                # ---------- 处理中 ----------
                "dfclz_success_amount": {
                    "$sum": {
                        "$cond": [
                            {"$in": ["$callback_statu", processing_states]},
                            "$order_amount",
                            0
                        ]
                    }
                },
                "dfclz_repay_amount": {
                    "$sum": {
                        "$cond": [
                            {"$in": ["$callback_statu", processing_states]},
                            "$repay_amount",
                            0
                        ]
                    }
                },
            }
        }
    ]

    df_result = payoutOrderTable.collection().aggregate(
        df_pipeline, allowDiskUse=True
    )
    df_map = {x["_id"]: x for x in df_result}

    # =======================
    # 3️⃣ 拼装最终结果
    # =======================
    result_datas = []

    for sf in sf_datas:
        uuid = sf["uuid"]
        ds = ds_map.get(uuid, {})
        df = df_map.get(uuid, {})

        result_datas.append({
            # 三方
            "sf_name": sf.get("name"),

            # ---------- 代收 ----------
            "ds_success_amount": ds.get("ds_success_amount", 0),
            "ds_repay_amount": ds.get("ds_repay_amount", 0),
            "ds_success_count": ds.get("ds_success_count", 0),
            "ds_cb_repay_amount": 0,  # 如果以后有成本字段可补

            # ---------- 代付成功 ----------
            "df_success_amount": df.get("df_success_amount", 0),
            "df_repay_amount": df.get("df_repay_amount", 0),
            "df_cb_repay_amount": 0,

            # ---------- 代付处理中 ----------
            "dfclz_success_amount": df.get("dfclz_success_amount", 0),
            "dfclz_repay_amount": df.get("dfclz_repay_amount", 0),
            "ddfclz_cb_repay_amount": 0,

            # 三方起始余额
            "sf_start_balance": 0,
            # 三方结束余额
            "sf_end_balance": 0,
            # 误差
            "wc_amount": 0,
            # 盈利
            "yl_amount": 0,
        })

    return result_datas



