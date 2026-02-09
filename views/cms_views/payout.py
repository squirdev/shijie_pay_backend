import datetime, os, string, random, threading, shortuuid
from openpyxl import Workbook
from flask import abort, render_template, request, current_app
from views.cms_views.cms_base import CmsFormViewBase, CmsTableViewBase
from models.site_table import ExportDataModel
from constants import (
    CMS_PERMISSION_ALL, CallbackState, CallbankType, PAY_STATUS, ASSETS_FOLDER, EXPORT_FOLDER, EXPORT_STATU, COUNTRYS,
    SF_CREATE_ORDER_STATU, GLOBAL_PROJECT_CONFIG, ThreepartyApiTypes, reviewStatus
)
from models.pay_table import BankTable
from models.payout_table import payoutOrderTable, payoutOrderProcessTable, payoutCallbackLogTable, payountConfigTable, BatchDistributionTable, cumulativeWithdrawalAmountTable
from models.mer_table import MerchantTable
from modules.view_helpres.view_func import payoutCallbackOrderFunc, payout_goback, payout_channel_create, payout_generate_unique_order_id, p_payout_generate_unique_order_id
from models.third_party_table import ThreePartyTable, ThreePartyBankTable
from modules.proj_mod.third_party import PayModuleCls
from modules.view_helpres.total_func import Mgr_PayBehalfTotal2, Mgr_PayBehalfTotal3
from common_utils.utils_funcs import generate_unique_number
from models.third_party_table import ChannelApiLogTable
from models.cms_user import CmsUserTable
from modules.site_mod.google_verify import GooleVerifyCls
from common_utils.lqredis import SiteRedis
from models.site_table import TelegramSendMessageTable
from modules.view_helpres.api_func import payout_control_func



# 代付配置
class PayoutConfigView(CmsFormViewBase):
    add_url_rules = [['/payoutConfig', 'PayoutConfigView']]
    title = '代付配置'
    MCLS = payountConfigTable
    permission = CMS_PERMISSION_ALL.PayoutConfig

    def getConfig(self):
        site_data = {}
        _data = self.MCLS.find_one({})
        if not _data:
            self.MCLS.insert_one({'project_name': current_app.config.get('PROJECT_NAME')})
            _data = self.MCLS.find_one({})
        maintain_bankcodes = _data.get('maintain_bankcodes') or ''
        maintain_bankcodes = maintain_bankcodes.split(',')
        site_data['maintain_bankcodes'] = maintain_bankcodes

        vn_maintain_bankcodes = _data.get('vn_maintain_bankcodes') or ''
        vn_maintain_bankcodes = vn_maintain_bankcodes.split(',')
        site_data['vn_maintain_bankcodes'] = vn_maintain_bankcodes

        ph_maintain_bankcodes = _data.get('ph_maintain_bankcodes') or ''
        ph_maintain_bankcodes = ph_maintain_bankcodes.split(',')
        site_data['ph_maintain_bankcodes'] = ph_maintain_bankcodes

        site_data['vn_payount_statu'] = _data.get('vn_payount_statu') or False
        site_data['ph_payount_statu'] = _data.get('ph_payount_statu') or False

        site_data['payount_statu'] = _data.get('payount_statu') or False
        site_data['batch_payout_amount_limit'] = _data.get('batch_payout_amount_limit') or 0
        site_data['fisbursed_amount_interval'] = _data.get('fisbursed_amount_interval') or []
        return site_data

    def view_get(self):
        site_data = self.getConfig()
        if not site_data:
            return self.xtjson.json_params_error()
        vn_bank_datas = []
        vn_not_select_banks = []
        bank_datas = BankTable.find_many({'country': COUNTRYS.VN}) or []
        for data in bank_datas:
            if '_id' in data:
                data.pop('_id')
            vn_bank_datas.append(data)
            cc = ThreePartyBankTable.find_one({'bank_uuid': data.get('uuid'), 'statu': True}) or {}
            if not cc:
                vn_not_select_banks.append(data.get('uuid'))

        ph_bank_datas = []
        ph_not_select_banks = []
        bank_datas = BankTable.find_many({'country': COUNTRYS.PH}) or []
        for data in bank_datas:
            if '_id' in data:
                data.pop('_id')
            ph_bank_datas.append(data)
            cc = ThreePartyBankTable.find_one({'bank_uuid': data.get('uuid'), 'statu': True}) or {}
            if not cc:
                ph_not_select_banks.append(data.get('uuid'))

        _result_data = {
            'site_data': site_data,
            'vn_bank_datas': vn_bank_datas,
            'ph_bank_datas': ph_bank_datas,
            'vn_not_select_banks': vn_not_select_banks,
            'ph_not_select_banks': ph_not_select_banks,
        }
        return self.xtjson.json_result(data=_result_data)

    def post_other_way(self):
        if self.action == 'getSiteConfig':
            site_data = self.getConfig()
            if not site_data:
                return self.xtjson.json_params_error()
            self.add_SystemLog(f'获取代付配置', method='POST')
            return self.xtjson.json_result(data=site_data)
        if self.action == 'updatePayoutConfig':
            payount_statu = self.request_data.get('payount_statu')
            batch_payout_amount_limit = self.request_data.get('batch_payout_amount_limit') or 0
            try:
                batch_payout_amount_limit = int(batch_payout_amount_limit)
            except:
                return self.xtjson.json_params_error('金额填写错误！')
            self.data_from['payount_statu'] = payount_statu or False
            self.data_from['batch_payout_amount_limit'] = batch_payout_amount_limit

            _site_data = self.MCLS.find_one({})
            if _site_data:
                self.MCLS.update_one({'uuid': _site_data.get('uuid')}, {'$set': self.data_from})
            else:
                self.MCLS.insert_one(self.data_from)
            self.add_SystemLog('更新代付配置')
            return self.xtjson.json_result()
        if self.action == 'updatePhConfig':
            ph_maintain_bankcodes = self.request_data.get('ph_maintain_bankcodes') or []
            ph_payount_statu = self.request_data.get('ph_payount_statu')
            fisbursed_amount_interval = self.request_data.get('fisbursed_amount_interval') or []

            _fisbursed_amount_interval = []
            for data in fisbursed_amount_interval:
                try:
                    amount_min = int(data.get('amount_min') or 0)
                    amount_max = int(data.get('amount_max') or 0)
                    amount = int(data.get('amount') or 0)
                except:
                    return self.xtjson.json_params_error('金额错误！')
                _fisbursed_amount_interval.append({
                    'amount_min': amount_min,
                    'amount_max': amount_max,
                    'amount': amount,
                })

            _site_data = self.MCLS.find_one({})
            if _site_data:
                self.MCLS.update_one({'uuid': _site_data.get('uuid')}, {'$set': {
                    'ph_maintain_bankcodes': ','.join(ph_maintain_bankcodes),
                    'ph_payount_statu': ph_payount_statu or False,
                    'fisbursed_amount_interval': _fisbursed_amount_interval,
                }})
            self.add_SystemLog('更新菲律宾代付配置', method='POST')
            return self.xtjson.json_result()
        if self.action == 'updateVnConfig':
            vn_maintain_bankcodes = self.request_data.get('vn_maintain_bankcodes') or []
            vn_payount_statu = self.request_data.get('vn_payount_statu')

            _site_data = self.MCLS.find_one({})
            if _site_data:
                self.MCLS.update_one({'uuid': _site_data.get('uuid')}, {'$set': {
                    'vn_maintain_bankcodes': ','.join(vn_maintain_bankcodes),
                    'vn_payount_statu': vn_payount_statu or False,
                }})
            self.add_SystemLog('更新越南代付配置', method='POST')
            return self.xtjson.json_result()


