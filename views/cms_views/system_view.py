import datetime, re, os
from .cms_base import CmsTableViewBase, CmsFormViewBase
from flask import request, render_template, current_app
from common_utils.utils_funcs import PagingCLS, getDayDateSilce
from constants import CMS_PERMISSION_ALL, OPERATION_LOG_TYPES, reviewStatus
from models.cms_user import CmsUserTable
from models.site_table import SiteConfigTable, ApiRequestLogTable, ExportDataModel, SystemLogTable, TelegramSendMessageTable, mgrBrowserTables
from models.api_table import TestDataTable


# 操作日志
class SystemLogListView(CmsTableViewBase):
    add_url_rules = [['/systemLog', 'systemLog']]
    per_page = 30
    MCLS = SystemLogTable
    title = '操作日志'
    permission = CMS_PERMISSION_ALL.systemLogMange

    def get_filter_dict(self):
        fff = {
            'create_time': self.get_req_time('create_time')
        }
        note = request.args.get('note') or ''
        if not note or not note.strip():
            fff['note'] = {'$ne': OPERATION_LOG_TYPES.name_dict.get(OPERATION_LOG_TYPES.ACCESS)}

        operator_name = request.args.get('operator_name')
        if operator_name and operator_name.strip():
            cuuid = CmsUserTable.find_one({'$or': [{'username': operator_name.strip()}, {'account': operator_name.strip()}]}) or {}
            fff['user_uuid'] = cuuid.get("uuid")
        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        _datas = []
        for d in all_datas:
            if '_id' in d:
                d['_id'] = str(d['_id'])
            udata = CmsUserTable.find_one({'uuid': d.get('user_uuid')}) or {}
            d['operator_name'] = udata.get('account')
            _datas.append(d)
        self.context['all_datas'] = _datas


