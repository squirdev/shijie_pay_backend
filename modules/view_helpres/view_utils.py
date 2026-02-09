import datetime, json
from flask import current_app, request, abort, g, has_request_context
from models.cms_user import CmsUserTable
from models.site_table import SiteConfigTable, TokenBlacklistTable
from common_utils.utils_funcs import get_ip
from models.site_table import SystemLogTable
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity, get_jwt
from flask_jwt_extended.exceptions import JWTExtendedException
from common_utils import xtjson



# 添加系统操作日志
def add_SystemLog(note='', code=200, method='GET', user_uuid=''):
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


# 清除用户session_token
def clear_mgr_user_token(uid='', iid=''):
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



# 验证请求中的 access_token（会自动检查是否过期）
def get_jwt_mgr_user_data():
    if request.method not in ['GET', 'POST']:
        return {}
    try:
        # 验证请求中的 access_token（会自动检查是否过期）
        verify_jwt_in_request(optional=True)
        # 获取 token 信息
        uuuid = get_jwt_identity()
        jwt_data = get_jwt()
        _result = {
            'user_id': uuuid
        }
        _result.update(jwt_data)
        return _result
    except JWTExtendedException as e:
        return {}


# 前端风控
def front_risk_control():
    pass


# 后端风控
def cms_risk_control():
    PROJECT_NAME = current_app.config.get('PROJECT_NAME')
    g.site_config_cache = SiteConfigTable.find_one({'project_name': PROJECT_NAME}) or {}

    # _ip = get_ip()
    # cms_blacklist_whitelist = g.site_config_cache.get('cms_blacklist_whitelist') or ''
    # if _ip in cms_blacklist_whitelist:
    #     return xtjson.json_params_error('访问异常02！')

    _ip = get_ip()
    cms_login_ip_whitelist = g.site_config_cache.get('cms_login_ip_whitelist') or ''
    if _ip not in cms_login_ip_whitelist:
        return xtjson.json_params_error('访问异常03！')

    # jwt_data = check_access_token()
    # if jwt_data:
    #     current_admin_dict = current_admin_data_dict()
    #     g.current_admin_dict = current_admin_dict
    #     __role_code = current_admin_dict.get('role_code') or ''
    #     if not __role_code or not current_admin_dict.get('statu'):
    #         clear_mgr_user_token(iid=current_admin_dict.get('_id'))
    #         return xtjson.json_params_error('访问异常03！')
    #
    #     __session_token = jwt_data.get('SESSION_VERSION') or ''
    #     crr_session_token = current_admin_dict.get('session_token') or ''
    #     if not __session_token or not crr_session_token or __session_token != crr_session_token:
    #         clear_mgr_user_token(iid=current_admin_dict.get('_id'))
    #         return xtjson.json_unauth_error('登陆异常！')

        # if g.current_admin_dict.get('is_clear_token'):
        #     session.pop(CMS_USER_SESSION_KEY)
        #     CmsUserTable.update_one({'_id': g.current_admin_dict.get('_id')}, {'$set': {'is_clear_token': False}})
        #     return redirect(url_for('admin.cms_login'))
        #
        # cms_login_ip_whitelist = g.site_config_cache.get('cms_login_ip_whitelist') or ''
        # if cms_login_ip_whitelist.strip() and _ip not in cms_login_ip_whitelist:
        #     session.clear()
        #     return redirect(url_for('admin.cms_login'))
        #
        # cms_session_validity = g.site_config_cache.get('cms_session_validity') or 24
        # if cms_session_validity:
        #     try:
        #         cms_session_validity = int(cms_session_validity)
        #     except:
        #         cms_session_validity = 24
        #
        # current_login_time = g.current_admin_dict.get('current_login_time')
        # if not current_login_time:
        #     session.clear()
        #     return redirect(url_for('admin.cms_login'))
        # if current_login_time and isinstance(current_login_time, datetime.datetime) and current_login_time + datetime.timedelta(hours=cms_session_validity) < datetime.datetime.now():
        #     session.clear()
        #     return redirect(url_for('admin.cms_login'))