# 代付订单列表
class payoutOrderView(CmsTableViewBase):
    add_url_rules = [['/payout', 'payoutOrder']]
    per_page = 30
    MCLS = payoutOrderTable
    title = '代付订单'
    permission = CMS_PERMISSION_ALL.payoutOrderList

    def getThreePartyPtDatas(self):
        country = self.data_dict.get('country')
        _datas1 = ThreePartyBankTable.find_many({
            'bank_code': self.data_dict.get('payee_bank_code'),
            'statu': True,
        })
        if not _datas1:
            return self.xtjson.json_params_error('无可支付方式01！')

        amount = self.data_dict.get('order_amount')
        sf_datas = []  # 三方数据
        sf_datasss = {}  # 三方缓存数据
        for _d in _datas1:
            sf_data = sf_datasss.get(_d.get('three_party_uuid'))
            if not sf_data:
                sf_data = ThreePartyTable.find_one({'uuid': _d.get('three_party_uuid')}) or {}
                sf_datasss[_d.get('three_party_uuid')] = sf_data

            if sf_data.get('country') != country or not sf_data.get('payout_statu') or not sf_data.get('payout_qqsfxd_statu'):
                continue

            payout_znjdqjdd_statu = sf_data.get('payout_znjdqjdd_statu') or False
            payout_amount_min = sf_data.get('payout_amount_min') or 0
            payout_amount_max = sf_data.get('payout_amount_max') or 0
            payout_ck_amount_min = sf_data.get('payout_ck_amount_min') or 0
            payout_ck_amount_max = sf_data.get('payout_ck_amount_max') or 0

            if payout_znjdqjdd_statu:
                if payout_amount_max and payout_amount_min:
                    if amount < payout_amount_min or amount > payout_amount_max:
                        continue
            else:
                if payout_ck_amount_min and payout_ck_amount_max:
                    if amount < payout_ck_amount_min or amount > payout_ck_amount_max:
                        continue
            sf_datas.append({'uuid': sf_data.get('uuid'), 'name': sf_data.get('name')})

        if not sf_datas:
            return False, '无可支付方式02！'
        return self.xtjson.json_result(data={'sf_datas': sf_datas})

    def ff11(self):
        threeparty_uuid = self.request_data.get('threeparty_uuid')
        if not threeparty_uuid:
            return self.xtjson.json_params_error('请选择三方！')
        if self.data_dict.get('tp_create_order_statu') == SF_CREATE_ORDER_STATU.create_progress:
            return self.xtjson.json_params_error('订单提交三方下单中，禁止操作！')
        if self.data_dict.get('callback_statu') == CallbackState.SUCCESS:
            return self.xtjson.json_params_error('订单已处理！')
        if self.data_dict.get('pay_statu') == PAY_STATUS.ispay:
            return self.xtjson.json_params_error('订单已支付！')
        if self.data_dict.get('pay_statu') == PAY_STATUS.paying:
            return self.xtjson.json_params_error('订单支付中！')

        sf_data = ThreePartyTable.find_one({'uuid': threeparty_uuid}) or {}
        _start, _res = payout_channel_create(sf_data, self.data_dict)
        if not _start:
            self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {
                'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_fail,
                'sf_create_error_msg': _res or '支付提交失败！',
            }})
            return self.xtjson.json_params_error(_res or '支付提交失败！')

        self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {
            'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_success,
            'sf_create_error_msg': '',
        }})
        payoutOrderProcessTable.insert_one({
            'order_id': self.data_dict.get('order_id'),
            'text': f'三方支付下单成功，三方名称：{sf_data.get("name")}'
        })
        self.add_SystemLog(f'代付订单向三方提交下单，订单号：{self.data_dict.get("order_id")}')
        return

    def exportData(self, datas, log_uuid, export_folder, filename):
        ''' 导出数据 '''
        export_data = ExportDataModel.find_one({'uuid': log_uuid})
        if not export_data:
            return
        try:
            if not os.path.exists(export_folder):
                os.makedirs(export_folder)
            crr_count = 0

            wb = Workbook()
            wa = wb.active
            row = 1
            header = ['订单号', '商户名称', '商户订单号', '三方', '国家', '收款银行', '收款账号', '收款人', '订单金额', '手续费',  '订单时间', '支付状态', '回调状态', '回调类型', '回调时间']
            for h in range(len(header)):
                wa.cell(row=row, column=h+1, value=header[h])

            merchant_data_dict = {}
            sf_datas = {}
            for data in datas:
                row += 1

                merchant_id = data.get('merchant_id') or ''
                merchant_data = merchant_data_dict.get(merchant_id)
                if not merchant_data:
                    merchant_data = MerchantTable.find_one({'merchant_id': merchant_id}) or {}
                    merchant_data_dict[merchant_id] = merchant_data

                wa.cell(row=row, column=1, value=str(data.get('order_id') or ''))
                wa.cell(row=row, column=2, value=str(merchant_data.get('merchant_name') or ''))
                wa.cell(row=row, column=3, value=str(data.get('merchant_order_id') or ''))

                three_party_data = sf_datas.get(data.get('three_party_uuid'))
                if not three_party_data:
                    three_party_data = ThreePartyTable.find_one({'uuid': data.get('three_party_uuid')})
                    sf_datas[data.get('three_party_uuid')] = three_party_data
                wa.cell(row=row, column=4, value=three_party_data.get('name') or '')

                country = three_party_data.get('country')
                wa.cell(row=row, column=5, value=COUNTRYS.COUNTRY_DICT.get(country).get('name'))

                wa.cell(row=row, column=6, value=str(data.get('payee_bank_code') or ''))
                wa.cell(row=row, column=7, value=str(data.get('payee_account') or ''))
                wa.cell(row=row, column=8, value=str(data.get('payee_owner') or ''))
                wa.cell(row=row, column=9, value=self.format_money(str(data.get('order_amount') or '0')))
                wa.cell(row=row, column=10, value=self.format_money(str(data.get('repay_amount') or '0')))
                wa.cell(row=row, column=11, value=data.get('order_time').strftime('%Y-%m-%d %H:%M:%S'))
                statu_text = '未支付'
                if data.get('pay_statu') == PAY_STATUS.ispay:
                    statu_text = '已支付'
                if data.get('pay_statu') == PAY_STATUS.pay_reject:
                    statu_text = '驳回支付'
                wa.cell(row=row, column=12, value=statu_text)
                if data.get('callback_statu') == CallbackState.SUCCESS:
                    call_text = '回调成功'
                elif data.get('callback_statu') == CallbackState.FAILED:
                    call_text = '回调失败'
                else:
                    call_text = '未回调'
                wa.cell(row=row, column=13, value=call_text)
                wa.cell(row=row, column=14, value=CallbankType.name_dict.get(data.get('callback_type')) or '' if data.get('callback_statu') == CallbackState.SUCCESS else '')
                wa.cell(row=row, column=15, value=data.get('callback_time').strftime('%Y-%m-%d %H:%M:%S') if data.get('callback_statu') == CallbackState.SUCCESS else '')

                crr_count += 1
                if crr_count % 100 == 0:
                    export_data['out_count'] = crr_count
                    ExportDataModel.save(export_data)

            file_path = os.path.join(export_folder, filename)
            wb.save(file_path)
            export_data['out_count'] = crr_count
            export_data['statu'] = EXPORT_STATU.successed
            ExportDataModel.save(export_data)
            return True
        except Exception as e:
            export_data['note'] = str(e)
            export_data['statu'] = EXPORT_STATU.failed
            ExportDataModel.save(export_data)
            return

    def orderProcess(self):
        datas = []
        _dds = payoutOrderProcessTable.find_many({'order_id': self.data_dict.get('order_id')})
        for data in _dds:
            datas.append({
                'time': self.format_time_func(data.get('create_time')),
                'text': data.get('text') or ''
            })
        if self.data_dict.get('note'):
            datas.append({
                'text': '备注：'+(self.data_dict.get('note') or ''),
            })
        return self.xtjson.json_result(data=datas)

    def get_filter_dict(self):
        dd = {}
        fields = self.MCLS.fields()
        statu, res = self.search_func(fields)
        if statu:
            dd.update(res[0])
            self.search_dict.update(res[1])

        SearchContent = request.args.get('SearchContent') or ''
        selectSearchType = request.args.get('selectSearchType') or ''
        SearchContent = SearchContent.strip()
        selectSearchType = selectSearchType.strip()
        if selectSearchType.strip() and SearchContent.strip():
            if selectSearchType == 'merchant_id':
                dd.update({'merchant_id': SearchContent})
            if selectSearchType == 'merchant_name':
                merchant_data = MerchantTable.find_one({'merchant_name': SearchContent}) or {}
                dd.update({'merchant_id': merchant_data.get('merchant_id') or ''})
            if selectSearchType == 'order_id':
                dd.update({'order_id': SearchContent})
            if selectSearchType == 'channel_order_id':
                dd.update({'channel_order_id': SearchContent})
            if selectSearchType == 'payee_account':
                dd.update({'payee_account': SearchContent})
            if selectSearchType == 'order_amount':
                dd.update({'order_amount': SearchContent})
            if selectSearchType == 'merchant_order_id':
                dd.update({'merchant_order_id': SearchContent})
            if selectSearchType == 'payee_owner':
                dd.update({'payee_owner': SearchContent})
            if selectSearchType == 'three_party_name':
                sf_data = ThreePartyTable.find_one({'name': SearchContent.strip()}) or {}
                dd.update({'three_party_uuid': sf_data.get('uuid') or ''})

        sort_type = request.args.get('sort_type')
        if sort_type and sort_type.strip():
            if len(sort_type.rsplit('_', 1)) == 2:
                filed, vv = sort_type.rsplit('_', 1)
                if vv == '0':
                    self.sort = [[filed, -1]]
                if vv == '1':
                    self.sort = [[filed, 1]]
            self.search_dict['sort_type'] = sort_type
        _order_time, start_time, end_time = self.get_reqorder()
        order_time = {'$gte': start_time, '$lte': end_time}

        if 'pay_time' not in dd and not request.args.get('order_time'):
            dd['order_time'] = order_time
            self.search_dict['order_time'] = _order_time
        if request.args.get('order_time'):
            dd['order_time'] = order_time
            self.search_dict['order_time'] = _order_time

        sek = ['merchant_name', 'sf_name']
        for k in sek:
            _vv = request.args.get(k)
            if not _vv or not _vv.strip():
                continue
            _vv = _vv.strip()
            if k == 'merchant_name':
                merchant_data = MerchantTable.find_one({'merchant_name': _vv}) or {}
                dd['merchant_id'] = merchant_data.get('merchant_id')
            if k == 'sf_name':
                sf_data = ThreePartyTable.find_one({'name': _vv}) or {}
                dd['three_party_uuid'] = sf_data.get('uuid')

        callback_statu = request.args.get('callback_statu')
        if callback_statu and callback_statu.strip():
            if callback_statu == CallbackState.TIME_OUT_NOT_CALLEDBACK:
                dd['callback_statu'] = {'$in':[CallbackState.NOT_CALLEDBACK, CallbackState.FAILED]}
                end_time = datetime.datetime.now() + datetime.timedelta(minutes=30)
                dd['order_time'] = {'$gte': start_time, '$lte': end_time}
            else:
                dd['callback_statu'] = callback_statu

        fields = self.MCLS.fields()
        statu, res = self.search_func(fields)
        if statu:
            dd.update(res[0])

        return dd

    def get_reqorder(self):
        order_time = request.args.get('order_time')
        if order_time and order_time.strip():
            start_time, end_time = self.by_silce(order_time)
        else:
            crrdate = datetime.datetime.now()
            start_time = datetime.datetime.combine(crrdate.date(), datetime.datetime.min.time())
            end_time = datetime.datetime.combine(crrdate.date(), datetime.datetime.max.time())
            order_time = start_time.strftime('%Y-%m-%d %H:%M:%S') + '|' + end_time.strftime('%Y-%m-%d %H:%M:%S')
        return order_time, start_time, end_time

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        merchant_datas = {}
        payout_channel_datas = {}
        sf_datas = {}
        for da in all_datas:
            merchant_data = merchant_datas.get(da.get('merchant_id')) or {}
            if not merchant_data:
                merchant_data = MerchantTable.find_one({'merchant_id': da.get('merchant_id')}) or {}
                merchant_datas[da.get('merchant_id')] = merchant_data
            da['merchant_id'] = merchant_data.get('merchant_id')
            da['merchant_name'] = merchant_data.get('merchant_name')

            three_party_uuid = da.get('three_party_uuid')
            if three_party_uuid:
                sf_data = sf_datas.get(three_party_uuid) or {}
                if not sf_data:
                    sf_data = ThreePartyTable.find_one({'uuid': da.get('three_party_uuid')}) or {}
                    sf_datas[da.get('three_party_uuid')] = sf_data
                da['three_party_name'] = sf_data.get('name')
                country = sf_data.get('country')
                _vv = COUNTRYS.COUNTRY_DICT.get(country) or {}
                da['country'] = _vv.get('name') or ''

            bank_data = BankTable.find_one({'code': da.get('payee_bank_code')}) or {}
            da['bank_code'] = bank_data.get('code')

            da['order_time2'] = da.get('order_time').strftime('%Y-%m-%d %H:%M:%S')

            if '_id' in da:
                da['_id'] = str(da['_id'])
            for k, v in da.items():
                if isinstance(v, datetime.datetime):
                    da[k] = v.strftime('%H:%M:%S')
            datas.append(da)
        self.context['all_datas'] = datas
        self.format_all_datas = False

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.payoutTotal):
            if self.action == 'getTotalData':
                filter_dict = self.get_filter_dict()
                self.add_SystemLog('代付统计数据！', method='POST')
                _data = Mgr_PayBehalfTotal2.run_main(filter_dict)
                return self.xtjson.json_result(data=_data)
        if self.check_permission(CMS_PERMISSION_ALL.payoutExportData):
            if self.action == 'export_order':
                filter_dict = self.get_filter_dict()
                datas = payoutOrderTable.find_many(filter_dict)
                absolute_folter = os.path.join(current_app.root_path, self.project_static_folder)
                export_folder = os.path.join(absolute_folter, ASSETS_FOLDER, EXPORT_FOLDER, 's')
                filename = generate_unique_number() + '.xlsx'
                _out_data_dict = {
                    'filename': filename,
                    'statu': EXPORT_STATU.ongoing,
                    'path': os.path.join(export_folder, filename).replace(absolute_folter, ''),
                    'total': len(datas),
                    'out_count': 0,
                    'note': '代收订单-' + datetime.datetime.now().strftime('%Y%m%d%H%M%S'),
                    'admin_uuid': self.current_admin_dict.get('uuid'),
                }
                uuid = ExportDataModel.insert_one(_out_data_dict)
                threading.Thread(target=self.exportData, args=(datas, uuid, export_folder, filename)).start()
                self.add_SystemLog('导出代付数据！', method='POST')
                return self.xtjson.json_result(message='数据导出中，请稍后到"导出文件"中查看数据！')
        if self.check_permission(CMS_PERMISSION_ALL.payoutReject):
            if self.action == 'batch_reject_order':
                data_uuids = self.request_data.get('data_uuids') or []
                remark_text = self.request_data.get('remark_text')
                if not data_uuids or not remark_text :
                    return self.xtjson.json_params_error('缺少数据！')
                for data_uuid in data_uuids:
                    order_data = payoutOrderTable.find_one({
                        'uuid': data_uuid,
                    })
                    if not order_data:
                        continue

                    merchant_data = MerchantTable.find_one({'merchant_id': order_data.get('merchant_id')})
                    if not merchant_data:
                        return self.xtjson.json_params_error('商户不存在！')

                    data_from = {}
                    dealwith_time = datetime.datetime.now()
                    data_from['pay_statu'] = PAY_STATUS.pay_reject
                    data_from['dealwith_time'] = dealwith_time
                    data_from['rejection_msg'] = remark_text.strip()
                    payoutOrderTable.update_one({'uuid': data_uuid}, {'$set': data_from})

                    # 添加订单流程
                    payoutOrderProcessTable.insert_one({
                        'order_id': order_data.get('order_id'),
                        'text': f'驳回支付，处理方式：手动，原因：{remark_text}，处理人：{self.current_admin_dict.get("account")}'
                    })

                    ptext = f'回调订单，操作人：{self.current_admin_dict.get("account")}，回调类型：手动回调，回调结果：'
                    _state, _res = payoutCallbackOrderFunc(data_uuid, is_manual=True, admin_uuid=self.current_admin_dict.get('uuid'), note=remark_text.strip(), msg=remark_text.strip())
                    if not _state:
                        ptext += '失败'
                        payoutOrderProcessTable.insert_one({'order_id': order_data.get('order_id'), 'text': ptext})
                        continue

                    text = '【代付驳回支付】\n'
                    text += f"商户Id: {order_data.get('merchant_id')}\n"
                    text += f"订单号: {self.data_dict.get('order_id')}\n"
                    text += f"商户订单号: {self.data_dict.get('merchant_order_id')}\n"
                    text += f"订单金额: {self.data_dict.get('order_amount')}\n"
                    text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                    text += f"原因: {remark_text.strip() or ''}"
                    _ddl = {
                        'text': text,
                        'sned_state': False,
                        'send_mch_group': True,
                        'merchant_id': order_data.get('merchant_id'),
                    }
                    TelegramSendMessageTable.insert_one(_ddl)
                    ptext += '成功'
                    payoutOrderProcessTable.insert_one({'order_id': order_data.get('order_id'), 'text': ptext})
                    payout_goback(order_uuid=data_uuid, merchant_data=merchant_data)

                self.add_SystemLog(f'批量代付驳回支付！')
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.payoutCreateOrder):
            if self.action == 'batchCreateOrder':
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.payoutPlzfsf):
            if self.action == 'batchSubSfPayOrder':
                select_uuids = self.request_data.get('select_uuids') or []
                if not select_uuids:
                    return self.xtjson.json_params_error('请选择数据！')
                for data_uuid in select_uuids:
                    order_data = self.MCLS.find_one({'uuid': data_uuid})
                    if not order_data:
                        continue
                    if self.data_dict.get('tp_create_order_statu') == SF_CREATE_ORDER_STATU.create_progress:
                        continue
                    if self.data_dict.get('callback_statu') == CallbackState.SUCCESS:
                        continue
                    if self.data_dict.get('pay_statu') == PAY_STATUS.ispay:
                        continue
                    if self.data_dict.get('pay_statu') == PAY_STATUS.paying:
                        continue
                    amount = order_data.get('order_amount')
                    bankCode = order_data.get('payee_bank_code')
                    merchant_data = MerchantTable.find_one({'merchant_id': order_data.get('merchant_id')}) or {}
                    _statu, _Res = payout_control_func(merchant_data, bankCode, amount, pcsf_uuid=order_data.get('three_party_uuid'), automatic_zf=True)
                    if _statu:
                        sf_data = _Res.get('sf_data')
                        payoutOrderProcessTable.insert_one({
                            'order_id': order_data.get('order_id'),
                            'text': f'手动批量转其他三方支付，三方名称：{sf_data.get("name")}，操作人：{self.current_admin_dict.get("account")}',
                        })
                        _update_data = {}
                        _update_data.update({
                            'three_party_uuid': sf_data.get('uuid'),
                            'pay_statu': PAY_STATUS.notpay,
                            'three_party_create_order': False,
                            'channel_callback_statu': False,
                            'is_test_order': False,
                            'callback_statu': CallbackState.NOT_CALLEDBACK,
                            'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_progress,
                        })
                        payoutOrderTable.update_one({'_id': order_data.get('_id')}, {'$set': _update_data})
                    else:
                        payoutOrderProcessTable.insert_one({
                            'order_id': order_data.get('order_id'),
                            'text': f'手动批量转其他三方支付，获取支付三方失败，备注："{_Res or ""}"，操作人：{self.current_admin_dict.get("account")}',
                        })
                    self.add_SystemLog(f'批量代付转发其它三方，订单号：{order_data.get("order_id")}')
                return self.xtjson.json_result()

    def post_data_other_way(self):
        # 支付订单
        if self.check_permission(CMS_PERMISSION_ALL.payoutOrderPassing):
            if self.action == 'payOrder':
                note = self.request_data.get('note') or ''
                if not note or not note.strip():
                    return self.xtjson.json_params_error('请输入备注！')
                if self.data_dict.get('pay_statu') in [PAY_STATUS.ispay, PAY_STATUS.pay_failed]:
                    self.add_SystemLog(f'支付订单：该订单已处理！订单号：{self.data_dict.get("order_id")}')
                    return self.xtjson.json_params_error('该订单已处理！')

                merchant_data = MerchantTable.find_one({'merchant_id': self.data_dict.get('merchant_id')})
                if not merchant_data:
                    self.add_SystemLog('支付订单：商户不存在，订单号：{self.data_dict.get("order_id")}', method='POST')
                    return self.xtjson.json_params_error('商户不存在！')

                order_amount = self.data_dict.get('order_amount')
                repay_amount = self.data_dict.get('repay_amount')
                _amount = order_amount + repay_amount

                pay_time = datetime.datetime.now()
                self.data_from['actual_amount'] = order_amount
                self.data_from['force_ispay'] = True
                self.data_from['pay_statu'] = PAY_STATUS.ispay
                self.data_from['processor_uid'] = self.current_admin_dict.get('uuid')
                self.data_from['pay_time'] = pay_time
                # self.data_from['note'] = note
                self.MCLS.update_one({'uuid': self.data_uuid},{'$set': self.data_from})

                # 添加订单流程
                payoutOrderProcessTable.insert_one({
                    'order_id': self.data_dict.get('order_id'),
                    'text': f'通过订单，处理方式：手动，处理人：{self.current_admin_dict.get("account")}，提交备注：{note}',
                })

                # 代付回调
                ptext = f'回调订单，操作人：{self.current_admin_dict.get("account")}，回调类型：手动回调，回调结果：'
                _state, _res = payoutCallbackOrderFunc(self.data_uuid, is_manual=True, admin_uuid=self.current_admin_dict.get('uuid'), note='强制付款')
                if _state:
                    ptext += '成功'
                else:
                    ptext += '失败'
                payoutOrderProcessTable.insert_one({
                    'order_id': self.data_dict.get('order_id'), 'text': ptext+f'，处理人：{self.current_admin_dict.get("account")}',
                })
                self.add_SystemLog(f'通过订单，订单号：{ self.data_dict.get("order_id") or "" }！', method='POST')
                text = '【代付订单通过】\n'
                text += f"系统订单号: {self.data_dict.get('order_id')}\n"
                text += f"商户订单号: {self.data_dict.get('merchant_order_id')}\n"
                text += f"订单金额: {self.format_money(order_amount)}\n"
                text += f"操作人: {self.current_admin_dict.get('account')}\n"
                text += f"操作IP: {self.getIp()}\n"
                text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                text += f"备注: {note or ''}"
                _ddl = {
                    'sned_state': False,
                    'option_user_account': self.current_admin_dict.get('account'),
                    'option_user_uuid': self.current_admin_dict.get('uuid'),
                    'ip': self.getIp(),
                    'text': text,
                    'send_monitor_group': True,
                }
                TelegramSendMessageTable.insert_one(_ddl)
                return self.xtjson.json_result()
        # 拒绝订单
        if self.check_permission(CMS_PERMISSION_ALL.payoutReject):
            if self.action == 'is_reject_pay':
                if self.data_dict.get('callback_statu') == CallbackState.SUCCESS:
                    return self.xtjson.json_params_error('该订单已处理！')
                if self.data_dict.get('is_processed'):
                    return self.xtjson.json_params_error('该订单已处理！')

                reason_msg = self.request_data.get('reason_msg')
                if not reason_msg or not reason_msg.strip():
                    return self.xtjson.json_params_error('请选择拒绝原因！')

                merchant_data = MerchantTable.find_one({'merchant_id': self.data_dict.get('merchant_id')})
                if not merchant_data:
                    return self.xtjson.json_params_error('商户不存在！')

                dealwith_time = datetime.datetime.now()
                self.data_from['pay_statu'] = PAY_STATUS.pay_reject
                self.data_from['dealwith_time'] = dealwith_time
                self.data_from['is_processed'] = True
                self.data_from['rejection_msg'] = reason_msg.strip()
                self.MCLS.update_one({'uuid': self.data_uuid},{'$set': self.data_from})

                text = '【代付订单驳回】\n'
                text += f"系统订单号: {self.data_dict.get('order_id')}\n"
                text += f"商户订单号: {self.data_dict.get('merchant_order_id')}\n"
                text += f"订单金额: {self.format_money(self.data_dict.get('order_amount'))}\n"
                text += f"操作人: {self.current_admin_dict.get('account')}\n"
                text += f"操作IP: {self.getIp()}\n"
                text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                text += f"备注: {reason_msg or ''}"
                _ddl = {
                    'sned_state': False,
                    'option_user_account': self.current_admin_dict.get('account'),
                    'option_user_uuid': self.current_admin_dict.get('uuid'),
                    'ip': self.getIp(),
                    'text': text,
                    'send_monitor_group': True,
                }
                TelegramSendMessageTable.insert_one(_ddl)

                # 添加订单流程
                payoutOrderProcessTable.insert_one({
                    'order_id': self.data_dict.get('order_id'),
                    'text': f'拒绝支付，处理方式：手动，原因：{reason_msg}，处理人：{self.current_admin_dict.get("account")}'
                })

                ptext = f'回调订单，操作人：{self.current_admin_dict.get("account")}，回调类型：手动回调，回调结果：'
                _state,_res = payoutCallbackOrderFunc(self.data_uuid, is_manual=True, admin_uuid=self.current_admin_dict.get('uuid'), note=reason_msg.strip(), msg=reason_msg.strip())
                if not _state:
                    ptext += '失败'
                    payoutOrderProcessTable.insert_one({'order_id': self.data_dict.get('order_id'), 'text': ptext})
                    return self.xtjson.json_params_error('回调失败！')

                ptext += '成功'
                payoutOrderProcessTable.insert_one({'order_id': self.data_dict.get('order_id'), 'text': ptext})
                payout_goback(order_uuid=self.data_uuid, merchant_data=merchant_data)

                self.add_SystemLog(f'代付驳回支付，订单号：{ self.data_dict.get("order_id") or "" }！')

                return self.xtjson.json_result()
        # 更新备注
        if self.check_permission(CMS_PERMISSION_ALL.payoutUpdateNote):
            if self.action == 'updateNote':
                note = self.request_data.get('note') or ''
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {'note': note.strip()}})
                self.add_SystemLog(f'更新备注，订单号：{ self.data_dict.get("order_id") or "" }', method='POST')
                return self.xtjson.json_result()
        # 订单回调
        if self.check_permission(CMS_PERMISSION_ALL.payoutOrderCallback):
            if self.action == 'callbackOrder':
                merchant_data = MerchantTable.find_one({'merchant_id': self.data_dict.get('merchant_id')})
                if not merchant_data:
                    return self.xtjson.json_params_error('商户不存在！')
                if self.data_dict.get('callback_statu') == CallbackState.SUCCESS:
                    return self.xtjson.json_params_error('订单已处理！')
                msg = ''
                note = ''
                cadata = payoutCallbackLogTable.find_one({'order_uuid': self.data_uuid}, sort=[['create_time', -1]]) or {}
                if self.data_dict.get('pay_statu') == PAY_STATUS.pay_failed:
                    request_text = cadata.get('request_text') or {}
                    if isinstance(request_text, dict):
                        msg = request_text.get('msg') or ''
                        note = request_text.get('msg') or ''
                ptext = f'回调订单，操作人：{self.current_admin_dict.get("account")}，回调类型：手动回调，回调结果：'
                _state, _res = payoutCallbackOrderFunc(self.data_uuid, is_manual=True, admin_uuid=self.current_admin_dict.get('uuid'), note=note, msg=msg)
                if not _state:
                    ptext += '失败'
                    payoutOrderProcessTable.insert_one({'order_id': self.data_dict.get('order_id'), 'text': ptext})
                    self.add_SystemLog(f'手动回调订单失败，订单号：{self.data_dict.get("order_id") or ""}')
                    return self.xtjson.json_params_error('回调失败！')
                ptext += '成功'
                payoutOrderProcessTable.insert_one({'order_id': self.data_dict.get('order_id'), 'text': ptext})
                if self.data_dict.get('pay_statu') == PAY_STATUS.pay_failed:
                    payout_goback(order_uuid=self.data_uuid, merchant_data=merchant_data)
                self.add_SystemLog(f'手动回调订单成功，订单号：{ self.data_dict.get("order_id") or "" }')
                return self.xtjson.json_result()
        # 订单信息
        if self.check_permission(CMS_PERMISSION_ALL.payoutOrderProcess):
            if self.action == 'orderProcess':
                self.add_SystemLog(f'获取详细订单信息，订单号：{ self.data_dict.get("order_id") or "" }', method='POST')
                return self.orderProcess()
        # 订单查询
        if self.check_permission(CMS_PERMISSION_ALL.payoutQueryOrder):
            if self.action == 'orderSfQuery':
                return self.xtjson.json_result()
        # 请求三分下发
        if self.check_permission(CMS_PERMISSION_ALL.payoutSfcreateOrder):
            # 获取提交的三方
            if self.action == 'getThreePartyPtDatas':
                if self.data_dict.get('tp_create_order_statu') == SF_CREATE_ORDER_STATU.create_progress:
                    return self.xtjson.json_params_error('订单提交三方下单中，禁止操作！')
                return self.getThreePartyPtDatas()
            # 三方支付代付订单
            if self.action == 'subSfPayOrder':
                threeparty_uuid = self.request_data.get('threeparty_uuid')
                if not threeparty_uuid:
                    return self.xtjson.json_params_error('请选择三方！')
                if self.data_dict.get('tp_create_order_statu') == SF_CREATE_ORDER_STATU.create_progress:
                    return self.xtjson.json_params_error('订单提交三方下单中，禁止操作！')
                if self.data_dict.get('callback_statu') == CallbackState.SUCCESS:
                    return self.xtjson.json_params_error('订单已处理！')
                if self.data_dict.get('pay_statu') == PAY_STATUS.ispay:
                    return self.xtjson.json_params_error('订单已支付！')
                if self.data_dict.get('pay_statu') == PAY_STATUS.paying:
                    return self.xtjson.json_params_error('订单支付中！')
                sf_data = ThreePartyTable.find_one({'uuid': threeparty_uuid}) or {}
                _start, _res = payout_channel_create(sf_data, self.data_dict)
                if not _start:
                    self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {
                        'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_fail,
                        'sf_create_error_msg': _res or '支付提交失败！',
                    }})
                    return self.xtjson.json_params_error(_res or '支付提交失败！')

                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {
                    'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_success,
                    'sf_create_error_msg': '',
                }})
                payoutOrderProcessTable.insert_one({
                    'order_id': self.data_dict.get('order_id'),
                    'text': f'三方支付下单成功，三方名称：{sf_data.get("name")}'
                })
                self.add_SystemLog(f'代付订单向三方提交下单，订单号：{self.data_dict.get("order_id")}')
                return self.xtjson.json_result()
        # 查看支付凭证
        if self.check_permission(CMS_PERMISSION_ALL.payoutGfkjt):
            if self.action == 'payout_certificate':
                three_party_data = ThreePartyTable.find_one({'uuid': self.data_dict.get('three_party_uuid')}) or {}
                module_code = three_party_data.get('module_code')
                if not module_code:
                    return self.xtjson.json_params_error('无处理方式 01！')
                pay_channel_cls = PayModuleCls.module_cls.get(module_code)
                if not pay_channel_cls:
                    return self.xtjson.json_params_error('无处理方式 02！')

                _channel_d = {
                    "mch_id": three_party_data.get("mch_id", ""),
                    "secret_key": three_party_data.get("mch_secretkey", ""),
                    "secret_key2": three_party_data.get("mch_secretkey2", ""),
                    "public_key": three_party_data.get("public_key", ""),
                    "country": three_party_data.get("country", ""),
                    "mch_account": three_party_data.get("mch_account", ""),
                }
                _info = {}
                _res = pay_channel_cls(_channel_d, _info).payout_certificate(self.data_dict.get('order_id'))
                if not _res:
                    return self.xtjson.json_params_error('当前三方不支持获取凭证！')
                _api_log = {
                    "api_type": ThreepartyApiTypes.payout,
                    'three_party_uuid': three_party_data.get('uuid'),
                }
                _api_log.update(_res.get('log_dict') or {})
                ChannelApiLogTable.insert_one(_api_log)
                if not _res.get('status'):
                    return self.xtjson.json_params_error(_res.get('msg'))
                payImg = _res.get('payImg') or ''
                return self.xtjson.json_result(data={"payImg": payImg, 'type':'html'})


