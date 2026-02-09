# 安全监控
import datetime
from flask import request
from .cms_base import CmsTableViewBase
from models.pay_table import BankTable
from models.mer_table import orderMonitorTable, MerchantTable
from constants import CMS_PERMISSION_ALL, OrderTypes, OrderAbnormalTypes
from models.payout_table import payoutOrderTable
from models.cms_user import CmsUserTable



# 异常订单
class orderMonitorView(CmsTableViewBase):
    add_url_rules = [['/orderMonitor', 'orderMonitor']]
    per_page = 30
    MCLS = orderMonitorTable
    title = '异常订单监控'
    permission = CMS_PERMISSION_ALL.orderMonitor

    def get_reqorder(self):
        create_time = request.args.get('create_time')
        if create_time and create_time.strip():
            start_time, end_time = self.by_silce(create_time)
        else:
            crrdate = datetime.datetime.now()
            start_time = datetime.datetime.combine(crrdate.date(), datetime.datetime.min.time())
            end_time = datetime.datetime.combine(crrdate.date(), datetime.datetime.max.time())
            create_time = start_time.strftime('%Y-%m-%d %H:%M:%S') + '|' + end_time.strftime('%Y-%m-%d %H:%M:%S')
        return create_time, start_time, end_time

    def get_filter_dict(self):
        _fff = {}
        _order_time, start_time, end_time = self.get_reqorder()
        _fff['create_time'] = {'$gte': start_time, '$lte': end_time}
        return _fff



# 代付订单检测
class payoutOrderCheckView(CmsTableViewBase):
    add_url_rules = [['/payoutOrderCheck', 'payoutOrderCheck']]
    per_page = 30
    MCLS = payoutOrderTable
    template = 'cms/security_monitor/payoutOrderCheck.html'
    title = '代付订单检测'
    permission = CMS_PERMISSION_ALL.payoutOrderCheck
    sort = [['order_time', 1]]

    def get_filter_dict(self):
        _fff = {
            'is_check': False,
        }
        order_time = request.args.get('order_time')
        if order_time and order_time.strip():
            start_time, end_time = self.by_silce(order_time)
        else:
            crr_time = datetime.datetime.now()
            _today = crr_time.date()
            start_time = datetime.datetime.combine(_today, datetime.datetime.min.time())
            end_time = datetime.datetime.combine(_today, datetime.datetime.max.time())
            order_time = start_time.strftime('%Y-%m-%d %H:%M:%S') + '|' + end_time.strftime('%Y-%m-%d %H:%M:%S')
        _fff['order_time'] = {'$gte': start_time, '$lte': end_time}
        self.search_dict['order_time'] = order_time
        return _fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        oumudd = {}
        merchant_datas = {}
        for da in all_datas:
            merchant_data = merchant_datas.get(da.get('merchant_id')) or {}
            if not merchant_data:
                merchant_data = MerchantTable.find_one({'merchant_id': da.get('merchant_id')}) or {}
                merchant_datas[da.get('merchant_id')] = merchant_data
            da['merchant_data'] = merchant_data

            bank_data = BankTable.find_one({'code': da.get('receive_bank_code')}) or {}
            da['bank_data'] = bank_data
            out_money_userid = da.get('out_money_userid')
            if out_money_userid:
                out_money_user_data = oumudd.get(out_money_userid) or ''
                if not out_money_user_data:
                    out_money_user_data = CmsUserTable.find_one({'uuid': out_money_userid}) or {}
                    oumudd[out_money_userid] = out_money_user_data
            else:
                out_money_user_data = {}
            da['out_money_user_data'] = out_money_user_data or {}
            datas.append(da)

        self.context['all_datas'] = datas


