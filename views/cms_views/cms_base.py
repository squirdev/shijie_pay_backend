# -*- coding: utf-8 -*-
import os, re, datetime, random, time
from flask import views, request, current_app, g
from . import bp
from common_utils import xtjson
from models.cms_user import CmsUserTable, RoleTable
from modules.view_helpres.view_utils import cms_risk_control, get_jwt_mgr_user_data
from common_utils.utils_funcs import PagingCLS, get_ip, getDayDateSilce
from modules.view_helpres.view_utils import clear_mgr_user_token
from models.site_table import SystemLogTable, TokenBlacklistTable
from models.pay_table import paymentOrderProcessTable
from models.payout_table import payoutOrderProcessTable
from constants import ROlE_ALL, SUPER_ADMIN_IPS



@bp.before_request
def site_cms_before_request():
    res = cms_risk_control()
    if res:
        return res



class CmsViewBase(views.MethodView):
    title = ''
    template = ''
    xtjson = xtjson
    permission = ''
    MCLS = None
    add_url_rules = [[]]

    def __init_data(self):
        self.jwt_data = get_jwt_mgr_user_data() or {}
        self.user_uuid = self.jwt_data.get('user_id') or ''
        if not self.user_uuid:
            return self.xtjson.json_unauth_error('异常登录！'), 401
        self.current_admin_dict = CmsUserTable.find_one({'uuid': self.user_uuid}) or {}
        self.is_superdamin = False
        if self.current_admin_dict.get('role_code') == ROlE_ALL.SUPER_ADMIN:
            self.is_superdamin = True
        if self.current_admin_dict:
            role_data = RoleTable.find_one({'role_code': self.current_admin_dict.get('role_code')}) or {}
            self.current_admin_dict['role_data'] = role_data
        res = self.check_login()
        if res:
            return res
        self.current_admin_roleCode = self.current_admin_dict.get('role_code')
        self.data_from = {}
        self.filter_dict = {}
        self.context = {}
        self.search_dict = {}
        self.project_name = current_app.config.get('PROJECT_NAME')
        self.MAIN_DOMAIN = current_app.config.get('MAIN_DOMAIN')
        self.project_other_config = current_app.config.get('PROJ_OTHER_CONFIG')
        self.project_static_folder = os.path.join(current_app.static_folder, self.project_name)
        self.site_data = g.site_config_cache
        self.getIp = get_ip

    def round_func(self, number, w=2):
        '''
        获取两位小数
        '''
        if not number:
            return 0
        if isinstance(number, int):
            return number
        try:
            return round(float(number), w)
        except:
            return number

    def is_xhr(self):
        X_Requested_With = request.headers.get('X-Requested-With')
        if not X_Requested_With or X_Requested_With.lower() != 'xmlhttprequest':
            return
        return True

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
                _V = round(float(data), 2)
                return format(float(_V), ",")
            return format(int(data), ",")
        except:
            return data

    def get_day_range(self):
        crrdate = datetime.datetime.now()
        start_time = datetime.datetime.combine(crrdate.date(), datetime.datetime.min.time())
        end_time = datetime.datetime.combine(crrdate.date(), datetime.datetime.max.time())
        return {'$gte': start_time, '$lte': end_time}, f'{start_time.strftime("%Y-%m-%d %H:%M:%S")}|{end_time.strftime("%Y-%m-%d %H:%M:%S")}'

    def clear_user_token(self, uid='', iid=''):
        udata = {}
        if uid:
            udata = CmsUserTable.find_one({'uuid': uid}) or {}
            CmsUserTable.update_one({'uuid': uid}, {'$set': {'session_token': '', 'session_refresh_token': ''}})
        if iid:
            udata = CmsUserTable.find_one({'_id': iid}) or {}
            CmsUserTable.update_one({'_id': iid}, {'$set': {'session_token': '', 'session_refresh_token': ''}})
        if udata:
            session_refresh_token = udata.get('session_refresh_token') or ''
            if not TokenBlacklistTable.find_one({'token': session_refresh_token}):
                TokenBlacklistTable.insert_one({'session_refresh_token': session_refresh_token})

    # 添加系统操作日志
    def add_SystemLog(self, note='', code=200, method='POST', user_uuid=''):
        if not user_uuid:
            user_uuid = self.current_admin_dict.get('uuid')
        ips = get_ip()
        if isinstance(ips, list):
            ips = ','.join(ips)
        _data = {
            'user_uuid': user_uuid,
            'state_code': code,
            'ip': ips,
            'url_path': str(request.path),
            'note': note,
            'method': method,
        }
        SystemLogTable.insert_one(_data)

    # 添加代收订单流程
    def add_paymeny_order_process(self, order_id, text):
        paymentOrderProcessTable.insert_one({
            'order_id': order_id,
            'text': text
        })

    # 添加代付订单流程
    def add_payout_order_process(self, order_id, text):
        payoutOrderProcessTable.insert_one({
            'order_id': order_id,
            'text': text
        })

    def check_login(self):
        if not self.current_admin_dict.get('statu') or not self.current_admin_dict.get('role_code'):
            self.clear_user_token(self.user_uuid)
            return self.xtjson.json_unauth_error('1002')

        __session_token = self.jwt_data.get('SESSION_VERSION') or ''
        crr_session_token = self.current_admin_dict.get('session_token') or ''
        if not __session_token or not crr_session_token or __session_token != crr_session_token:
            clear_mgr_user_token(iid=self.current_admin_dict.get('_id'))
            return xtjson.json_unauth_error('登陆异常！')

        if self.current_admin_dict.get('is_clear_token'):
            self.clear_user_token(self.user_uuid)
            CmsUserTable.update_one({'_id': self.current_admin_dict.get('_id')}, {'$set': {'is_clear_token': False}})
            return self.xtjson.json_unauth_error('1003')

        _crr_ip = get_ip()
        if self.current_admin_dict.get('role_code') == ROlE_ALL.SUPER_ADMIN:
            if _crr_ip not in SUPER_ADMIN_IPS:
                return xtjson.json_params_error(f'登陆IP异常!')

        cms_session_validity = g.site_config_cache.get('cms_session_validity') or 24
        if cms_session_validity:
            try:
                cms_session_validity = int(cms_session_validity)
            except:
                cms_session_validity = 24
        current_login_time = self.current_admin_dict.get('current_login_time')
        if current_login_time and isinstance(current_login_time, datetime.datetime) and current_login_time + datetime.timedelta(hours=cms_session_validity) < datetime.datetime.now():
            self.clear_user_token(self.user_uuid)
            return self.xtjson.json_unauth_error('1004')

        if self.permission:
            _res = self.check_permission(self.permission)
            if not _res:
                return self.xtjson.json_params_error('无操作权限！')

    def check_permission(self, code):
        if not self.current_admin_dict or not code:
            return False
        if self.is_superdamin:
            return True
        permissions = self.current_admin_dict.get('role_data').get('permissions') or []
        if code in permissions:
            return True
        return False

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

    def by_silce(self, startendstr):
        if startendstr and '|' in startendstr:
            start_str, end_str = startendstr.split("|")
        elif startendstr and ',' in startendstr:
            start_str, end_str = startendstr.split(",")
        else:
            raise ValueError(u'区间搜索必须以“|”或者“,”分割')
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
                        timedelay = datetime.timedelta(days=1)
                        end_time += timedelay
                    except Exception as e:
                        raise ValueError(u'结束时间转换出错: %s' % str(e))
            else:
                end_time = None
            if end_time.strftime('%H%M%S') == '235959':
                _today = end_time.date()
                end_time = datetime.datetime.combine(_today, datetime.datetime.max.time())
            return start_time, end_time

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

    def search_func(self, FIELDS):
        """get数据搜索处理"""
        req_data = request.args.to_dict()
        s_filter_dict, s_context_res = {}, {}
        if hasattr(self.MCLS, 'field_search'):
            field_search = getattr(self.MCLS, 'field_search')()
            for db_field in field_search:
                col_value = req_data.get(db_field)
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

    def no_permission(self):
        return self.xtjson.json_params_error('无操作权限!')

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
        res = self.__init_data()
        if res:
            return res
        self.args = args
        self.kwargs = kwargs
        self.add_SystemLog(note='访问页面')
        return self.view_get(*args, **kwargs)

    def post(self, *args, **kwargs):
        res = self.__init_data()
        if res:
            return res
        self.args = args
        self.kwargs = kwargs
        return self.view_post(*args, **kwargs)



