# -*- coding: utf-8 -*-
import os, re, datetime
from openpyxl import Workbook, load_workbook
from flask import views, request, session, abort, current_app, render_template, redirect, url_for
from . import bp
from common_utils import xtjson
from constants import MERCHANT_USER_SESSION_KEY, EXPORT_STATU
from common_utils.utils_funcs import PagingCLS, get_ip, getDayDateSilce
from models.site_table import SiteConfigTable
from models.mer_table import MerchantTable, MerchantLogTable, merExportDataModel, MerchantSubTable, MerchantRoleTable
from modules.view_helpres.mch_func import mch_risk_control, clear_mch_user_token, get_jwt_mch_user_data



@bp.before_request
def site_merchant_before_request():
    res = mch_risk_control()
    if res:
        return res



class ViewBase(views.MethodView):
    title = ''
    template = ''
    xtjson = xtjson
    MCLS = None
    add_url_rules = [[]]
    permission = ''

    def __init_data(self):
        self.jwt_data = get_jwt_mch_user_data() or {}
        self.user_uuid = self.jwt_data.get('user_id') or ''
        if not self.user_uuid:
            return self.xtjson.json_unauth_error('异常登录！'), 401
        self.current_mch_account = True
        self.current_user_dict = MerchantTable.find_one({'uuid': self.user_uuid}) or {}
        self.mch_dict = MerchantTable.find_one({'uuid': self.user_uuid}) or {}
        self.role_data = {}
        if not self.current_user_dict:
            self.current_mch_account = False
            self.current_user_dict = MerchantSubTable.find_one({'uuid': self.user_uuid}) or {}
            self.role_data = MerchantRoleTable.find_one({'role_code': self.current_user_dict.get('role_code')}) or {}
            self.mch_dict = MerchantTable.find_one({'uuid': self.current_user_dict.get('merchant_uuid')}) or {}
            self.current_user_dict['mch_data'] = self.mch_dict
            self.current_user_dict['role_data'] = self.role_data
            self.current_user_dict['merchant_id'] = self.mch_dict.get('merchant_id')

        if self.current_mch_account:
            self.mch_uuid = self.current_user_dict.get('uuid')
        else:
            self.mch_uuid = self.current_user_dict.get('merchant_uuid')

        _res = self.check_login()
        if _res:
            return _res
        self.data_from = {}
        self.filter_dict = {}
        self.context = {}
        self.search_dict = {}
        self.project_name = current_app.config.get('PROJECT_NAME')
        self.project_static_folder = os.path.join(current_app.static_folder, self.project_name)
        self.context['project_name'] = self.project_name
        self.project_other_config = current_app.config.get('PROJ_OTHER_CONFIG')

    def format_time_func(self, data, formatStr=None):
        try:
            if not isinstance(data, datetime.datetime):
                return data
            if not formatStr:
                return data.strftime('%Y-%m-%d %H:%M:%S')
            return data.strftime(formatStr)
        except:
            return data

    def format_money(self, data):
        try:
            if '.' in str(data):
                return format(round(float(data), 2), ",")
            return format(int(data), ",")
        except:
            return data

    def check_login(self):
        if not self.current_user_dict.get('statu'):
            clear_mch_user_token(self.user_uuid)
            return self.xtjson.json_unauth_error('1002')

        current_login_time = self.current_user_dict.get('current_login_time')
        site_config = SiteConfigTable.find_one({})
        merchant_session_validity = site_config.get('merchant_session_validity') or 12
        if merchant_session_validity:
            try:
                merchant_session_validity = int(merchant_session_validity)
            except:
                merchant_session_validity = 12
        if current_login_time and isinstance(current_login_time, datetime.datetime) and current_login_time + datetime.timedelta(hours=merchant_session_validity) < datetime.datetime.now():
            clear_mch_user_token(iid=self.current_user_dict.get('_id'))
            return self.xtjson.json_unauth_error()

        __session_token = self.jwt_data.get('SESSION_VERSION') or ''
        crr_session_token = self.current_user_dict.get('session_token') or ''
        if not __session_token or not crr_session_token or __session_token != crr_session_token:
            clear_mch_user_token(iid=self.current_user_dict.get('_id'))
            return self.xtjson.json_unauth_error()

        login_ip_whitelist = self.mch_dict.get('login_ip_whitelist') or ''
        if login_ip_whitelist and login_ip_whitelist.strip() and login_ip_whitelist.strip() != '0':
            crr_ip = get_ip()
            _ip_statu = False
            for _ip in crr_ip.split(','):
                if _ip in login_ip_whitelist:
                    _ip_statu = True
            if not _ip_statu:
                clear_mch_user_token(iid=self.current_user_dict.get('_id'))
                return self.xtjson.json_unauth_error()

        if self.permission:
            _res = self.check_permission(self.permission)
            if not _res:
                return self.xtjson.json_params_error('无操作权限！')

    def check_permission(self, code):
        if not self.current_user_dict or not code:
            return False
        if self.current_mch_account:
            return True
        permissions = self.current_user_dict.get('role_data').get('permissions') or []
        if code in permissions:
            return True
        return False

    def by_silce(self,startendstr):
        if startendstr and '|' not in startendstr:
            raise ValueError(u'区间搜索必须以“|”分割')
        start_str, end_str = startendstr.split("|")
        if start_str.isdigit() or end_str.isdigit():
            if start_str and end_str:
                return int(start_str),int(end_str)
            if start_str and not end_str:
                return int(start_str),None
            return None,int(end_str)
        else:
            if start_str:
                try:
                    start_time = datetime.datetime.strptime(start_str, '%Y-%m-%d %H:%M:%S')
                except:
                    try:
                        start_time = datetime.datetime.strptime(start_str, '%Y-%m-%d')
                    except Exception as e:
                        raise ValueError(u'起始时间转换出错: %s' % str(e))
            else:
                start_time = None
            if end_str:
                try:
                    end_time = datetime.datetime.strptime(end_str, '%Y-%m-%d %H:%M:%S')
                except:
                    try:
                        end_time = datetime.datetime.strptime(end_str, '%Y-%m-%d')
                        # timedelay = datetime.timedelta(days=1)
                        # end_time += timedelay
                        end_time = datetime.datetime.combine(end_time, datetime.datetime.max.time())
                    except Exception as e:
                        raise ValueError(u'结束时间转换出错: %s' % str(e))
            else:
                end_time = None
            if end_time.strftime('%H%M%S') == '235959':
                _today = end_time.date()
                end_time = datetime.datetime.combine(_today, datetime.datetime.max.time())
            return start_time, end_time

    def search_func(self, FIELDS):
        """get数据搜索处理"""
        s_filter_dict, s_context_res = {}, {}
        if hasattr(self.MCLS, 'field_search'):
            field_search = getattr(self.MCLS, 'field_search')()
            for db_field in field_search:
                col_value = request.args.get(db_field)
                if col_value is None:
                    continue
                s_context_res[db_field] = col_value
                if col_value and col_value.strip():
                    col_value = col_value.strip()

                    if db_field == 'create_time':
                        start_time, end_time = self.by_silce(col_value)
                        s_filter_dict[db_field] = {'$gte': start_time, '$lte': end_time}
                        continue

                    field_cls = FIELDS.get(db_field)
                    if not field_cls:
                        return  False, '%s: 无处理属性!' % db_field
                    if field_cls.field_type == 'UUIDField':
                        s_filter_dict[db_field] = col_value
                    elif field_cls.field_type == 'IDField':
                        s_filter_dict[db_field] = int(col_value)
                    else:
                        statu, res = field_cls.search_validate(col_value)
                        if not statu:
                            return False, res
                        s_filter_dict[db_field] = res
                        
        return True, [s_filter_dict, s_context_res]

    def get_req_time(self, key):
        _vv = request.args.get(key)
        if _vv and _vv.strip():
            start_time, end_time = PagingCLS.by_silce(_vv)
            if start_time == end_time:
                _today = end_time.date()
                end_time = datetime.datetime.combine(_today, datetime.datetime.max.time())
            if end_time.strftime('%H%M%S') == '235959':
                _today = end_time.date()
                end_time = datetime.datetime.combine(_today, datetime.datetime.max.time())
        else:
            start_time, end_time = getDayDateSilce()
        return {'$gte': start_time, '$lte': end_time}

    # 获取时间区间
    def search_date_silce(self, filed):
        _vv = request.args.get(filed)
        if _vv and _vv.strip():
            start_time, end_time = self.by_silce(_vv)
        else:
            start_time, end_time = getDayDateSilce()
            _vv = start_time.strftime('%Y-%m-%d %H:%M:%S') + '|' + end_time.strftime('%Y-%m-%d %H:%M:%S')
        _v1 = {filed: {'$gte': start_time, '$lte': end_time}}
        return _v1, _vv

    # 数据导出函数
    def export_data_func(self, datas, log_uuid, export_folder, filename, header):
        ''' 导出数据 '''
        export_data = merExportDataModel.find_one({'uuid': log_uuid})
        if not export_data:
            return
        try:
            if not os.path.exists(export_folder):
                os.makedirs(export_folder)
            crr_count = 0

            wb = Workbook()
            wa = wb.active
            row = 1

            for h in range(len(header)):
                wa.cell(row=row, column=h+1, value=header[h])
            for data in datas:
                row += 1
                kls = list(data.keys())
                for index in range(len(header)):
                    wa.cell(row=row, column=index+1, value=data[kls[index]])

                crr_count += 1
                if crr_count % 100 == 0:
                    export_data['out_count'] = crr_count
                    merExportDataModel.save(export_data)

            file_path = os.path.join(export_folder, filename)
            wb.save(file_path)
            export_data['out_count'] = crr_count
            export_data['statu'] = EXPORT_STATU.successed
            merExportDataModel.save(export_data)
            return True
        except Exception as e:
            export_data['note'] = str(e)
            export_data['statu'] = EXPORT_STATU.failed
            merExportDataModel.save(export_data)
            return

    def check_password(self, password):
        # 检查密码长度是否在 8 到 18 位之间
        if not (8 <= len(password) <= 18):
            return False, "密码长度必须在 8 到 18 位之间"
        # 检查密码是否包含至少一个字母、一个数字和一个符号
        if not re.search(r'[a-zA-Z]', password):  # 包含字母
            return False, "密码必须包含至少一个字母"
        if not re.search(r'\d', password):  # 包含数字
            return False, "密码必须包含至少一个数字"
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):  # 包含符号
            return False, "密码必须包含至少一个符号"
        # 如果通过所有检查，返回 True
        return True, "密码符合要求"

    def add_log(self, note, user_uuid='', code=200):
        if not user_uuid:
            user_uuid = self.current_user_dict.get('uuid')
        _log_data = {
            'user_uuid': user_uuid,
            'mch_uuid': self.mch_uuid,
            'code': code,
            'ip': get_ip(),
            'ua': str(request.user_agent),
            'address': '',
            'note': note,
            'url_path': str(request.url)
        }
        MerchantLogTable.insert_one(_log_data)
        return True

    def get_other_way(self):
        return

    def get_context(self):
        """获取context内容"""
        return {}

    def get_filter_dict(self):
        """获取搜索参数"""
        return {}

    def post_data_other_way(self):
        return

    def post_other_way(self):
        return

    def view_get(self, *args, **kwargs):
        return self.xtjson.json_result()

    def view_post(self, *args, **kwargs):
        return self.xtjson.json_result()

    def get(self, *args, **kwargs):
        self.__init_data()
        res = self.check_login()
        if res:
            return res
        # self.add_log('访问页面！', self.current_user_dict.get('uuid'))
        return self.view_get(*args, **kwargs)

    def post(self, *args, **kwargs):
        self.__init_data()
        res = self.check_login()
        if res:
            return res
        return self.view_post(*args, **kwargs)