# 代付回调记录
class payoutCallbackLogView(CmsTableViewBase):
    add_url_rules = [['/payout/callbackLog', 'payoutCallbackLog']]
    per_page = 30
    MCLS = payoutCallbackLogTable
    title = '回调记录'
    permission = CMS_PERMISSION_ALL.payoutCallbackLog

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
        fff = {'create_time': self.get_req_time('create_time')}
        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        _dd = {}
        for da in all_datas:
            merchant_uuid = da.get('merchant_uuid')
            merchant_data = _dd.get(merchant_uuid)
            if not merchant_data:
                merchant_data = MerchantTable.find_one({'uuid': merchant_uuid})
                _dd[merchant_uuid] = merchant_data
            da['merchant_id'] = merchant_data.get('merchant_id')
            da['merchant_name'] = merchant_data.get('merchant_name')

            order_uuid = da.get('order_uuid')
            order_data = da.get(order_uuid)
            if not order_data:
                order_data = payoutOrderTable.find_one({'uuid': order_uuid})
            da['order_id'] = order_data.get('order_id')
            da['merchant_order_id'] = order_data.get('merchant_order_id')

            datas.append(da)
        self.context['all_datas'] = datas


# 批量提交下发
class BatchDistributionView(CmsTableViewBase):
    add_url_rules = [['/batchDistribution', 'BatchDistributionView']]
    per_page = 30
    MCLS = BatchDistributionTable
    title = '批量提交下发'
    permission = CMS_PERMISSION_ALL.batchDistribution

    def orderProcess(self):
        datas = []
        _dds = payoutOrderProcessTable.find_many({'order_id': self.data_dict.get('order_id')})
        for data in _dds:
            datas.append({
                'time': self.format_time_func(data.get('create_time')),
                'text': data.get('text') or ''
            })
        return self.xtjson.json_result(data=datas)

    def exportData(self, filter_dict, log_uuid, export_folder, filename):
        ''' 导出数据 '''
        MAX_ROWS = 500000
        BATCH_SIZE = 2000
        cursor = self.MCLS.collection().find(filter_dict).batch_size(BATCH_SIZE)
        export_data = ExportDataModel.find_one({'uuid': log_uuid})
        if not export_data:
            return
        try:
            if not os.path.exists(export_folder):
                os.makedirs(export_folder)
            crr_count = 0

            wb = Workbook()
            wa = wb.active
            row = 1
            header = [
                '订单号', '三方名称', '银行', '卡号', '收款人', '支付状态', '审核状态', '审核人', '金额', '订单时间', '支付时间', '操作人', '备注',
            ]
            for h in range(len(header)):
                wa.cell(row=row, column=h+1, value=header[h])

            sf_datas = {}
            for data in cursor.batch_size(BATCH_SIZE):
                row += 1

                three_party_data = sf_datas.get(data.get('three_party_uuid'))
                if not three_party_data:
                    three_party_data = ThreePartyTable.find_one({'uuid': data.get('three_party_uuid')})
                    sf_datas[data.get('three_party_uuid')] = three_party_data

                bank_data = BankTable.find_one({'code': data.get('payee_bank_code')}) or {}

                wa.cell(row=row, column=1, value=str(data.get('order_id') or ''))
                wa.cell(row=row, column=2, value=str(three_party_data.get('name') or ''))
                wa.cell(row=row, column=3, value=bank_data.get('code') or '')
                wa.cell(row=row, column=4, value=data.get('payee_account') or '')
                wa.cell(row=row, column=5, value=data.get('payee_owner') or '')
                statu_text = '未支付'
                if data.get('pay_statu') == PAY_STATUS.ispay:
                    statu_text = '已支付'
                if data.get('pay_statu') == PAY_STATUS.pay_reject:
                    statu_text = '驳回支付'
                if data.get('pay_statu') == PAY_STATUS.pay_failed:
                    statu_text = '支付失败'
                wa.cell(row=row, column=6, value=statu_text)

                review_statu_text = '未审核'
                if data.get('review_status') == reviewStatus.unknown_core:
                    review_statu_text = '已审核'
                if data.get('review_status') == reviewStatus.autonomous_laboratory:
                    review_statu_text = '已自动审核'
                wa.cell(row=row, column=7, value=review_statu_text)
                scientist_data = CmsUserTable.find_one({'uuid': data.get('scientist_uuid')}) or {}
                wa.cell(row=row, column=8, value=scientist_data.get('account') or '')
                wa.cell(row=row, column=9, value=data.get('order_amount') or '')
                wa.cell(row=row, column=10, value=data.get('create_time').strftime('%Y-%m-%d %H:%M:%S'))
                pay_time = ''
                if data.get('pay_time'):
                    pay_time = data.get('pay_time').strftime('%Y-%m-%d %H:%M:%S')
                wa.cell(row=row, column=11, value=pay_time)
                processor_data = CmsUserTable.find_one({'uuid': data.get('processor_uuid')}) or {}
                wa.cell(row=row, column=12, value=processor_data.get('account') or '')
                wa.cell(row=row, column=13, value=data.get('note') or '')

                crr_count += 1
                if crr_count % 100 == 0:
                    export_data['out_count'] = crr_count
                    ExportDataModel.save(export_data)

            file_path = os.path.join(export_folder, filename)
            wb.save(file_path)
            export_data['out_count'] = crr_count
            export_data['statu'] = EXPORT_STATU.successed
            ExportDataModel.save(export_data)
            return True
        except Exception as e:
            export_data['note'] = str(e)
            export_data['statu'] = EXPORT_STATU.failed
            ExportDataModel.save(export_data)
            return

    def sf_create_order111(self, three_party_data, order_data):
        bankCode = order_data.get('payee_bank_code')
        module_code = three_party_data.get('module_code')
        if not module_code:
            return False, '无处理方式 01！'
        pay_channel_cls = PayModuleCls.module_cls.get(module_code)
        if not pay_channel_cls:
            return False, '无处理方式 02！'

        api_domain = GLOBAL_PROJECT_CONFIG.get('API_MAIN_DOMAIN') or ''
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
            'bankCode': bankCode,
            'notifyUrl': f'https://{api_domain}/api/payout/dd3/callback/{order_data.get("order_id")}',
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
        self.MCLS.update_one({'order_id': order_data.get('order_id')}, {'$set': _update})
        return True, ''

    def sf_create_order(self, datas):
        for order_data in datas:
            if order_data.get('review_status') not in [reviewStatus.autonomous_laboratory, reviewStatus.unknown_core]:
                continue

            three_party_data = ThreePartyTable.find_one({'uuid': order_data['three_party_uuid']})
            _start, _res = self.sf_create_order111(three_party_data, order_data)
            if _start:
                self.MCLS.update_one({'uuid': order_data.get('uuid')}, {'$set': {
                    'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_success,
                    'sf_create_error_msg': '',
                }})
                payoutOrderProcessTable.insert_one({
                    'order_id': order_data.get('order_id'),
                    'text': f'三方支付下单成功，三方名称：{three_party_data.get("name")}'
                })
                continue
            self.MCLS.update_one({'uuid': order_data.get('uuid')}, {'$set': {
                'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_fail,
                'sf_create_error_msg': _res or '下单失败',
            }})
            payoutOrderProcessTable.insert_one({
                'order_id': order_data.get('order_id'),
                'text': f'三方支付下单失败，三方名称：{three_party_data.get("name")}，原因：{_res}'
            })

    def get_filter_dict(self):
        fff = {}
        SearchContent = request.args.get('SearchContent') or ''
        selectSearchType = request.args.get('selectSearchType') or ''
        SearchContent = SearchContent.strip()
        selectSearchType = selectSearchType.strip()
        if selectSearchType.strip() and selectSearchType.strip():
            if selectSearchType == 'payee_account':
                fff.update({'payee_account': SearchContent})
            if selectSearchType == 'order_id':
                fff.update({'order_id': SearchContent})
            if selectSearchType == 'note':
                fff.update({'note': {'$regex': SearchContent}})
            if selectSearchType == 'scientist_account':
                scientist_data = CmsUserTable.find_one({'account': SearchContent.strip()}) or {}
                fff.update({'scientist_uuid': scientist_data.get('uuid')})

        return fff

    def get_payee_owner(self):
        t = ''
        for i in range(10):
            t += random.choice(string.ascii_uppercase)
        return t

    def getThreePartyDatas(self):
        datas = ThreePartyTable.find_many({
            'country': COUNTRYS.PH,
            'payout_statu': True,
            'payout_qqsfxd_statu': True,
        }) or []
        o_ls = []
        _all_datas = []
        for da in datas:
            if da.get('module_code') == PayModuleCls.JiLiPay:
                one_data = {
                    'uuid': da.get('uuid'),
                    'name': da.get('name'),
                }
                o_ls.append(one_data)
                continue
            _all_datas.append({
                'uuid': da.get('uuid'),
                'name': da.get('name'),
            })
        ddls = o_ls + _all_datas
        return self.xtjson.json_result(data=ddls)

    def addBatchDistributionData(self):
        token = self.request_data.get('token')
        data_text = self.request_data.get('data_text')
        three_party_uuid = self.request_data.get('three_party_uuid')
        if not data_text:
            return self.xtjson.json_params_error('请输入下发数据！')
        _vvv = SiteRedis.get(token)
        if not _vvv or not token:
            return self.xtjson.json_params_error('添加失败！')
        _vvv = _vvv.decode()
        if not _vvv or _vvv != self.current_admin_dict.get('uuid'):
            return self.xtjson.json_params_error('权限鉴定失败！')
        three_party_data = ThreePartyTable.find_one({'uuid': three_party_uuid})
        if not three_party_data:
            return self.xtjson.json_params_error('三方信息错误！')

        datas = []
        total_order_amount = 0
        for dd in data_text.split('\n'):
            dd = dd.strip()
            if '#' in dd:
                text = '🚫🚫【批量提交下发-触发时提醒】🚫🚫\n'
                text += f"批量提交数据: \n"
                text += f'{data_text.strip()}\n'
                text += f"操作人: {self.current_admin_dict.get('account')}\n"
                text += f"操作IP: {self.getIp()}\n"
                text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                _ddl = {
                    'sned_state': False,
                    'text': text,
                    'send_monitor_group': True,
                }
                TelegramSendMessageTable.insert_one(_ddl)
                return self.xtjson.json_params_error('存在格式错误数据！')
            if len(dd.split('&')) != 3:
                return self.xtjson.json_params_error('存在格式错误数据！')
            try:
                order_amount = int(dd.split('&')[2])
            except:
                return self.xtjson.json_params_error('金额输入错误！')
            total_order_amount += order_amount
            datas.append({
                'payee_bank_code': dd.split('&')[0],
                'payee_account': dd.split('&')[1],
                'order_amount': order_amount,
            })
        if len(datas) >= 100:
            return self.xtjson.json_params_error('单词批量最多100！')

        pcdata = payountConfigTable.find_one({}) or {}
        batch_payout_amount_limit = pcdata.get('batch_payout_amount_limit') or 50000
        cdatas = []
        for dd in datas:
            _order_data = {
                'order_id': p_payout_generate_unique_order_id(),
                'order_amount': dd.get('order_amount'),
                'pay_statu': PAY_STATUS.notpay,
                'payee_bank_code': dd.get('payee_bank_code'),
                'payee_account': dd.get('payee_account'),
                'payee_owner': self.get_payee_owner(),
                'processor_uuid': self.current_admin_dict.get('uuid'),
                'three_party_uuid': three_party_uuid,
                'country': three_party_data.get('country'),
                'three_party_create_order': False,
                'note': '',
                'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_progress,
            }
            if batch_payout_amount_limit < total_order_amount:
                _order_data['review_status'] = reviewStatus.military_core
            else:
                _order_data['review_status'] = reviewStatus.autonomous_laboratory
            data_uuid = self.MCLS.insert_one(_order_data)
            payoutOrderProcessTable.insert_one({
                'order_id': _order_data.get('order_id'),
                'text': f'订单创建成功！',
            })
            _uuu ={}
            _uuu['uuid'] = data_uuid
            _uuu.update(_order_data)
            cdatas.append(_uuu)

        text = '🚫🚫【批量提交下发】🚫🚫\n'
        text += f"批量提交数据: \n"
        text += f'{data_text.strip()}\n'
        text += f"操作人: {self.current_admin_dict.get('account')}\n"
        text += f"操作IP: {self.getIp()}\n"
        text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
        _ddl = {
            'sned_state': False,
            'text': text,
            'send_monitor_group': True,
        }
        TelegramSendMessageTable.insert_one(_ddl)

        threading.Thread(target=self.sf_create_order, args=(cdatas,)).start()
        SiteRedis.dele(token)
        self.add_SystemLog(f'添加批量下发数据！')
        return self.xtjson.json_result()

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        sf_datas = {}
        for da in all_datas:
            sf_data = sf_datas.get(da.get('three_party_uuid')) or {}
            if not sf_data:
                sf_data = ThreePartyTable.find_one({'uuid': da.get('three_party_uuid')}) or {}
                sf_datas[da.get('three_party_uuid')] = sf_data
            da['three_party_name'] = sf_data.get('name')
            da['country'] = COUNTRYS.COUNTRY_DICT.get(sf_data.get('country')).get('name')

            bank_data = BankTable.find_one({'code': da.get('payee_bank_code')}) or {}
            da['bank_code'] = bank_data.get('code')

            processor_data = CmsUserTable.find_one({'uuid': da.get('processor_uuid')}) or {}
            da['processor_account'] = processor_data.get('account') or ''

            scientist_data = CmsUserTable.find_one({'uuid': da.get('scientist_uuid')}) or {}
            da['scientist_account'] = scientist_data.get('account') or ''

            clw_data = cumulativeWithdrawalAmountTable.find_one({
                'payee_account': da.get('payee_account'),
            }) or {}
            da['total_payout_amount'] = clw_data.get('total_payout_amount') or 0

            if '_id' in da:
                da['_id'] = str(da['_id'])
            for k, v in da.items():
                if isinstance(v, datetime.datetime):
                    da[k] = v.strftime('%H:%M:%S')
            datas.append(da)
        self.context['all_datas'] = datas
        self.format_all_datas = False

    def post_other_way(self):
        # 获取三方数据
        if self.action == 'getThreePartyDatas':
            return self.getThreePartyDatas()
        # 批量添加三方信息
        if self.check_permission(CMS_PERMISSION_ALL.batchDistributionAdd):
            # 请求添加验证
            if self.action == 'reqAddVerify':
                google_code = self.request_data.get('google_code')
                if not google_code:
                    return self.xtjson.json_params_error('缺少google码！')
                google_key = self.current_admin_dict.get('google_key')
                if not google_key:
                    google_key = self.current_admin_dict.get('uuid')
                s_label = current_app.config.get('PROJ_OTHER_CONFIG').get('GOOGLR_LABLE_MCH')
                googleObj = GooleVerifyCls(pwd=google_key, s_label=s_label, account=self.current_admin_dict.get('account'))
                if not googleObj.check_goole_code(google_code):
                    return self.xtjson.json_params_error('GOOGLE验证码输入错误！')
                kkk = str(shortuuid.uuid())
                SiteRedis.set(kkk, self.current_admin_dict.get("uuid"), expire=120)
                return self.xtjson.json_result(data={'token': kkk})
            # 添加批量下发数据
            if self.action == 'addBatchDistributionData':
                return self.addBatchDistributionData()
        # 数据统计
        if self.check_permission(CMS_PERMISSION_ALL.batchDistributionTotal):
            if self.action == 'getTotalData':
                filter_dict = {}
                fields = self.MCLS.fields()
                statu, res = self.search_func(fields)
                if not statu:
                    return self.xtjson.json_params_error(res)
                filter_dict.update(res[0])
                filter_dict.update(self.get_filter_dict())

                self.add_SystemLog('批量下发统计数据！', method='POST')
                _data = Mgr_PayBehalfTotal3.run_main(filter_dict)
                return self.xtjson.json_result(data=_data)
        # 批量审核
        if self.check_permission(CMS_PERMISSION_ALL.batchDistributionReview):
            if self.action == 'critical_science_core':
                google_code = self.request_data.get('google_code')
                if not google_code:
                    return self.xtjson.json_params_error('缺少google码！')
                google_key = self.current_admin_dict.get('google_key')
                if not google_key:
                    google_key = self.current_admin_dict.get('uuid')
                s_label = current_app.config.get('PROJ_OTHER_CONFIG').get('GOOGLR_LABLE_MCH')
                googleObj = GooleVerifyCls(pwd=google_key, s_label=s_label, account=self.current_admin_dict.get('account'))
                if not googleObj.check_goole_code(google_code):
                    return self.xtjson.json_params_error('GOOGLE验证码输入错误！')
                select_uuids = self.request_data.get('select_uuids') or []
                if not select_uuids:
                    return self.xtjson.json_params_error('未选择数据！')
                for data in select_uuids:
                    order_data = self.MCLS.find_one({
                        'uuid': data,
                    })
                    if not order_data:
                        return self.xtjson.json_params_error('所选数据有不存在订单！')
                    if order_data.get('pay_statu') == PAY_STATUS.ispay:
                        return self.xtjson.json_params_error('所选数据存在已支付订单！')
                    if order_data.get('review_status') != reviewStatus.military_core:
                        return self.xtjson.json_params_error('所选数据存在其他审核状态数据！')
                for data in select_uuids:
                    self.MCLS.update_one({'uuid': data}, {'$set': {
                        'review_status': reviewStatus.unknown_core,
                        'scientist_uuid': self.current_admin_dict.get('uuid'),
                    }})
                cdatas = []
                for data in select_uuids:
                    order_data = self.MCLS.find_one({
                        'uuid': data,
                    })
                    cdatas.append(order_data)

                    text = '🚫🚫【批量提交下发-通过审核】🚫🚫\n'
                    text += f"订单号: {order_data.get('order_id')}\n"
                    text += f"操作人: {self.current_admin_dict.get('account')}\n"
                    text += f"操作IP: {self.getIp()}\n"
                    text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                    _ddl = {
                        'sned_state': False,
                        'text': text,
                        'send_monitor_group': True,
                    }
                    TelegramSendMessageTable.insert_one(_ddl)

                threading.Thread(target=self.sf_create_order, args=(cdatas,)).start()
                self.add_SystemLog(f'批量审核订单！')
                return self.xtjson.json_result()
        # 导出数据
        if self.check_permission(CMS_PERMISSION_ALL.batchDistributionExportData):
            if self.action == 'exportData':
                filter_dict = self.get_filter_dict()
                fields = self.MCLS.fields()
                statu, res = self.search_func(fields)
                if statu:
                    filter_dict.update(res[0])

                total = self.MCLS.count(filter_dict)
                if total > 500000:
                    return self.xtjson.json_params_error('单次导出数据量不能大于500000！')
                
                absolute_folter = os.path.join(current_app.root_path, self.project_static_folder)
                export_folder = os.path.join(absolute_folter, ASSETS_FOLDER, EXPORT_FOLDER, 's')
                filename = generate_unique_number() + '.xlsx'
                _out_data_dict = {
                    'filename': filename,
                    'statu': EXPORT_STATU.ongoing,
                    'path': os.path.join(export_folder, filename).replace(absolute_folter, ''),
                    'total': total,
                    'out_count': 0,
                    'note': '批量下发-' + datetime.datetime.now().strftime('%Y%m%d%H%M%S'),
                    'admin_uuid': self.current_admin_dict.get('uuid'),
                }
                uuid = ExportDataModel.insert_one(_out_data_dict)
                threading.Thread(target=self.exportData, args=(filter_dict, uuid, export_folder, filename)).start()
                self.add_SystemLog('导出批量下发数据！')
                return self.xtjson.json_result(message='数据导出中，请稍后到"导出文件"中查看数据！')

    def post_data_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.batchDistributionUpdateNote):
            if self.action == 'updateNote':
                new_note = self.request_data.get('new_note') or ''
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {'note': new_note}})
                self.add_SystemLog(f'更新备注！数据uuid：{self.data_uuid}')
                return self.xtjson.json_result()
        # 订单信息
        if self.check_permission(CMS_PERMISSION_ALL.batchDistributionOrderProcess):
            if self.action == 'orderProcess':
                self.add_SystemLog(f'获取详细订单信息，订单号：{ self.data_dict.get("order_id") or "" }', method='POST')
                return self.orderProcess()
        # 三方支付代付订单
        if self.check_permission(CMS_PERMISSION_ALL.batchDistributionSfxd):
            if self.action == 'subSfPayOrder':
                threeparty_uuid = self.request_data.get('threeparty_uuid')
                if not threeparty_uuid:
                    return self.xtjson.json_params_error('请选择三方！')

                if self.data_dict.get('tp_create_order_statu') == SF_CREATE_ORDER_STATU.create_progress:
                    return self.xtjson.json_params_error('订单提交三方下单中，禁止操作！')
                if self.data_dict.get('pay_statu') == PAY_STATUS.ispay:
                    return self.xtjson.json_params_error('订单已支付！')
                if self.data_dict.get('pay_statu') == PAY_STATUS.paying:
                    return self.xtjson.json_params_error('订单支付中！')

                three_party_data = ThreePartyTable.find_one({'uuid': self.data_dict['three_party_uuid']})
                _start, _res = self.sf_create_order111(three_party_data, self.data_dict)
                if _start:
                    self.MCLS.update_one({'uuid': self.data_dict.get('uuid')}, {'$set': {
                        'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_success,
                        'sf_create_error_msg': '',
                    }})
                    payoutOrderProcessTable.insert_one({
                        'order_id': self.data_dict.get('order_id'),
                        'text': f'三方支付下单成功，三方名称：{three_party_data.get("name")}'
                    })
                else:
                    self.MCLS.update_one({'uuid': self.data_dict.get('uuid')}, {'$set': {
                        'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_fail,
                        'sf_create_error_msg': _res or '下单失败',
                    }})
                    payoutOrderProcessTable.insert_one({
                        'order_id': self.data_dict.get('order_id'),
                        'text': f'三方支付下单失败，三方名称：{three_party_data.get("name")}，原因：{_res}'
                    })

                self.add_SystemLog(f'批量下发订单向三方提交下单，订单号：{self.data_dict.get("order_id")}')
                return self.xtjson.json_result()
        # 积累归零
        if self.check_permission(CMS_PERMISSION_ALL.batchDistributionJlgl):
            if self.action == 'reset_to_zero':
                cumulativeWithdrawalAmountTable.update_one({'payee_account': self.data_dict.get('payee_account')}, {'$set': {
                    'total_payout_amount': 0
                }})
                self.add_SystemLog(f'批量下发订单，积累归零！订单号：{self.data_dict.get("order_id")}')
                return self.xtjson.json_result()


