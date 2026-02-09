import shortuuid, datetime, os, threading
from openpyxl import Workbook
from .cms_base import CmsTableViewBase
from constants import CMS_PERMISSION_ALL, CallbackState, CallbankType, PAY_STATUS, ASSETS_FOLDER, EXPORT_FOLDER, EXPORT_STATU, COUNTRYS
from models.pay_table import TunnelTable, CollectionOrderTable, PayCallbackLogTable, paymentOrderProcessTable
from flask import request, current_app
from models.mer_table import MerchantTable, MerchantClassifyTable, MerClassifyTunnelTable
from models.third_party_table import ThreePartyTable, ThreePartyPaymentConfigTable
from modules.view_helpres.view_func import callback_payOrder, payment_add_amount
from modules.proj_mod.third_party import PayModuleCls
from modules.view_helpres.total_func import Mgr_CollectionTotal2
from models.site_table import ExportDataModel
from common_utils.utils_funcs import generate_unique_number
from models.site_table import TelegramSendMessageTable



# 收款通道管理
class TunnelView(CmsTableViewBase):
    add_url_rules = [['/tunnle', 'tunnle_viewjyjy']]
    title = '收款通道类型'
    MCLS = TunnelTable
    permission = CMS_PERMISSION_ALL.tunnleManage

    def get_filter_dict(self):
        return {}

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        _datas = []
        for data in all_datas:
            _cou_data = COUNTRYS.COUNTRY_DICT.get(data.get('currency')) or {}
            data['currency_name'] = _cou_data.get('name') or ''
            _datas.append(data)

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.tunnleManageAdd):
            if self.action == 'addPaymentMethods':
                tunnel_name = self.request_data.get('tunnel_name') or ''
                code = self.request_data.get('code') or ''
                note = self.request_data.get('note') or ''
                country = self.request_data.get('country') or ''
                if not tunnel_name or not code or not country:
                    return self.xtjson.json_params_error('缺少数据！')

                if country not in COUNTRYS.COUNTRY_DICT:
                    return self.xtjson.json_params_error('国家参数错误！')

                _datauuid = shortuuid.uuid()
                self.data_from = {
                    'uuid': _datauuid,
                    'tunnel_name': tunnel_name.strip(),
                    'code': code,
                    'note': note,
                    'country': country,
                }
                self.add_SystemLog(f'添加收款通道类型，数据UUID：{_datauuid}')
                data_uuid = self.MCLS.insert_one(self.data_from)
                classify_datas = MerchantClassifyTable.find_many({})
                for classify_data in classify_datas:
                    MerClassifyTunnelTable.insert_one({
                        'classify_uuid': classify_data.get('uuid'),
                        'tunnel_uuid': data_uuid,
                        'statu': False,
                        'max_amount': 0,
                        'min_amount': 0,
                        'rate': 0,
                    })
                return self.xtjson.json_result()

    def post_data_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.tunnleManageEdit):
            if self.action == 'editPaymentMethods':
                tunnel_name = self.request_data.get('tunnel_name') or ''
                code = self.request_data.get('code') or ''
                note = self.request_data.get('note') or ''
                country = self.request_data.get('country') or ''
                if not tunnel_name or not code or not country:
                    return self.xtjson.json_params_error('缺少数据！')

                if country not in  COUNTRYS.COUNTRY_DICT:
                    return self.xtjson.json_params_error('国家参数错误！')

                self.data_from = {
                    'tunnel_name': tunnel_name.strip(),
                    'code': code,
                    'note': note,
                    'country': country,
                }
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': self.data_from})
                self.add_SystemLog(f'修改收款通道类型数据，数据UUID：{self.data_uuid}')
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.tunnleManageKg):
            if self.action == 'update_statu':
                if self.data_dict.get('tunnel_statu'):
                    self.data_from['tunnel_statu'] = False
                else:
                    self.data_from['tunnel_statu'] = True
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': self.data_from})
                self.add_SystemLog(f'更新收款通道类型状态')
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.tunnleManageDel):
            if self.action == 'del':
                self.MCLS.delete_one({'_id': self.data_dict.get('_id')})
                MerClassifyTunnelTable.delete_many({
                    'tunnel_uuid': self.data_uuid,
                    'statu': False,
                    'max_amount': 0,
                    'min_amount': 0,
                    'rate': 0,
                })
                self.add_SystemLog(f'删除收款通道类型，通道名称：{self.data_dict.get("tunnel_name")}，通道code：{self.data_dict.get("code")}')
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.tunnleManageQzPz):
            if self.action == 'getWeightDatas':
                datas = ThreePartyPaymentConfigTable.find_many({
                    'tunnel_uuid': self.data_uuid,
                    'statu': True,
                })
                _datas = []
                for data in datas:
                    sf_data = ThreePartyTable.find_one({'uuid': data['three_party_uuid']}) or {}
                    _datas.append({
                        'three_party_uuid': sf_data.get('uuid'),
                        'three_party_name': sf_data.get('name'),
                        'weight': data.get('weight') or 0,
                    })
                return self.xtjson.json_result(data=_datas)
            if self.action == 'updateWeightDatas':
                weightDatas = self.request_data.get('weightDatas') or []
                ccls = {}
                weight_total = 0
                for data in weightDatas:
                    weight = data.get('weight') or 0
                    three_party_uuid = data.get('three_party_uuid')
                    if not three_party_uuid:
                        return self.xtjson.json_params_error('数据错误！')
                    try:
                        weight = int(weight)
                    except:
                        return self.xtjson.json_params_error('权重值错误！')
                    weight_total += weight
                    ccls[three_party_uuid] = weight
                if weight_total > 10:
                    return self.xtjson.json_params_error('权重总数不能大于10')
                _text = f'调整收款通道三方权重值，通道名称：{self.data_dict.get("tunnel_name")}，调整变化为：'
                datas = ThreePartyPaymentConfigTable.find_many({
                    'tunnel_uuid': self.data_uuid,
                    'statu': True,
                })
                for data in datas:
                    three_party_data = ThreePartyTable.find_one({'uuid': data['three_party_uuid']}) or {}
                    if data['three_party_uuid'] in ccls:
                        weight = ccls.get(data['three_party_uuid'])
                    else:
                        weight = 0
                    ThreePartyPaymentConfigTable.update_one({'_id': data['_id']}, {'$set': {
                        'weight': weight,
                    }})
                    _text += f'{three_party_data.get("name")}={weight}，'
                self.add_SystemLog(_text)
                return self.xtjson.json_result()


