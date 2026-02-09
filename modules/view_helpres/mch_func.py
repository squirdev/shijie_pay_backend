from flask import request, current_app, has_request_context, g
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity, get_jwt
from flask_jwt_extended.exceptions import JWTExtendedException
from models.mer_table import MerchantTable
from common_utils import xtjson
from models.site_table import SiteConfigTable



# 验证请求中的 access_token（会自动检查是否过期）
def get_jwt_mch_user_data():
    if request.method not in ['GET', 'POST']:
        return {}
    # 非请求上下文中直接返回
    if not has_request_context():
        return {}
    try:
        # 验证请求中的 access_token（会自动检查是否过期）
        verify_jwt_in_request()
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


# 商户端风控
def mch_risk_control():
    PROJECT_NAME = current_app.config.get('PROJECT_NAME')
    g.site_config_cache = SiteConfigTable.find_one({'project_name': PROJECT_NAME}) or {}

    # jwt_data = check_access_token()
    # if jwt_data:
    #     user_id = jwt_data.get('user_id')
    #     mch_data = MerchantTable.find_one({'uuid': user_id}) or {}
    #     if not mch_data:
    #         return xtjson.json_params_error('访问异常002')
    #     if not mch_data.get('statu'):
    #         clear_mch_user_token(iid=mch_data.get('_id'))
    #         return xtjson.json_params_error('访问异常003！')
    #
    #     __session_token = jwt_data.get('SESSION_VERSION') or ''
    #     crr_session_token = mch_data.get('session_token') or ''
    #     if not __session_token or not crr_session_token or __session_token != crr_session_token:
    #         clear_mch_user_token(iid=mch_data.get('_id'))
    #         return xtjson.json_unauth_error('访问异常004！')
    #
    #     if mch_data.get('is_clear_token'):
    #         clear_mch_user_token(iid=mch_data.get('_id'))
    #         MerchantTable.update_one({'_id': mch_data.get('_id')}, {'$set': {'is_clear_token': False}})
    #         return xtjson.json_unauth_error('访问异常005！')
    # else:
    #     pass


# 获取后台当前登录用户数据
def current_mch_data_dict():
    if request.method not in ['GET', 'POST']:
        return {}
    try:
        # 验证请求中的 access_token（会自动检查是否过期）
        verify_jwt_in_request()
        # 获取 token 信息
        _uuid = get_jwt_identity()
        user_dict = MerchantTable.find_one({'uuid': _uuid}) or {}
        return user_dict
    except JWTExtendedException as e:
        return {}


# 清除用户session_token
def clear_mch_user_token(uid='', iid=''):
    if uid:
        MerchantTable.update_one({'uuid': uid}, {'$set': {'session_token': '', 'session_refresh_token': ''}})
    if iid:
        MerchantTable.update_one({'_id': iid}, {'$set': {'session_token': '', 'session_refresh_token': ''}})

