import datetime, shortuuid, threading, os, time
from .cms_base import CmsFormViewBase
from common_utils.utils_funcs import PagingCLS, getDayDateSilce
from models.mer_table import MerFundflowTable
from constants import CMS_PERMISSION_ALL, PAY_STATUS, CallbackState, EXPORT_STATU, ASSETS_FOLDER, EXPORT_FOLDER
from modules.view_helpres.total_func import MerchantForm, mch_data_total_func, threeparty_data_total_func, threeparty_form_func
from models.mer_table import MerchantTable
from models.site_table import cacheDataTable, ExportDataModel
from flask import request, current_app
from models.third_party_table import ThreePartyTable
from models.pay_table import CollectionOrderTable
from models.payout_table import payoutOrderTable
from common_utils.utils_funcs import generate_unique_number
from models.statistics_table import DataTotalCacheTable



#商户报表
class MerchantBillFormView(CmsFormViewBase):
    add_url_rules = [['/merchantForm', 'merchantForm']]
    title = '商户报表'
    MCLS = MerFundflowTable
    permission = CMS_PERMISSION_ALL.merchantForm

    def fff1(self, mkey, mdatas, start_time, end_time):
        total_data, datas = MerchantForm.merchantForm_func(mdatas, start_time, end_time)
        _data = {
            'mkey': mkey,
            'total_data': total_data,
            'datas': datas,
        }
        cacheDataTable.insert_one(_data)
        return True

    def getMkeyData(self, mkey):
        data = cacheDataTable.find_one({'mkey': mkey})
        if not data:
            return self.xtjson.json_result(data={
                'success': False,
            })
        datas = data.get('datas')
        search_res = data.get('search_res')
        total_data = data.get('total_data')
        return self.xtjson.json_result(data={'success': True, 'datas': datas, 'total_data': total_data, 'search_res': search_res})

    def search_merchant_func(self):
        page = self.request_data.get('pageIndex') or 1
        try:
            page = int(page)
        except:
            page = 1
        self.per_page = request.args.get('pageSize', int) or 30
        try:
            self.per_page = int(self.per_page)
        except:
            self.per_page = 30
        skip = (page - 1) * self.per_page

        merchant = self.request_data.get('merchant')
        filter_dict = {}
        if merchant and merchant.strip():
            filter_dict['$or'] = [{'merchant_id': merchant.strip()}, {'merchant_name': merchant.strip()}]

        dataDate = self.request_data.get('dataDate')
        if dataDate and dataDate.strip():
            date = datetime.datetime.strptime(dataDate, "%Y-%m-%d").date()
            start_time = datetime.datetime.combine(date, datetime.datetime.min.time())
            end_time = datetime.datetime.combine(date, datetime.datetime.max.time())
        else:
            start_time, end_time = getDayDateSilce()

        total = MerchantTable.count(filter_dict)
        mdatas = MerchantTable.find_many(filter_dict, limit=self.per_page, skip=skip)
        mkey = shortuuid.uuid()
        threading.Thread(target=self.fff1, args=(mkey, mdatas, start_time, end_time)).start()
        return self.xtjson.json_result(data={'mkey': mkey, 'pageIndex':page, 'total': total})

    def post_other_way(self):
        if self.action == "createTotalData":
            return self.search_merchant_func()
        if self.action == 'getMkeyData':
            task_id = self.request_data.get('task_id')
            if not task_id:
                return self.xtjson.json_params_error('操作错误！')
            return self.getMkeyData(task_id)
        if self.check_permission(CMS_PERMISSION_ALL.merchantFormExportData):
            if self.action == 'exportData':
                return self.xtjson.json_result()
                # filter_dict = self.get_filter_dict()
                # fields = self.MCLS.fields()
                # statu, res = self.search_func(fields)
                # if statu:
                #     filter_dict.update(res[0])
                #
                # total = self.MCLS.count(filter_dict)
                # if total > 500000:
                #     return self.xtjson.json_params_error('单次导出数据量不能大于500000！')
                #
                # absolute_folter = os.path.join(current_app.root_path, self.project_static_folder)
                # export_folder = os.path.join(absolute_folter, ASSETS_FOLDER, EXPORT_FOLDER, 's')
                # filename = generate_unique_number() + '.xlsx'
                # _out_data_dict = {
                #     'filename': filename,
                #     'statu': EXPORT_STATU.ongoing,
                #     'path': os.path.join(export_folder, filename).replace(absolute_folter, ''),
                #     'total': total,
                #     'out_count': 0,
                #     'note': '商户报表-' + datetime.datetime.now().strftime('%Y%m%d%H%M%S'),
                #     'admin_uuid': self.current_admin_dict.get('uuid'),
                # }
                # uuid = ExportDataModel.insert_one(_out_data_dict)
                # threading.Thread(target=self.exportData, args=(filter_dict, uuid, export_folder, filename)).start()
                # self.add_SystemLog('导出批量下发数据！')
                # return self.xtjson.json_result(message='数据导出中，请稍后到"导出文件"中查看数据！')


# 三方报表
class ChannelFormView(CmsFormViewBase):
    add_url_rules = [['/threepartyForm', 'threepartyForm']]
    title = '三方报表'

    def post_other_way(self):
        if self.action == 'getData':
            dataDate = self.request_data.get('dataDate')
            if dataDate and dataDate.strip():
                date = datetime.datetime.strptime(dataDate, "%Y-%m-%d").date()
                start_time = datetime.datetime.combine(date, datetime.datetime.min.time())
                end_time = datetime.datetime.combine(date, datetime.datetime.max.time())
            else:
                start_time, end_time = getDayDateSilce()
            sf_uuid = self.request_data.get('sf_uuid')
            if sf_uuid:
                sf_data = ThreePartyTable.find_one({'uuid': sf_uuid}) or {}
                sf_datas = [sf_data]
            else:
                sf_datas = ThreePartyTable.find_many({})
            result_datas = threeparty_form_func(sf_datas, start_time, end_time)
            return self.xtjson.json_result(data=result_datas)