# 代收订单列表
class collectionOrderListView(CmsTableViewBase):
    add_url_rules = [['/collectionOrder', 'collectionOrder']]
    per_page = 30
    MCLS = CollectionOrderTable
    title = '代收订单列表'
    permission = CMS_PERMISSION_ALL.collectionOrderList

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
            header = ['订单号', '商户名称', '商户订单号', '国家', '三方名称', '支付模式', '订单金额', '手续费',  '支付金额', '订单时间', '支付状态', '回调状态', '回调时间']
            for h in range(len(header)):
                wa.cell(row=row, column=h+1, value=header[h])

            merchant_data_dict = {}
            tunnel_datas = {}
            three_party_datas = {}
            for data in datas:
                row += 1

                merchant_id = data.get('merchant_id') or ''
                merchant_data = merchant_data_dict.get(merchant_id)
                if not merchant_data:
                    merchant_data = MerchantTable.find_one({'merchant_id': merchant_id}) or {}
                    merchant_data_dict[merchant_id] = merchant_data

                three_party_data = three_party_datas.get(data.get('three_party_uuid'))
                if not three_party_data:
                    three_party_data = ThreePartyTable.find_one({'uuid': data.get('three_party_uuid')}) or {}
                    three_party_datas[data.get('three_party_uuid')] = three_party_data

                tunnel_data = tunnel_datas.get(data.get('tunnel_uuid'))
                if not tunnel_data:
                    tunnel_data = TunnelTable.find_one({'uuid': data.get('tunnel_uuid')}) or {}
                    tunnel_datas[data.get('tunnel_uuid')] = tunnel_data

                wa.cell(row=row, column=1, value=str(data.get('order_id') or ''))
                wa.cell(row=row, column=2, value=str(merchant_data.get('merchant_name') or ''))
                wa.cell(row=row, column=3, value=str(data.get('merchant_order_id') or ''))
                wa.cell(row=row, column=4, value=COUNTRYS.COUNTRY_DICT.get(three_party_data.get('country')).get('name'))
                wa.cell(row=row, column=5, value=three_party_data.get('name'))
                wa.cell(row=row, column=6, value=tunnel_data.get('tunnel_name'))
                wa.cell(row=row, column=7, value=self.format_money(str(data.get('order_amount') or '0')))
                wa.cell(row=row, column=8, value=self.format_money(str(data.get('repay_amount') or '0')))
                wa.cell(row=row, column=9, value=self.format_money(str(data.get('actual_amount') or '0')))
                wa.cell(row=row, column=10, value=data.get('order_time').strftime('%Y-%m-%d %H:%M:%S'))
                if data.get('pay_statu') == PAY_STATUS.ispay:
                    pay_statu = '已支付'
                elif data.get('pay_statu') == PAY_STATUS.pay_failed:
                    pay_statu = '支付失败'
                else:
                    pay_statu = '未支付'
                wa.cell(row=row, column=11, value=pay_statu)
                if data.get('callback_statu') == CallbackState.SUCCESS:
                    call_text = '回调成功'
                elif data.get('callback_statu') == CallbackState.FAILED:
                    call_text = '回调失败'
                else:
                    call_text = '未回调'
                wa.cell(row=row, column=12, value=call_text)
                wa.cell(row=row, column=13, value=data.get('callback_time').strftime('%Y-%m-%d %H:%M:%S') if data.get('callback_statu') == CallbackState.SUCCESS else '')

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
        _dds = paymentOrderProcessTable.find_many({'order_id': self.data_dict.get('order_id')})
        for data in _dds:
            datas.append({
                'time': self.format_time_func(data.get('create_time')),
                'text': data.get('text') or ''
            })
        if self.data_dict.get('pay_statu') == PAY_STATUS.notpay:
            order_time = self.data_dict.get('order_time')
            if order_time + datetime.timedelta(minutes=15) < datetime.datetime.now():
                datas.append({
                    'time': self.format_time_func(order_time + datetime.timedelta(minutes=15)),
                    'text': '超时未支付，取消订单！',
                })
        if self.data_dict.get('note'):
            datas.append({
                'text': self.data_dict.get('note') or '',
            })
        return self.xtjson.json_result(data=datas)

    def get_filter_dict(self):
        dd = {}
        dd['order_time'] = self.get_req_time('order_time')
        callback_time = request.args.get('callback_time')
        if callback_time and callback_time.strip():
            dd.pop('order_time')
            start_time, end_time = self.by_silce(callback_time)
            dd['callback_time'] = {'$gte': start_time, '$lte': end_time}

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
            if selectSearchType == 'tunnel_name':
                tunnel_data = TunnelTable.find_one({'tunnel_name': SearchContent}) or {}
                dd.update({'uuid': tunnel_data.get('uuid')})

        sort_type = request.args.get('sort_type')
        if sort_type and sort_type.strip():
            if len(sort_type.rsplit('_', 1)) == 2:
                filed, vv = sort_type.rsplit('_', 1)
                if vv == '0':
                    self.sort = [[filed, -1]]
                if vv == '1':
                    self.sort = [[filed, 1]]

        sek = ['tunnel_name', 'merchant_name', 'sf_name']
        for k in sek:
            _vv = request.args.get(k)
            if not _vv or not _vv.strip():
                continue
            _vv = _vv.strip()
            if k == 'merchant_name':
                merchant_data = MerchantTable.find_one({'merchant_name': _vv}) or {}
                dd['merchant_id'] = merchant_data.get('merchant_id')
            if k == 'merchant_id':
                merchant_data = MerchantTable.find_one({'merchant_id': _vv}) or {}
                dd['merchant_id'] = merchant_data.get('merchant_id')
            if k == 'sf_name':
                sf_data = ThreePartyTable.find_one({'name': _vv}) or {}
                dd['three_party_uuid'] = sf_data.get('uuid')
            if k == 'tunnel_name':
                tunnel_data = TunnelTable.find_one({'tunnel_name': _vv}) or {}
                dd['tunnel_uuid'] = tunnel_data.get('uuid')

        fields = self.MCLS.fields()
        statu, res = self.search_func(fields)
        if statu:
            dd.update(res[0])

        pay_method = request.args.get('pay_method')
        if pay_method:
            tunel_data = TunnelTable.find_one({'code': pay_method}) or {}
            dd['tunnel_uuid'] = tunel_data.get('uuid')

        return dd

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        merchant_datas = {}
        sf_datas = {}
        tunel_datas = {}
        for da in all_datas:
            merchant_data = merchant_datas.get(da.get('merchant_id'))
            if not merchant_data:
                merchant_data = MerchantTable.find_one({'merchant_id': da.get('merchant_id')})
                merchant_datas[da.get('merchant_id')] = merchant_data
            da['merchant_account'] = merchant_data.get('account')
            sf_data = sf_datas.get(da.get('three_party_uuid'))
            if not sf_data:
                sf_data = ThreePartyTable.find_one({'uuid': da.get('three_party_uuid')})
                sf_data[da.get('three_party_uuid')] = sf_data
            da['sf_name'] = sf_data.get('name')
            cccfff = COUNTRYS.COUNTRY_DICT.get(sf_data.get('country')) or {}
            da['country'] = cccfff.get('name')

            tunnel_data = tunel_datas.get(da.get('tunnel_uuid'))
            if not tunnel_data:
                tunnel_data = TunnelTable.find_one({'uuid': da.get('tunnel_uuid')})
                tunnel_data[da.get('tunnel_uuid')] = tunnel_data
            da['tunnel_name'] = tunnel_data.get('tunnel_name')  or ''

            datas.append(da)
        self.context['all_datas'] = datas

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.paymentTotal):
            if self.action == 'totalData':
                self.add_SystemLog(f'获取数据统计！')
                filter_dict = self.get_filter_dict()
                fields = self.MCLS.fields()
                statu, res = self.search_func(fields)
                if statu:
                    filter_dict.update(res[0])
                print(filter_dict)
                data = Mgr_CollectionTotal2.run_main(filter_dict)
                return self.xtjson.json_result(data=data)
        if self.check_permission(CMS_PERMISSION_ALL.paymentExportData):
            if self.action == 'export_order':
                filter_dict = self.get_filter_dict()
                datas = CollectionOrderTable.find_many(filter_dict, sort=[['order_time', 1]])
                absolute_folter = os.path.join(current_app.root_path, self.project_static_folder)
                FOLDER_name = 's'

                export_folder = os.path.join(absolute_folter, ASSETS_FOLDER, EXPORT_FOLDER, FOLDER_name)
                filename = generate_unique_number() + '.xlsx'
                _out_data_dict = {
                    'filename': filename,
                    'statu': EXPORT_STATU.ongoing,
                    'path': os.path.join(export_folder, filename).replace(absolute_folter, ''),
                    'total': len(datas),
                    'out_count': 0,
                    'note': '代收订单数据导出-' + datetime.datetime.now().strftime('%Y%m%d%H%M%S'),
                    'admin_uuid': self.current_admin_dict.get('uuid'),
                }
                uuid = ExportDataModel.insert_one(_out_data_dict)
                threading.Thread(target=self.exportData, args=(datas, uuid, export_folder, filename)).start()
                self.add_SystemLog(f'导出订单数据！')
                return self.xtjson.json_result(message='数据导出中，请稍后到"导出文件"中查看数据！')

    def post_data_other_way(self):
        # 强制入款
        if self.check_permission(CMS_PERMISSION_ALL.paymentQzrk):
            if self.action == 'forceIsPay':
                note = self.request_data.get('note') or ''
                if not note or not note.strip():
                    return self.xtjson.json_params_error('请输入备注！')

                if self.data_dict.get('pay_statu') == PAY_STATUS.ispay:
                    return self.xtjson.json_params_error('该订单已支付！ 不可重复操作')

                if self.data_dict.get('force_ispay'):
                    return self.xtjson.json_params_error('该订单已处理，不可重复操作！')

                merchant_data = MerchantTable.find_one({'merchant_id': self.data_dict.get('merchant_id')})
                if not merchant_data:
                    return self.xtjson.json_params_error('商户不存在！')

                order_amount = self.data_dict.get('order_amount')
                self.data_from['actual_amount'] = order_amount
                self.data_from['force_ispay'] = True
                self.data_from['pay_statu'] = PAY_STATUS.ispay
                self.data_from['pay_time'] = datetime.datetime.now()
                self.data_from['lose_dealwith_statu'] = True
                self.data_from['lose_dealwith_time'] = datetime.datetime.now()
                self.data_from['callback_statu'] = CallbackState.PROGRESS
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': self.data_from})

                self.add_paymeny_order_process(self.data_dict.get('order_id'),f'强制入款，操作人：{self.current_admin_dict.get("account")}，提交备注：{note}')
                self.add_SystemLog(f'订单强制入款，订单号：{self.data_dict.get("order_id")}')
                text = '【代收订单强制入款】\n'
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
                _res = callback_payOrder(self.data_uuid, is_manual=True)
                if not _res:
                    return self.xtjson.json_params_error('回调失败')
                if CollectionOrderTable.find_one({'pay_statu': PAY_STATUS.ispay, 'callback_statu': CallbackState.SUCCESS, 'uuid': self.data_uuid}):
                    payment_add_amount(order_uuid=self.data_uuid, merchant_data=merchant_data)
                return self.xtjson.json_result()
        # 设置入款（资金不变）
        if self.check_permission(CMS_PERMISSION_ALL.paymentZzrk):
            if self.action == 'order_isPay':
                if self.data_dict.get('callback_statu') == CallbackState.SUCCESS:
                    return self.xtjson.json_params_error('该订单已回调!')

                merchant_data = MerchantTable.find_one({'merchant_id': self.data_dict.get('merchant_id')})
                if not merchant_data:
                    return self.xtjson.json_params_error('商户不存在！')

                if self.data_dict.get('pay_statu') in [PAY_STATUS.notpay, PAY_STATUS.pay_failed]:
                    order_amount = self.data_dict.get('order_amount')
                    self.data_from['actual_amount'] = order_amount
                    self.data_from['pay_statu'] = PAY_STATUS.ispay
                    self.data_from['order_isPay'] = True
                    self.data_from['pay_time'] = datetime.datetime.now()

                self.data_from['lose_dealwith_statu'] = True
                self.data_from['lose_dealwith_time'] = datetime.datetime.now()
                self.data_from['callback_statu'] = CallbackState.SUCCESS
                self.data_from['callback_time'] = datetime.datetime.now()
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': self.data_from})

                self.add_paymeny_order_process(self.data_dict.get('order_id'),f'设置入款，操作人：{self.current_admin_dict.get("account")}')
                self.add_SystemLog(f'设置入款, 订单号{self.data_dict.get("order_id")}')
                return self.xtjson.json_result()
        # 回调订单
        if self.check_permission(CMS_PERMISSION_ALL.paymentOrderCallback):
            if self.action == 'callbackOrder':
                order_amount = self.data_dict.get('order_amount') or 0
                actual_amount = self.data_dict.get('actual_amount') or 0
                if actual_amount and order_amount != actual_amount:
                    return self.xtjson.json_params_error('实际支付金额与订单金额不一致，禁止回调！')

                merchant_data = MerchantTable.find_one({'merchant_id': self.data_dict.get('merchant_id')})
                if not merchant_data:
                    return self.xtjson.json_params_error('商户不存在！')

                if self.data_dict.get('callback_statu') == CallbackState.SUCCESS:
                    return self.xtjson.json_params_error('该订单已回调')

                self.add_SystemLog(f'手动回调订单，订单号：{self.data_dict.get("order_id")}')
                if not callback_payOrder(self.data_uuid, is_manual=True):
                    return self.xtjson.json_params_error('回调失败！')
                if CollectionOrderTable.find_one({'pay_statu': PAY_STATUS.ispay, 'callback_statu': CallbackState.SUCCESS, 'uuid': self.data_uuid}):
                    payment_add_amount(order_uuid=self.data_uuid, merchant_data=merchant_data)
                if self.data_dict.get('is_lose') and not self.data_dict.get('lose_dealwith_time'):
                    self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {
                        'lose_dealwith_statu': True,
                        'lose_dealwith_time': datetime.datetime.now(),
                    }})
                return self.xtjson.json_result()
        # 更细备注
        if self.check_permission(CMS_PERMISSION_ALL.paymentUpdateNote):
            if self.action == 'updateNote':
                note = self.request_data.get('note') or ''
                if not note:
                    return self.xtjson.json_params_error('请收入备注内容!')
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {'note': note.strip()}})
                self.add_SystemLog(f'更新备注,订单号：{self.data_dict.get("order_id")}')
                return self.xtjson.json_result()
        # 订单查询
        if self.check_permission(CMS_PERMISSION_ALL.paymentQueryOrder):
            if self.action == 'queryOrder':
                if self.data_dict.get('pay_statu') == PAY_STATUS.ispay:
                    return self.xtjson.json_params_error('当前订单已支付！请勿重复查询！')

                three_party_data = ThreePartyTable.find_one({'uuid': self.data_dict.get('three_party_uuid')})
                pay_channel_cls = PayModuleCls.module_cls.get(three_party_data.get('module_code'))
                _channel_d = {
                    "mch_id": three_party_data.get("mch_id", ""),
                    "secret_key": three_party_data.get("mch_secretkey", ""),
                    "public_key": three_party_data.get("public_key", ""),
                    "country": three_party_data.get("country", ""),
                    "mch_account": three_party_data.get("mch_account", ""),
                }
                _res = pay_channel_cls(_channel_d).payment_order_query(self.data_dict.get('order_id'))
                if not _res.get('status'):
                    return self.xtjson.json_params_error(_res.get('msg'))

                orderInfo = _res.get('pay_info') or {}
                if not orderInfo:
                    return self.xtjson.json_params_error('查询失败！')
                if orderInfo.get('order_id') != self.data_dict.get('order_id'):
                    return self.xtjson.json_params_error('查询返回信息不符合!')

                is_callback = True
                _update_data = {
                    'channel_callback_amount': orderInfo.get('amount') or 0,
                    'channel_callback_time': datetime.datetime.now(),
                    'channel_order_id': orderInfo.get('channel_order_id') or '',
                    'is_manual_check': True,
                }
                if orderInfo.get('pay_statu') == 1:
                    _update_data['pay_statu'] = PAY_STATUS.ispay
                    _update_data['pay_time'] = datetime.datetime.now()
                    _update_data['actual_amount'] = orderInfo.get('amount')
                else:
                    is_callback =False
                if orderInfo.get('amount') != self.data_dict.get('order_amount'):
                    _update_data['is_lose'] = True
                    _update_data['lose_reason'] = "回调支付金额与订单金额不一致"
                    is_callback = False
                if is_callback:
                    CollectionOrderTable.update_one({'_id': self.data_dict.get('_id')}, {'$set': _update_data})
                    _res = callback_payOrder(self.data_dict.get('uuid'), is_manual=True)
                    if not _res:
                        return self.xtjson.json_params_error('回调失败！')
                    if CollectionOrderTable.find_one({'pay_statu': True, 'callback_statu': CallbackState.SUCCESS, 'uuid': self.data_dict.get('uuid')}):
                        payment_add_amount(order_uuid=self.data_dict.get('uuid'))
                return self.xtjson.json_result(message='查询成功！')
        # 订单流程
        if self.check_permission(CMS_PERMISSION_ALL.paymentOrderProcess):
            if self.action == 'orderProcess':
                return self.orderProcess()