class FormViewBase(ViewBase):
    title = ''
    template = ''
    MCLS = MerchantTable

    def post_edit_data(self, data_form):
        self.data_dict.update(data_form)
        self.MCLS.save(self.data_dict)
        return xtjson.json_result()

    def view_post(self, *args, **kwargs):
        self.kwargs = kwargs or {}
        if request.content_type and 'multipart/form-data' in request.content_type:
            self.request_data = request.form.to_dict()
        else:
            self.request_data = request.get_json()
        self.action = self.request_data.get('action')
        self.data_uuid = self.request_data.get('data_uuid')
        self.data_value = self.request_data.get('data_value')
        res = self.post_other_way()
        if res:
            return res
        if self.data_uuid:
            self.data_dict = self.MCLS.find_one({'uuid': self.data_uuid})
            if not self.data_dict:
                return xtjson.json_params_error('数据不存在!')
            res = self.post_data_other_way()
            if res:
                return res
        return xtjson.json_params_error('操作错误!')



class TableViewBase(ViewBase):
    title = ''
    template = ''
    MCLS = MerchantTable
    per_page = 30
    sort = [['create_time', -1]]
    format_all_datas = True

    def dealwith_main_context(self):
        pass

    def view_get(self, *args, **kwargs):
        self.context['title'] = self.title
        page = request.args.get('pageIndex', 1, int)
        self.per_page = request.args.get('pageSize', self.per_page, int)
        skip = (page - 1) * self.per_page
        self.context['title'] = self.title
        filter_dict, context_res = {}, {}
        fields = self.MCLS.fields()
        statu, res = self.search_func(fields)
        if not statu:
            return res
        filter_dict.update(res[0])
        context_res.update(res[1])
        self.context.update(self.get_context())
        filter_dict.update(self.get_filter_dict())
        context_res.update(self.search_dict)
        total = self.MCLS.count(filter_dict)
        all_datas = self.MCLS.find_many(filter_dict, limit=self.per_page, skip=skip, sort=self.sort)
        self.context['all_datas'] = all_datas
        self.dealwith_main_context()
        all_datas = self.context.get('all_datas')
        if self.format_all_datas:
            for data in all_datas:
                if '_id' in data:
                    data['_id'] = str(data['_id'])
                for k,v in data.items():
                    if isinstance(v, datetime.datetime):
                        data[k] = v.strftime('%Y-%m-%d %H:%M:%S')
        json_data = {
            'total': total,
            'list': all_datas
        }
        return xtjson.json_result(data=json_data)

    def view_post(self, *args, **kwargs):
        self.kwargs = kwargs or {}
        if request.content_type and 'multipart/form-data' in request.content_type:
            self.request_data = request.form.to_dict()
        else:
            self.request_data = request.get_json()
        self.action = self.request_data.get('action')
        self.data_uuid = self.request_data.get('data_uuid')
        self.data_value = self.request_data.get('data_value')
        res = self.post_other_way()
        if res:
            return res
        if self.data_uuid:
            self.data_dict = self.MCLS.find_one({'uuid': self.data_uuid})
            if not self.data_dict:
                return xtjson.json_params_error('数据不存在!')
            res = self.post_data_other_way()
            if res:
                return res
        return xtjson.json_params_error('操作错误!')

