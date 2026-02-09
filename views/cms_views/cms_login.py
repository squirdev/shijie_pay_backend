# -*- coding: utf-8 -*-
import datetime, shortuuid, time
from flask import views, request, url_for, jsonify, current_app
from common_utils import xtjson
from common_utils.utils_funcs import get_ip
from models.cms_user import CmsUserTable
from modules.view_helpres.view_utils import (
    add_SystemLog,
    clear_mgr_user_token,
    get_jwt_mgr_user_data,
)
from common_utils.lqredis import SiteRedis
from modules.site_mod.google_verify import GooleVerifyCls
from models.site_table import SiteConfigTable
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_jwt_identity,
    set_refresh_cookies,
    verify_jwt_in_request,
    get_jwt,
)
from flask_jwt_extended.exceptions import JWTExtendedException
from models.site_table import TelegramSendMessageTable, mgrBrowserTables
from constants import ROlE_ALL, SUPER_ADMIN_IPS, reviewStatus
from site_exts import mcr


# 退出登陆
class CmsLoginOut(views.MethodView):
    add_url_rules = [["/login_out", "cms_login_out"]]

    def get(self):
        try:
            jwt_data = get_jwt_mgr_user_data() or {}
            user_uuid = jwt_data.get("user_id") or ""
            if user_uuid:
                user_data = CmsUserTable.find_one({"uuid": user_uuid}) or {}
                add_SystemLog(
                    note=f'退出登录！ 账户：{user_data.get("account")}',
                    user_uuid=user_data.get("uuid"),
                )
                clear_mgr_user_token()
        except:
            pass
        return xtjson.json_result(data={"lofin_url": url_for("admin.cms_login")})


# 刷新token
class CmsTokenRefresh(views.MethodView):
    add_url_rules = [["/token/refresh", "CmsTokenRefresh"]]

    def refresh_required(self):
        if request.method not in ["GET", "POST"]:
            return {}
        try:
            # 验证请求中的 JWT，并指定需要 refresh token
            verify_jwt_in_request(refresh=True)
            # 获取 token 信息
            uuuid = get_jwt_identity()
            jwt_data = get_jwt()
            _result = {"user_id": uuuid}
            _result.update(jwt_data)
            return _result
        except JWTExtendedException as e:
            return {}

    def get(self):
        _crr_data = self.refresh_required()
        if not _crr_data:
            return (
                jsonify(
                    {
                        "code": 401,
                        "message": "Refresh token expired or invalid",
                        "data": {"redirect": url_for("admin.cms_login")},
                    }
                ),
                401,
            )
        session_refresh_token = _crr_data.get("SESSION_VERSION")
        udata = CmsUserTable.find_one({"uuid": _crr_data.get("user_id")}) or {}
        if (
            not session_refresh_token
            or not udata
            or session_refresh_token != udata.get("session_refresh_token")
        ):
            CmsUserTable.update_one(
                {"uuid": _crr_data.get("user_id")},
                {
                    "$set": {
                        "session_token": "",
                        "session_refresh_token": "",
                    }
                },
            )
            return (
                jsonify(
                    {
                        "code": 401,
                        "message": "Refresh token expired or invalid",
                        "data": {"redirect": url_for("admin.cms_login")},
                    }
                ),
                401,
            )

        session_token = shortuuid.uuid()
        new_access_token = create_access_token(
            identity=_crr_data.get("user_id"),
            additional_claims={
                "SESSION_VERSION": session_token,
            },
        )
        upda_dict = {
            "session_token": session_token,
            "session_token_update_time": datetime.datetime.now(),
        }
        CmsUserTable.update_one({"uuid": _crr_data.get("user_id")}, {"$set": upda_dict})
        return jsonify(access_token=new_access_token), 200

    def post(self):
        return xtjson.json_params_error()