# 掉单列表
class LoseOrderListView(CmsTableViewBase):
    add_url_rules = [['/loseOrderList', 'loseOrderList']]
    per_page = 30
    MCLS = CollectionOrderTable
    title = '掉单列表'
    permission = CMS_PERMISSION_ALL.loseOrderManage

    def get_filter_dict(self):
        fff = {
            'is_lose': True,
            'order_time': self.get_req_time('order_time')
        }
        lose_dealwith_time = request.args.get('lose_dealwith_time')
        if lose_dealwith_time and lose_dealwith_time.strip():
            fff.pop('order_time')
            start_time, end_time = self.by_silce(lose_dealwith_time)
            fff['lose_dealwith_time'] = {'$gte': start_time, '$lte': end_time}

        SearchContent = request.args.get('SearchContent') or ''
        selectSearchType = request.args.get('selectSearchType') or ''
        SearchContent = SearchContent.strip()
        selectSearchType = selectSearchType.strip()
        if selectSearchType.strip() and SearchContent.strip():
            if selectSearchType == 'merchant_id':
                fff.update({'merchant_id': SearchContent})
            if selectSearchType == 'merchant_name':
                merchant_data = MerchantTable.find_one({'merchant_name': SearchContent}) or {}
                fff.update({'merchant_id': merchant_data.get('merchant_id') or ''})
            if selectSearchType == 'order_id':
                fff.update({'order_id': SearchContent})
            if selectSearchType == 'channel_order_id':
                fff.update({'channel_order_id': SearchContent})
            if selectSearchType == 'merchant_order_id':
                fff.update({'merchant_order_id': SearchContent})

        return fff

    def xs_func(self, order_time):
        xs = datetime.datetime.now() + datetime.timedelta(minutes=15)
        if order_time <= xs:
            return True
        return

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        merchant_datas = {}
        tunnel_datas = {}
        sf_datas = {}
        for data in all_datas:
            kk = [
                'order_id', 'channel_order_id', 'merchant_id', 'merchant_order_id', 'repay_amount', 'order_amount', 'actual_amount', 'lose_reason',
                'lose_dealwith_statu', 'lose_note', 'lose_dealwith_time', 'order_time', 'uuid', 'three_party_uuid', '', '', ''
            ]
            _data = {}
            for k,v in data.items():
                if k in kk:
                    _data[k]=v

            merchant_data = merchant_datas.get(_data.get('merchant_id'))
            if not merchant_data:
                merchant_data = MerchantTable.find_one({'merchant_id': _data.get('merchant_id')})
                merchant_datas[_data.get('merchant_id')] = merchant_data
            _data['merchant_name'] = merchant_data.get('merchant_name')
            _data['merchant_account'] = merchant_data.get('account')

            tunnel_data = tunnel_datas.get(data.get('tunnel_uuid'))
            if not tunnel_data:
                tunnel_data = TunnelTable.find_one({'uuid': data.get('tunnel_uuid')}) or {}
                merchant_datas[_data.get('tunnel_uuid')] = tunnel_data
                _data['tunnel_name'] = tunnel_data.get('tunnel_name')

            sf_data = sf_datas.get(_data.get('three_party_uuid'))
            if not sf_data:
                sf_data = ThreePartyTable.find_one({'uuid': _data.get('three_party_uuid')})
                sf_data[_data.get('three_party_uuid')] = sf_data
            _data['sf_name'] = sf_data.get('name')
            _data['country'] = COUNTRYS.COUNTRY_DICT.get(sf_data.get('country')).get('name')

            datas.append(_data)
        self.context['all_datas'] = datas

    def post_other_way(self):
        # 批量回调
        if self.check_permission(CMS_PERMISSION_ALL.loseOrderCallbackOrder):
            if self.action == 'batchCallbackOrder':
                select_uuids = self.request_data.get('select_uuids') or []
                if not select_uuids:
                    return self.xtjson.json_params_error('请选择数据！')
                _datas = []
                for uuid in select_uuids:
                    _data = self.MCLS.find_one({'uuid': uuid}) or {}
                    if not _data:
                        continue
                    if _data.get('lose_dealwith_statu') or not _data.get('lose_reason') or _data.get('callback_statu') == CallbackState.SUCCESS:
                        continue
                    _datas.append(_data)
                for order_data in _datas:
                    order_amount = order_data.get('order_amount') or 0
                    actual_amount = order_data.get('actual_amount') or 0
                    if actual_amount and order_amount != actual_amount:
                        continue

                    merchant_data = MerchantTable.find_one({'merchant_id': order_data.get('merchant_id')})
                    if not merchant_data:
                        continue

                    if order_data.get('callback_statu') == CallbackState.SUCCESS:
                        continue

                    self.add_SystemLog(f'掉单列表，批量回调订单，订单号：{order_data.get("order_id")}')
                    if callback_payOrder(order_data.get('uuid'), is_manual=True):
                        if order_data.get('is_lose') and not order_data.get('lose_dealwith_time'):
                            self.MCLS.update_one({'uuid': order_data.get('uuid')}, {'$set': {
                                'lose_dealwith_statu': True,
                                'lose_dealwith_time': datetime.datetime.now(),
                            }})
                    if CollectionOrderTable.find_one({'pay_statu': PAY_STATUS.ispay, 'callback_statu': CallbackState.SUCCESS, 'uuid': order_data.get('uuid')}):
                        payment_add_amount(order_uuid=order_data.get('uuid'), merchant_data=merchant_data)
                return self.xtjson.json_result()

    def post_data_other_way(self):
        # 更新备注
        if self.check_permission(CMS_PERMISSION_ALL.loseOrderUpdateNote):
            if self.action == 'updateNote':
                lose_note = self.request_data.get('lose_note') or ''
                if not lose_note:
                    return self.xtjson.json_params_error('请收入备注内容!')
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {'lose_note': lose_note.strip()}})
                self.add_SystemLog(f'更新备注,订单号：{self.data_dict.get("order_id")}')
                return self.xtjson.json_result()
        # 更新处理状态
        if self.check_permission(CMS_PERMISSION_ALL.loseOrderClzt):
            if self.action == 'update_dealwith_statu':
                if self.data_dict.get('lose_dealwith_statu'):
                    return self.xtjson.json_params_error('当前订单已处理！')

                self.data_from['lose_dealwith_statu'] = True
                self.data_from['lose_dealwith_time'] = datetime.datetime.now()
                self.MCLS.update_one({'_id': self.data_dict['_id']}, {'$set': self.data_from})
                self.add_SystemLog(f'更新掉单处理状态！订单号：{self.data_dict.get("order_id")}')
                self.add_paymeny_order_process(self.data_dict.get('order_id'),f'处理掉单，操作人：{self.current_admin_dict.get("account")}')
                return self.xtjson.json_result()
        # 回调订单
        if self.check_permission(CMS_PERMISSION_ALL.loseOrderCallbackOrder):
            if self.action == 'callbackOrder':
                order_amount = self.data_dict.get('order_amount') or 0
                actual_amount = self.data_dict.get('actual_amount') or 0
                if actual_amount and order_amount != actual_amount:
                    return self.xtjson.json_params_error('实际支付金额与订单金额不一致，禁止回调！')

                merchant_data = MerchantTable.find_one({'merchant_id': self.data_dict.get('merchant_id')})
                if not merchant_data:
                    return self.xtjson.json_params_error('商户不存在！')

                if self.data_dict.get('callback_statu') == CallbackState.SUCCESS:
                    return self.xtjson.json_params_error('该订单已回调')

                self.add_SystemLog(f'掉单列表，回调订单，订单号：{self.data_dict.get("order_id")}')
                if not callback_payOrder(self.data_uuid, is_manual=True):
                    return self.xtjson.json_params_error('回调失败！')
                if CollectionOrderTable.find_one({'pay_statu': PAY_STATUS.ispay, 'callback_statu': CallbackState.SUCCESS, 'uuid': self.data_uuid}):
                    payment_add_amount(order_uuid=self.data_uuid, merchant_data=merchant_data)
                if self.data_dict.get('is_lose') and not self.data_dict.get('lose_dealwith_time'):
                    self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {
                        'lose_dealwith_statu': True,
                        'lose_dealwith_time': datetime.datetime.now(),
                    }})
                return self.xtjson.json_result()
        # 强制入款
        # if self.check_permission(CMS_PERMISSION_ALL.loseOrderForceIsPay):
        #     if self.action == 'forceIsPay':
        #         if self.data_dict.get('pay_statu') == PAY_STATUS.ispay:
        #             return self.xtjson.json_params_error('该订单已支付！ 不可重复操作')
        #
        #         if self.data_dict.get('force_ispay'):
        #             return self.xtjson.json_params_error('该订单已处理，不可重复操作！')
        #
        #         merchant_data = MerchantTable.find_one({'merchant_id': self.data_dict.get('merchant_id')})
        #         if not merchant_data:
        #             return self.xtjson.json_params_error('商户不存在！')
        #
        #         order_amount = self.data_dict.get('order_amount')
        #         self.data_from['actual_amount'] = order_amount
        #         self.data_from['force_ispay'] = True
        #         self.data_from['pay_statu'] = PAY_STATUS.ispay
        #         self.data_from['pay_time'] = datetime.datetime.now()
        #         self.data_from['lose_dealwith_statu'] = True
        #         self.data_from['lose_dealwith_time'] = datetime.datetime.now()
        #         self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': self.data_from})
        #
        #         self.add_paymeny_order_process(self.data_dict.get('order_id'),f'强制入款，操作人：{self.current_admin_dict.get("account")}')
        #         self.add_SystemLog(f'掉单页面，订单强制入款，订单号：{self.data_dict.get("order_id")}')
        #         _res = callback_payOrder(self.data_uuid, is_manual=True)
        #         if not _res:
        #             return self.xtjson.json_params_error('回调失败')
        #         if CollectionOrderTable.find_one({'pay_statu': PAY_STATUS.ispay, 'callback_statu': CallbackState.SUCCESS, 'uuid': self.data_uuid}):
        #             payment_add_amount(order_uuid=self.data_uuid, merchant_data=merchant_data)
        #         return self.xtjson.json_result()


# 回调记录
class PayCallbackLogView(CmsTableViewBase):
    add_url_rules = [['/payment/callbackLog', 'payment_callbackLog']]
    per_page = 30
    MCLS = PayCallbackLogTable
    title = '回调记录'
    permission = CMS_PERMISSION_ALL.payCallbackLog

    def get_filter_dict(self):
        fff = {}
        fff.update({'create_time': self.get_req_time('create_time')})
        statu = request.args.get('statu')
        if statu:
            if statu == 'failed':
                fff['statu'] = False
            if statu == 'success':
                fff['statu'] = True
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
            da['merchant_account'] = merchant_data.get('account')

            order_uuid = da.get('order_uuid')
            order_data = da.get(order_uuid)
            if not order_data:
                order_data = CollectionOrderTable.find_one({'uuid': order_uuid})
            da['order_id'] = order_data.get('order_id')
            da['merchant_order_id'] = order_data.get('merchant_order_id')
            datas.append(da)
        self.context['all_datas'] = datas