# 系统设置
class SettingView(CmsFormViewBase):
    add_url_rules = [['/setting', 'setting_view']]
    title = '系统设置'
    MCLS = SiteConfigTable
    permission = CMS_PERMISSION_ALL.systemConfig

    def getConfig(self):
        _data = self.MCLS.find_one({'project_name': current_app.config.get('PROJECT_NAME')}) or {}
        site_data = {
            'uuid': _data.get('uuid'),
            'payout_timeout_callbank': _data.get('payout_timeout_callbank') or False,
            'payment_timeout_callbank': _data.get('payment_timeout_callbank') or False,
            'login_google_verify_statu': _data.get('login_google_verify_statu') or False,
        }
        ks = [
            'merchant_session_validity',
            'cms_session_validity', 'cms_login_ip_whitelist',
            'site_name', 'site_logo', 'merchant_session_validity', 'cms_session_validity',
            'mch_domain', 'api_domain'
        ]
        for k in ks:
            site_data[k] = _data.get(k) or ''

        return site_data

    def check_domain(self, url):
        pattern = r'^(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$'
        if re.match(pattern, url):
            return True
        return False

    def post_other_way(self):
        if self.action == 'getSystemConfig':
            site_data = self.getConfig()
            return self.xtjson.json_result(data=site_data)

    def post_data_other_way(self):
        if self.action == 'updateSystemConfig':
            site_data = self.getConfig()

            cms_login_ip_whitelist = self.request_data.get('cms_login_ip_whitelist') or ''
            login_google_verify_statu = self.request_data.get('login_google_verify_statu')
            payout_timeout_callbank = self.request_data.get('payout_timeout_callbank') or False
            payment_timeout_callbank = self.request_data.get('payment_timeout_callbank') or False
            if payout_timeout_callbank:
                payout_timeout_callbank = True
            if payment_timeout_callbank:
                payment_timeout_callbank = True

            merchant_session_validity = self.request_data.get('merchant_session_validity')
            cms_session_validity = self.request_data.get('cms_session_validity')

            mch_domain = self.request_data.get('mch_domain') or ''
            api_domain = self.request_data.get('api_domain') or ''

            if not merchant_session_validity:
                merchant_session_validity = 0
            else:
                try:
                    merchant_session_validity = int(merchant_session_validity)
                except:
                    return self.xtjson.json_params_error('merchant_session_validity: 参数错误！')
            if not cms_session_validity:
                cms_session_validity = 0
            else:
                try:
                    cms_session_validity = int(cms_session_validity)
                except:
                    return self.xtjson.json_params_error('bank_collect_api_sleep: 参数错误！')
            self.data_from['login_google_verify_statu'] = login_google_verify_statu
            self.data_from['cms_login_ip_whitelist'] = cms_login_ip_whitelist
            self.data_from['merchant_session_validity'] = merchant_session_validity
            self.data_from['cms_session_validity'] = cms_session_validity
            self.data_from['mch_domain'] = mch_domain
            self.data_from['api_domain'] = api_domain
            self.data_from['payout_timeout_callbank'] = payout_timeout_callbank
            self.data_from['payment_timeout_callbank'] = payment_timeout_callbank
            self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': self.data_from})
            update_text_ls = []
            if site_data.get('cms_login_ip_whitelist') != cms_login_ip_whitelist:
                low_cms_login_ip_whitelist = site_data.get('cms_login_ip_whitelist')
                new_ls = []
                for ipp in cms_login_ip_whitelist.strip().split('\n'):
                    if ipp not in low_cms_login_ip_whitelist:
                        new_ls.append(ipp)
                new_ip_str = "\n".join(new_ls)
                update_text_ls.append(f'更新系统配置：管理端登录IP白名单，原：\n{low_cms_login_ip_whitelist}\n新：\n{cms_login_ip_whitelist.strip()}\n新增：\n{new_ip_str}')

                text = '🚫🚫【管理端登录IP白名单调整】🚫🚫\n'
                text += f"操作人: {self.current_admin_dict.get('account')}\n"
                text += f"操作IP: {self.getIp()}\n"
                text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                text = f'原：\n{low_cms_login_ip_whitelist}\n新：\n{cms_login_ip_whitelist.strip()}\n新增：\n{new_ip_str}'

                _ddl = {
                    'sned_state': False,
                    'option_user_account': self.current_admin_dict.get('account'),
                    'option_user_uuid': self.current_admin_dict.get('uuid'),
                    'ip': self.getIp(),
                    'text': text,
                    'send_monitor_group': True,
                }
                TelegramSendMessageTable.insert_one(_ddl)

            if site_data.get('login_google_verify_statu') != login_google_verify_statu:
                if login_google_verify_statu:
                    update_text_ls.append(f'更新系统配置：管理端登录google验证状态，最新：开启')
                else:
                    update_text_ls.append(f'更新系统配置：管理端登录google验证状态，最新：关闭')
            if site_data.get('merchant_session_validity') != merchant_session_validity:
                update_text_ls.append(f'更新系统配置：商户端登陆SESSION有效期/小时，最新：{merchant_session_validity}')
            if site_data.get('cms_session_validity') != cms_session_validity:
                update_text_ls.append(f'更新系统配置：运营端登陆SESSION有效期/小时，最新：{merchant_session_validity}')
            if site_data.get('mch_domain') != mch_domain:
                update_text_ls.append(f'更新系统配置：商户端域名，最新：{mch_domain}')
            if site_data.get('api_domain') != api_domain:
                update_text_ls.append(f'更新系统配置：接口域名，最新：{api_domain}')
            if site_data.get('payout_timeout_callbank') != payout_timeout_callbank:
                if payout_timeout_callbank:
                    update_text_ls.append(f'更新系统配置：代付超时自动回调，最新：开启')
                else:
                    update_text_ls.append(f'更新系统配置：代付超时自动回调，最新：关闭')
            if site_data.get('payment_timeout_callbank') != payment_timeout_callbank:
                if payment_timeout_callbank:
                    update_text_ls.append(f'更新系统配置：代收超时自动回调，最新：开启')
                else:
                    update_text_ls.append(f'更新系统配置：代收超时自动回调，最新：关闭')

            for text in update_text_ls:
                self.add_SystemLog(text)
            self.add_SystemLog(f'更新系统配置！内容：{self.data_from}')
            return self.xtjson.json_result()


# API日志
class ApiLogView(CmsTableViewBase):
    title = 'API日志'
    MCLS = ApiRequestLogTable
    add_url_rules = [['/apiLog', 'ApiLogView']]
    template = 'cms/system/apiLog.html'
    per_page = 50
    sort = [['create_time', -1]]
    permission = CMS_PERMISSION_ALL.apiLogManage

    def get_reqorder(self):
        create_time = request.args.get('create_time')
        if create_time and create_time.strip():
            start_time, end_time = PagingCLS.by_silce(create_time)
        else:
            start_time, end_time = getDayDateSilce()
            order_time = start_time.strftime('%Y-%m-%d %H:%M:%S') + '|' + end_time.strftime('%Y-%m-%d %H:%M:%S')
        return create_time, start_time, end_time

    def get_filter_dict(self):
        fff = {}
        create_time = request.args.get('create_time')
        if not create_time:
            _r, _t = self.get_day_range()
            fff.update({
                'create_time': _r
            })
            self.search_dict['create_time'] = _t
        return fff