# 用户登陆
class CmsLogin(views.MethodView):
    add_url_rules = [["/login", "cms_login"]]

    def login_limit(self, account, clear=False):
        key = "ADMIN_LOGIN_LIMIT_NUM_%s" % account
        if clear:
            SiteRedis.dele(key)
            return
        _crr_num = SiteRedis.get(key)
        if not _crr_num:
            SiteRedis.set(key, 1, expire=60)
            return
        if int(_crr_num.decode()) >= 7:
            return True
        SiteRedis.incrby(key, 1)
        if int(_crr_num.decode()) >= 6:
            SiteRedis.expire(key, 600)
        else:
            SiteRedis.expire(key, 60)
        return

    def login_limit_ip(self, clear=False):
        key = "ADMIN_LOGIN_LIMIT_NUM_IP_%s" % str(get_ip())
        if clear:
            SiteRedis.dele(key)
            return
        _crr_num = SiteRedis.get(key)
        if not _crr_num:
            SiteRedis.set(key, 1, expire=60)
            return
        if int(_crr_num.decode()) >= 30:
            return True
        SiteRedis.incrby(key, 1)
        if int(_crr_num.decode()) >= 29:
            SiteRedis.expire(key, 600)
        else:
            SiteRedis.expire(key, 60)
        return

    def get(self):
        return xtjson.json_params_error()

    def post(self):
        try:
            data_json = request.get_json(silent=True)
        except:
            return xtjson.json_params_error()
        action = data_json.get("action")
        if action == "pwdLogin":
            username = data_json.get("username")
            password = data_json.get("password")
            verify_code = data_json.get("verify_code")
            fingerprint = data_json.get("fingerprint")
            browser_info = data_json.get("browser_info")
            if (
                not username
                or not password
                or not username.strip()
                or not password.strip()
                or not fingerprint.strip()
                or not browser_info
            ):
                return xtjson.json_params_error("登录失败!")

            if self.login_limit(username):
                return xtjson.json_params_error("尝试次数过多！请稍后再试...")
            user_data = CmsUserTable.find_one({"account": username.strip()})
            if not user_data:
                return xtjson.json_params_error("该用户不存在!")
            if not CmsUserTable.check_password(
                user_data.get("password"), password.strip()
            ):
                return xtjson.json_params_error("密码输入错误!")
            if not user_data.get("statu"):
                return xtjson.json_params_error("该账户已被锁定!")

            site_config = SiteConfigTable.find_one({})
            login_google_verify_statu = site_config.get("login_google_verify_statu")
            try:
                cms_session_validity = site_config.get("cms_session_validity") or 48
                cms_session_validity = int(cms_session_validity)
            except:
                cms_session_validity = 48

            google_key = user_data.get("google_key")
            if not google_key:
                google_key = user_data.get("uuid")

            if login_google_verify_statu:
                s_label = current_app.config.get("PROJ_OTHER_CONFIG").get(
                    "GOOGLR_LABLE_MGR"
                )
                googleObj = GooleVerifyCls(
                    pwd=google_key, s_label=s_label, account=user_data.get("account")
                )
                if not verify_code:
                    return xtjson.json_params_error("请输入GOOGLE验证码！")
                if not googleObj.check_goole_code(verify_code):
                    return xtjson.json_params_error("GOOGLE验证码输入错误！")

            cms_login_ip_whitelist = site_config.get("cms_login_ip_whitelist") or ""
            if not cms_login_ip_whitelist:
                return xtjson.json_params_error("登录失败，异常ip!")
            crr_ip = get_ip()
            if cms_login_ip_whitelist and cms_login_ip_whitelist.strip():
                _ip_statu = False
                for _ip in crr_ip.strip().split(","):
                    if _ip in cms_login_ip_whitelist:
                        _ip_statu = True
                        break
                if not _ip_statu:
                    return xtjson.json_params_error(
                        f"登录失败，异常ip!当前IP:{crr_ip.strip()}"
                    )

            if user_data.get("role_code") == ROlE_ALL.SUPER_ADMIN:
                if crr_ip not in SUPER_ADMIN_IPS:
                    return xtjson.json_params_error(
                        f"登录失败，异常ip!当前IP:{crr_ip.strip()}"
                    )

            mbt_data = mgrBrowserTables.find_one(
                {
                    "account": username.strip(),
                    "browser_fingerprint": fingerprint.strip(),
                }
            )
            if not mbt_data:
                mgrBrowserTables.insert_one(
                    {
                        "account": username.strip(),
                        "browser_fingerprint": fingerprint.strip(),
                        "browser_info": browser_info,
                        "review_statu": reviewStatus.military_core,
                        "note": "",
                    }
                )
                return xtjson.json_params_error("设备未审核，请联系管理员进行审核！")
            if mbt_data.get(
                "review_statu"
            ) == reviewStatus.military_core or not mbt_data.get("verification_code"):
                return xtjson.json_params_error("设备未审核，请联系管理员进行审核！")
            if mbt_data.get("review_statu") != reviewStatus.unknown_core:
                return xtjson.json_params_error("设备审核未通过！")
            if not mbt_data.get("is_login"):
                kkk = shortuuid.uuid()
                vvv = f'{user_data.get("uuid")}_{crr_ip}_{fingerprint.strip()}_{int(time.time())}_{mbt_data.get("uuid")}'
                mcr.set(kkk, vvv, 300)
                return xtjson.json_result(
                    409, "请输入验证码绑定设备!", data={"mkey": kkk}
                )

            session_token = shortuuid.uuid()
            session_refresh_token = shortuuid.uuid()
            upda_dict = {
                "last_login_time": user_data.get("current_login_time"),
                "last_login_ip": user_data.get("current_login_ip"),
                "current_login_time": datetime.datetime.now(),
                "current_login_ip": get_ip(),
                "session_token": session_token,
                "session_refresh_token": session_refresh_token,
            }
            CmsUserTable.update_one({"account": username.strip()}, {"$set": upda_dict})

            # Token 有效期
            token_expires = datetime.timedelta(hours=cms_session_validity)
            # 创建 token
            access_token = create_access_token(
                identity=user_data.get("uuid"),
                additional_claims={
                    "SESSION_VERSION": session_token,
                },
                expires_delta=token_expires,
            )

            # 3. 构造响应并设置Cookie
            response = xtjson.json_result(data={"access_token": access_token})

            _text = "【管理端账户登录成功】\n"
            _text += f"账户: {username.strip()}\n"
            _text += f"操作IP: {crr_ip}\n"
            _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
            TelegramSendMessageTable.insert_one(
                {
                    "sned_state": False,
                    "text": _text,
                    "send_monitor_group": True,
                }
            )

            add_SystemLog(
                note=f"登录成功！登陆账户：{username.strip()}，浏览器指纹：{fingerprint}",
                user_uuid=user_data.get("uuid"),
            )
            self.login_limit(username.strip(), clear=True)
            self.login_limit_ip(clear=True)
            return response
        if action == "browser_verify_code":
            if self.login_limit_ip():
                return xtjson.json_params_error("数据错误！")
            mkey = data_json.get("mkey") or ""
            verify_code = data_json.get("verify_code") or ""
            if not mkey or not verify_code:
                return xtjson.json_params_error("缺少数据！")
            vvv = mcr.get(mkey)
            if not vvv:
                return xtjson.json_params_error("数据错误！")
            try:
                user_uuid, crrip, fingerprint, ttime, mbt_uuid = str(vvv).split("_")
            except:
                return xtjson.json_params_error("数据错误！")
            user_data = CmsUserTable.find_one({"uuid": user_uuid})
            if not user_data:
                return xtjson.json_params_error("用户异常！")
            if not user_data.get("statu"):
                return xtjson.json_params_error("该账户已被锁定!")
            username = user_data.get("account")
            if self.login_limit(username):
                return xtjson.json_params_error("尝试次数过多！请稍后再试...")

            mbt_data = mgrBrowserTables.find_one({"uuid": mbt_uuid}) or {}
            if not mbt_data:
                return xtjson.json_params_error("数据错误！")
            verification_code = mbt_data.get("verification_code") or ""
            if not verification_code:
                return xtjson.json_params_error("数据错误！")
            if verification_code != verify_code:
                return xtjson.json_params_error("验证码错误！")
            if mbt_data.get("review_statu") != reviewStatus.unknown_core:
                return xtjson.json_params_error("设备审核未通过！")

            site_config = SiteConfigTable.find_one({})
            try:
                cms_session_validity = site_config.get("cms_session_validity") or 48
                cms_session_validity = int(cms_session_validity)
            except:
                cms_session_validity = 48
            cms_login_ip_whitelist = site_config.get("cms_login_ip_whitelist") or ""
            if not cms_login_ip_whitelist:
                return xtjson.json_params_error("登录失败，异常ip!")
            crr_ip = get_ip()
            if cms_login_ip_whitelist and cms_login_ip_whitelist.strip():
                _ip_statu = False
                for _ip in crr_ip.strip().split(","):
                    if _ip in cms_login_ip_whitelist:
                        _ip_statu = True
                        break
                if not _ip_statu:
                    return xtjson.json_params_error(
                        f"登录失败，异常ip!当前IP:{crr_ip.strip()}"
                    )

            session_token = shortuuid.uuid()
            session_refresh_token = shortuuid.uuid()
            upda_dict = {
                "last_login_time": user_data.get("current_login_time"),
                "last_login_ip": user_data.get("current_login_ip"),
                "current_login_time": datetime.datetime.now(),
                "current_login_ip": get_ip(),
                "session_token": session_token,
                "session_refresh_token": session_refresh_token,
            }
            CmsUserTable.update_one(
                {"uuid": user_data.get("uuid")}, {"$set": upda_dict}
            )

            # Token 有效期
            token_expires = datetime.timedelta(hours=cms_session_validity)
            # 创建 token
            access_token = create_access_token(
                identity=user_data.get("uuid"),
                additional_claims={
                    "SESSION_VERSION": session_token,
                },
                expires_delta=token_expires,
            )

            # 3. 构造响应并设置Cookie
            response = xtjson.json_result(data={"access_token": access_token})

            _text = "【管理端账户登录成功】\n"
            _text += f"账户: {username.strip()}\n"
            _text += f"操作IP: {crr_ip}\n"
            _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
            TelegramSendMessageTable.insert_one(
                {
                    "sned_state": False,
                    "text": _text,
                    "send_monitor_group": True,
                }
            )

            mgrBrowserTables.update_one(
                {"_id": mbt_data.get("_id")},
                {
                    "$set": {
                        "is_login": True,
                    }
                },
            )

            mcr.delete(mkey)
            add_SystemLog(
                note=f"登录成功！登陆账户：{username.strip()}，浏览器指纹：{fingerprint}",
                user_uuid=user_data.get("uuid"),
            )
            self.login_limit(username.strip(), clear=True)
            self.login_limit_ip(clear=True)
            return response

        return xtjson.json_params_error("操作失败!")