class CmsFormViewBase(CmsViewBase):
    title = ''
    template = ''
    MCLS = CmsUserTable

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
        self.data_dict = self.MCLS.find_one({'uuid': self.data_uuid})
        if not self.data_dict:
            return xtjson.json_params_error('数据不存在!')
        res = self.post_data_other_way()
        if res:
            return res
        return xtjson.json_params_error('操作错误!')



class CmsTableViewBase(CmsViewBase):
    title = ''
    MCLS = CmsUserTable
    per_page = 30
    sort = [['create_time', -1]]
    format_all_datas = True

    def dealwith_main_context(self):
        pass

    def update_result_data(self):
        return {}

    def view_get(self, *args, **kwargs):
        self.kwargs = kwargs or {}
        res = self.get_other_way()
        if res:
            return res
        page = request.args.get('pageIndex', 1, int)
        self.per_page = request.args.get('pageSize', self.per_page, int)
        if self.per_page > 500:
            self.per_page = 500
        skip = (page - 1) * self.per_page
        filter_dict, context_res = {}, {}
        fields = self.MCLS.fields()
        statu, res = self.search_func(fields)
        if not statu:
            return res
        filter_dict.update(res[0])
        context_res.update(res[1])
        self.context.update(self.get_context())
        filter_dict.update(self.get_filter_dict())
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
        json_data.update(self.update_result_data())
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