# 系统导出文件
class ExportFilesView(CmsTableViewBase):
    title = '导出文件'
    MCLS = ExportDataModel
    add_url_rules = [['/exportFiles', 'ExportFilesView']]
    template = 'cms/system/exportFile.html'
    per_page = 20
    sort = [['create_time', -1]]
    permission = CMS_PERMISSION_ALL.ExportFilesManage

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas') or []
        _datas = []
        udatas = {}
        for d in all_datas:
            admin_uuid = d.get('admin_uuid') or ''
            if not admin_uuid:
                d['cdata'] = {}
                _datas.append(d)
                continue
            cdata = udatas.get(admin_uuid) or {}
            if not cdata:
                cdata = CmsUserTable.find_one({'uuid': admin_uuid}) or {}
            d['admin_name'] = cdata.get('account')
            udatas[admin_uuid] = cdata
            _datas.append(d)

    def post_other_way(self):
        if self.action == 'del_all':
            if not self.is_superdamin:
                return self.xtjson.json_params_error()
            self.add_SystemLog(f'删除所有导出文件！', method='POST')
            self.MCLS.delete_many({})
            return self.xtjson.json_result()
        if self.action == 'batchDel':
            if self.is_superdamin:
                return self.xtjson.json_params_error()
            create_time = request.args.get('create_time')
            filename = request.args.get('filename')
            if create_time and create_time.strip():
                start_time, end_time = PagingCLS.by_silce(create_time)
            else:
                crrdate = datetime.datetime.now()
                start_time, end_time = datetime.datetime(crrdate.year, crrdate.month, crrdate.day, 0, 0,0), datetime.datetime(crrdate.year, crrdate.month, crrdate.day,23, 59, 59)
            fff = {}
            if create_time:
                fff['create_time'] = {'$gte': start_time, '$lte': end_time}
            if filename:
                fff['filename'] = filename.strip()
            if not fff:
                return self.xtjson.json_params_error('请先进行筛选')

            datas = self.MCLS.find_many(fff) or []
            for data in datas:
                filePath = current_app.static_folder + '/' + current_app.config.get('PROJECT_NAME') + data.get('path')
                if os.path.exists(filePath):
                    os.remove(filePath)
                self.MCLS.delete_one({'uuid': data.get('uuid')})
            self.add_SystemLog(f'批量删除导出文件！', method='POST')
            return self.xtjson.json_result()

    def post_data_other_way(self):
        if self.action == 'del':
            filePath = current_app.static_folder + '/' + current_app.config.get('PROJECT_NAME') + self.data_dict.get('path')
            if os.path.exists(filePath):
                os.remove(filePath)
            self.MCLS.delete_one({'uuid': self.data_uuid})
            self.add_SystemLog(f'删除导出文件！', method='POST')
            return self.xtjson.json_result(message='数据删除成功！')


# IDN回调测试
class ICNCallbackTestView(CmsTableViewBase):
    add_url_rules = [['/IDN/callback/test', 'ICNCallbackTestView']]
    MCLS = TestDataTable


# 浏览器审核
class mgrBrowserListView(CmsTableViewBase):
    title = '浏览器审核'
    MCLS = mgrBrowserTables
    add_url_rules = [['/mgrBrowser', 'mgrBrowserListView']]
    per_page = 20
    sort = [['create_time', -1]]
    permission = CMS_PERMISSION_ALL.mgrBrowserList

    def is_valid_code(self, code: str) -> bool:
        return bool(re.fullmatch(r'[A-Za-z0-9]{6}', code))

    def post_data_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.mgrBrowserListEdit):
            if self.action == 'update_data':
                review_statu = self.request_data.get('review_statu')
                verification_code = self.request_data.get('verification_code')
                if not review_statu or not verification_code:
                    return self.xtjson.json_params_error('缺少数据！')
                if review_statu not in reviewStatus.name_arr:
                    return self.xtjson.json_params_error('审核状态错误！')
                if not self.is_valid_code(verification_code):
                    return self.xtjson.json_params_error('验证码输入错误！')
                self.data_from.update({
                    'review_statu': review_statu,
                    'verification_code': verification_code,
                })
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': self.data_from})
                self.add_SystemLog(f'更新浏览器审核数据！更新数据uuid:{self.data_uuid},更新内容：{self.data_from}')
                return self.xtjson.json_result()


