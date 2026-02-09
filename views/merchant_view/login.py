# -*- coding: utf-8 -*-
import datetime, shortuuid
from flask import views, render_template, request, session, redirect, url_for, abort, current_app, jsonify
from common_utils import xtjson
from models.mer_table import MerchantTable, MerchantLogTable, MerchantSubTable
from common_utils.lqredis import SiteRedis
from modules.view_helpres.mch_func import current_mch_data_dict, clear_mch_user_token
from common_utils.utils_funcs import get_ip
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token, jwt_required,
    get_jwt_identity, set_refresh_cookies,
    verify_jwt_in_request, get_jwt
)
from flask_jwt_extended.exceptions import JWTExtendedException
from modules.site_mod.google_verify import GooleVerifyCls
from models.site_table import SiteConfigTable



class MerchantLoginOut(views.MethodView):
    add_url_rules = [['/login_out', 'merchant_login_out']]

    def get(self):
        try:
            cu = current_mch_data_dict()
            _log_data = {
                'user_uuid': cu.get('uuid'),
                'ip': get_ip(),
                'ua': str(request.user_agent),
                'address': '',
                'note': f'退出登录！ 账户：{cu.get("account")}'
            }
            MerchantLogTable.insert_one(_log_data)
            clear_mch_user_token()
        except:
            pass
        return xtjson.json_result(data={'lofin_url': url_for('admin.cms_login')})



class MerchantLogin(views.MethodView):
    add_url_rules = [['/login/', 'merchant_login']]

    def login_limit(self, account):
        key = 'MERCHANT_ADMIN_LOGIN_LIMIT_NUM_%s' % account
        _crr_num = SiteRedis.get(key)
        if not _crr_num:
            SiteRedis.set(key, 1, expire=10 * 60)
        else:
            if int(_crr_num.decode()) >= 8:
                return True
            SiteRedis.incrby(key, 1)
            SiteRedis.expire(key, 10 * 60)
        return

    def get(self):
        return xtjson.json_params_error()

    def post(self):
        try:
            data_json = request.get_json(silent=True)
        except:
            return xtjson.json_params_error()
        action = data_json.get('action')
        if action == 'pwdLogin':
            username = data_json.get('username')
            password = data_json.get('password')
            verify_code = data_json.get('verify_code')
            if not username or not password or not username.strip() or not password.strip():
                return xtjson.json_params_error('登录失败01!')

            if self.login_limit(username):
                return xtjson.json_params_error('尝试次数过多！请稍后再试...')

            self.current_mch_account = True
            f1 = {'account': username.strip()}
            user_data = MerchantTable.find_one(f1) or {}
            login_ip_whitelist = user_data.get('login_ip_whitelist') or ''
            merchant_uuid = user_data.get('uuid')
            if not user_data:
                self.current_mch_account = False
                user_data = MerchantSubTable.find_one(f1) or {}
                merchant_data = MerchantTable.find_one({'uuid': user_data.get('merchant_uuid')})
                merchant_uuid = merchant_data.get('uuid')
                login_ip_whitelist = merchant_data.get('login_ip_whitelist') or ''

            if not user_data:
                return xtjson.json_params_error('该账户不存在!')

            if not MerchantTable.check_password(user_data.get('password'), password.strip()):
                return xtjson.json_params_error('账户或密码错误！')

            if not user_data.get('statu'):
                return xtjson.json_params_error('当前账户不可用!')

            if not login_ip_whitelist:
                return xtjson.json_params_error(f'登录IP不可用！')

            if login_ip_whitelist and login_ip_whitelist.strip() and login_ip_whitelist.strip() != '0':
                crr_ip = get_ip()
                _ip_statu = False
                for _ip in crr_ip.split(','):
                    if _ip in login_ip_whitelist:
                        _ip_statu = True
                if not _ip_statu:
                    return xtjson.json_params_error(f'登录IP不可用！当前IP：{crr_ip}')

            site_config = SiteConfigTable.find_one({})
            try:
                merchant_session_validity = site_config.get('merchant_session_validity') or 24
                merchant_session_validity = int(merchant_session_validity)
            except:
                merchant_session_validity = 24
            google_key = user_data.get('google_key')
            if not google_key:
                google_key = user_data.get('uuid')
            s_label = current_app.config.get('PROJ_OTHER_CONFIG').get('GOOGLR_LABLE_MCH')
            googleObj = GooleVerifyCls(pwd=google_key, s_label=s_label, account=user_data.get('account'))
            if not verify_code:
                return xtjson.json_params_error('请输入GOOGLE验证码！')
            if not googleObj.check_goole_code(verify_code):
                return xtjson.json_params_error('GOOGLE验证码输入错误！')

            session_token = shortuuid.uuid()
            session_refresh_token = shortuuid.uuid()
            upda_dict = {
                'last_login_time': user_data.get('current_login_time'),
                'last_login_ip': user_data.get('current_login_ip'),
                'current_login_time': datetime.datetime.now(),
                'current_login_ip': get_ip(),
                'session_token': session_token,
                'session_refresh_token': session_refresh_token,
            }
            if self.current_mch_account:
                MerchantTable.update_one({'_id': user_data.get('_id')},{'$set': upda_dict})
            else:
                MerchantSubTable.update_one({'_id': user_data.get('_id')},{'$set': upda_dict})

            # Token 有效期
            token_expires = datetime.timedelta(hours=merchant_session_validity)
            # 创建 token
            access_token = create_access_token(
                identity=user_data.get('uuid'),
                additional_claims={
                    'SESSION_VERSION': session_token,
                    'user_type': "merchant",
                },
                expires_delta=token_expires,
            )
            # 3. 构造响应并设置Cookie
            response = xtjson.json_result(data={"access_token": access_token})
            _log_data = {
                'user_uuid': user_data.get('uuid'),
                'mch_uuid': merchant_uuid,
                'ip': get_ip(),
                'ua': str(request.user_agent),
                'address': '',
                'note': '登录成功！',
            }
            MerchantLogTable.insert_one(_log_data)
            return response
        return xtjson.json_params_error('操作失败!')