# 商户数据统计
class MerchantDataTotalView(CmsFormViewBase):
    add_url_rules = [['/MerchantDataTotal', 'MerchantDataTotalView']]
    title = '商户数据查询'
    MCLS = MerFundflowTable
    permission = CMS_PERMISSION_ALL.mchDataStatistics

    def get_filter_dict(self):
        fff = {
            'is_test_account': False
        }
        merchant_id = request.args.get('merchant_id')
        merchant_name = request.args.get('merchant_name')
        _mfff = {}
        if merchant_id and merchant_id.strip():
            _mfff['merchant_id'] = merchant_id.strip()
        if merchant_name and merchant_name.strip():
            _mfff['merchant_name'] = merchant_name.strip()
        if _mfff:
            mch_data = MerchantTable.find_one(_mfff) or ''
            fff['merchant_uuid'] = mch_data.get('uuid')
        return fff

    def post_other_way(self):
        page = self.request_data.get('pageIndex') or 1
        try:
            page = int(page)
        except:
            page = 1
        self.per_page = request.args.get('pageSize', int) or 30
        try:
            self.per_page = int(self.per_page)
        except:
            self.per_page = 30
        skip = (page - 1) * self.per_page

        filter_dict = self.get_filter_dict()
        total = MerchantTable.count(filter_dict)
        mch_datas = MerchantTable.find_many(filter_dict, limit=self.per_page, skip=skip)
        if self.action == "dataTotal5":
            end_time = datetime.datetime.now()
            start_time = end_time - datetime.timedelta(minutes=5)
            result_data = mch_data_total_func(mch_datas, start_time, end_time)
            data = {
                'result_data': result_data,
                'total': total,
                'pageIndex': page,
            }
            return self.xtjson.json_result(data=data)
        if self.action == "dataTotal30":
            end_time = datetime.datetime.now()
            start_time = end_time - datetime.timedelta(minutes=30)
            result_data = mch_data_total_func(mch_datas, start_time, end_time)
            data = {
                'result_data': result_data,
                'total': total,
                'pageIndex': page,
            }
            return self.xtjson.json_result(data=data)
        if self.action == "dataTotal60":
            end_time = datetime.datetime.now()
            start_time = end_time - datetime.timedelta(minutes=30)
            result_data = mch_data_total_func(mch_datas, start_time, end_time)
            data = {
                'result_data': result_data,
                'total': total,
                'pageIndex': page,
            }
            return self.xtjson.json_result(data=data)
        if self.action == "getDataTotal":
            dataDate = self.request_data.get('dataDate')
            result_datas1 = []
            mch_datas2 = []
            for mch_data in mch_datas:
                cache_data = DataTotalCacheTable.find_one({
                    'merchant_uuid': mch_data.get('uuid'),
                    'date': dataDate,
                }) or {}
                if not cache_data:
                    mch_datas2.append(mch_data)
                else:
                    result_datas1.append(cache_data.get('data'))

            if dataDate and dataDate.strip():
                date = datetime.datetime.strptime(dataDate, "%Y-%m-%d").date()
                start_time = datetime.datetime.combine(date, datetime.datetime.min.time())
                end_time = datetime.datetime.combine(date, datetime.datetime.max.time())
            else:
                start_time, end_time = getDayDateSilce()
            if mch_datas2:
                result_data = mch_data_total_func(mch_datas, start_time, end_time)
                result_datas1 += result_data
            data = {
                'result_data': result_datas1,
                'total': total,
                'pageIndex': page,
            }
            return self.xtjson.json_result(data=data)


# 三方数据统计
class ThreePartyDataTotalView(CmsFormViewBase):
    add_url_rules = [['/threePartyDataTotal', 'ThreePartyDataTotal']]
    title = '三方数据统计'
    permission = CMS_PERMISSION_ALL.threePartyDataStatistics

    def post_other_way(self):
        if self.action == "getDataTotal":
            threeparty_uuid = self.request_data.get('threeparty_uuid')
            if threeparty_uuid:
                sf_data = ThreePartyTable.find_one({'uuid': threeparty_uuid})
                if not sf_data:
                    return self.xtjson.json_params_error('三方数据不存在！')
                sf_datas = [sf_data]
            else:
                sf_datas = ThreePartyTable.find_many({})
            dataDate = self.request_data.get('dataDate')
            if not dataDate:
                return self.xtjson.json_params_error('请选择日期！')
            result_datas1 = []
            sf_datas2 = []
            for sf_data in sf_datas:
                cache_data = DataTotalCacheTable.find_one({
                    'sf_uuid': sf_data.get('uuid'),
                    'date': dataDate,
                })
                if not cache_data:
                    sf_datas2.append(sf_data)
                else:
                    result_datas1.append(cache_data.get('data'))

            if dataDate and dataDate.strip():
                date = datetime.datetime.strptime(dataDate, "%Y-%m-%d").date()
                start_time = datetime.datetime.combine(date, datetime.datetime.min.time())
                end_time = datetime.datetime.combine(date, datetime.datetime.max.time())
            else:
                start_time, end_time = getDayDateSilce()
            if sf_datas2:
                result_data = threeparty_data_total_func(sf_datas2, start_time, end_time)
                result_datas1 += result_data
            return self.xtjson.json_result(data=result_datas1)


