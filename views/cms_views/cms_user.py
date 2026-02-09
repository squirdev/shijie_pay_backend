import shortuuid, string, random, datetime
from flask import request, current_app
from .cms_base import CmsTableViewBase
from models.cms_user import CmsUserTable, RoleTable
from constants import ROlE_ALL, CMS_PERMISSION_ALL, TelegramMsgTypes
from modules.site_mod.google_verify import GooleVerifyCls
from common_utils.lqredis import SiteRedis
from models.site_table import TelegramSendMessageTable



class UserListView(CmsTableViewBase):
    add_url_rules = [['/userList', 'userList']]
    title = '用户管理'
    per_page = 30
    sort = [['create_time', -1]]
    MCLS = CmsUserTable
    permission = CMS_PERMISSION_ALL.adminUserManage

    def get_filter_dict(self):
        fff = {
            'role_code': {'$ne': ROlE_ALL.SUPER_ADMIN},
        }
        role_code = request.args.get('role_code')
        if role_code:
            if role_code == ROlE_ALL.SUPER_ADMIN:
                role_code = ''
            fff['role_code'] = role_code
        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas') or []
        datas = []
        for data in all_datas:
            role_code = data.get('role_code') or ''
            role_data = RoleTable.find_one({'role_code': role_code}) or {}
            data['role_uuid'] = role_data.get('role_uuid')
            data['role_name'] = role_data.get('name')
            data['role_code'] = role_data.get('role_code')
            datas.append(data)

    def get_context(self):
        role_datas = RoleTable.find_many({})
        return {'ROlE_ALL': ROlE_ALL, 'role_datas':role_datas}

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.adminUserAdd):
            if self.action == 'add_user_data':
                username = self.request_data.get('username', '')
                account = self.request_data.get('account', '')
                password = self.request_data.get('password', '')
                role_code = self.request_data.get('role_code', '')
                email = self.request_data.get('email')
                note = self.request_data.get('note')
                if not username or not account or not password or not role_code:
                    return self.xtjson.json_params_error('添加失败！')
                if len(password) < 6 or len(password) > 16:
                    return self.xtjson.json_params_error('密码要在6~16位之间！')
                _data = {
                    'username': username,
                    'account': account,
                    'password': self.MCLS.encry_password(password.strip()),
                    'role_code': role_code,
                    'email': email,
                    'note': note,
                }
                self.MCLS.insert_one(_data)
                _text = f'''🚫🚫【新增管理端账户】🚫🚫
新增账户: {account}
操作账户: {self.current_admin_dict.get("account")}
操作IP: {self.getIp()}
操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'''
                TelegramSendMessageTable.insert_one({
                    'sned_state': False,
                    'text': _text,
                    'send_monitor_group': True,
                })
                self.add_SystemLog(f'添加用户：{ _data.get("account") }')
                return self.xtjson.json_result()

    def post_data_other_way(self):
        # 修改用户信息
        if self.check_permission(CMS_PERMISSION_ALL.adminUserEdit):
            if self.action == 'edit_user_data':
                username = self.request_data.get('username', '')
                account = self.request_data.get('account', '')
                password = self.request_data.get('password', '')
                role_code = self.request_data.get('role_code', '')
                email = self.request_data.get('email')
                note = self.request_data.get('note')
                if not username or not account or not role_code:
                    return self.xtjson.json_params_error('添加失败！')

                _ud = self.MCLS.find_one({'account': account.strip()})
                if _ud and _ud.get('uuid') != self.data_uuid:
                    return self.xtjson.json_params_error('登陆账户不可重复！')

                _data = {
                    'username': username,
                    'account': account,
                    'role_code': role_code,
                    'email': email,
                    'note': note,
                }
                if password.strip():
                    if len(password) < 6 or len(password) > 16:
                        return self.xtjson.json_params_error('密码要在6~16位之间！')
                    _data['password'] = self.MCLS.encry_password(password.strip())

                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': _data})
                self.add_SystemLog(f'编辑用户：{ _data.get("account") }')
                return self.xtjson.json_result()
        # 查看用户google码
        if self.check_permission(CMS_PERMISSION_ALL.adminUserCatGoogleCode):
            if self.action == 'getGoogleQrcode':
                if not self.data_uuid:
                    self.add_SystemLog(note='获取用户GOOGLE码', code=400)
                    return self.xtjson.json_params_error()

                user_dict = self.MCLS.find_one({'uuid': self.data_uuid})
                if not user_dict:
                    return self.xtjson.json_params_error()

                pwd = user_dict.get('google_key')
                if not pwd:
                    pwd = user_dict.get('uuid')
                s_label = current_app.config.get('PROJ_OTHER_CONFIG').get('GOOGLR_LABLE_MCH')
                google_cls = GooleVerifyCls(pwd=pwd, account=user_dict.get('account'), s_label=s_label)
                generate_qrcode = google_cls.secret_generate_qrcode()
                self.add_SystemLog(f'获取用户GOOGLE码, 用户账户：{self.data_dict.get("account")}', method='POST')
                _text = f'''🚫🚫【查看后台用户Google码】🚫🚫
用户账户: {self.data_dict.get("account")}
操作账户: {self.current_admin_dict.get("account")}
操作IP: {self.getIp()}
操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'''
                TelegramSendMessageTable.insert_one({
                    'sned_state': False,
                    'text': _text,
                    'send_monitor_group': True,
                })
                return self.xtjson.json_result(data={'generate_qrcode': generate_qrcode})
        # 更新goole码
        if self.check_permission(CMS_PERMISSION_ALL.adminUserupdateGoogleCode):
            if self.action == 'updateGooglePwd':
                _text = f'''🚫🚫【更新后台用户Google码】🚫🚫
用户账户: {self.data_dict.get("account")}
操作账户: {self.current_admin_dict.get("account")}
操作IP: {self.getIp()}
操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'''
                TelegramSendMessageTable.insert_one({
                    'sned_state': False,
                    'text': _text,
                    'option_user_account': self.current_admin_dict.get('account'),
                    'option_user_uuid': self.current_admin_dict.get('uuid'),
                    'send_monitor_group': True,
                })
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {'google_key': shortuuid.uuid()}})
                self.add_SystemLog(f'更新Google码，用户账户：{self.data_dict.get("account")}', method='POST')
                return self.xtjson.json_result()
        # 更新用户状态
        if self.check_permission(CMS_PERMISSION_ALL.adminUserUpdateStatu):
            if self.action == 'update_statu':
                if self.data_dict.get('statu'):
                    self.data_from['statu'] = False
                else:
                    self.data_from['statu'] = True
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': self.data_from})
                self.add_SystemLog(f'修改用户状态，用户账户：{self.data_dict.get("account")}', method='POST')
                return self.xtjson.json_result()
        # 删除用户
        if self.check_permission(CMS_PERMISSION_ALL.adminUserDel):
            if self.action == 'del_user_data':
                self.MCLS.delete_one({'_id': self.data_dict.get('_id')})
                self.add_SystemLog(f'删除管理端用户，账户：{self.data_dict.get("account")}')
                return self.xtjson.json_result()
        # 修改用户密码
        if self.check_permission(CMS_PERMISSION_ALL.adminUserUpdatePwd):
            if self.action == 'updatePwd':
                password = self.request_data.get('password')
                google_code = self.request_data.get('google_code')
                if not google_code or not password:
                    return self.xtjson.json_params_error('缺少数据！')
                google_key = self.current_admin_dict.get('google_key')
                if not google_key:
                    google_key = self.current_admin_dict.get('uuid')
                googleObj = GooleVerifyCls(
                    pwd=google_key, s_label=self.project_other_config.get('GOOGLR_LABLE_MGR'),
                    account=self.current_admin_dict.get('account')
                )
                if not googleObj.check_goole_code(google_code):
                    return self.xtjson.json_params_error('Google码错误！')
                self.MCLS.update_one({'_id': self.data_dict['_id']}, {'$set':{
                    "password": self.MCLS.encry_password(password.strip()),
                }})
                self.add_SystemLog(f'修改管理端用户密码，用户账户:{self.data_dict.get("account")}，用户uuid：{self.data_dict.get("uuid")}')
                _text = f'''【更新后台用户密码】
用户账户: {self.data_dict.get("account")}
操作账户: {self.current_admin_dict.get("account")}
操作IP: {self.getIp()}
操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'''
                TelegramSendMessageTable.insert_one({
                    'sned_state': False,
                    'text': _text,
                    'option_user_account': self.current_admin_dict.get('account'),
                    'option_user_uuid': self.current_admin_dict.get('uuid'),
                    'send_monitor_group': True,
                })
                return self.xtjson.json_result()
        # 清除用户登录限制
        if self.check_permission(CMS_PERMISSION_ALL.adminUserClearLoginLimit):
            if self.action == 'clearLoginLimit':
                key = 'ADMIN_LOGIN_LIMIT_NUM_%s' % self.data_dict.get('account')
                SiteRedis.dele(key)
                self.add_SystemLog(f'清除用户登录错误次数限制，用户账户：{self.data_dict.get("account")}，用户uuid:{self.data_dict.get("uuid")}')
                return self.xtjson.json_result()



class RoleListView(CmsTableViewBase):
    add_url_rules = [['/roleList', 'roleListView']]
    title = '角色列表'
    per_page = 30
    sort = [['create_time', -1]]
    MCLS = RoleTable
    permission = CMS_PERMISSION_ALL.roleMange

    def get_role_code(self):
        while True:
            d = ''
            d += random.choice(string.ascii_uppercase)
            d += random.choice(string.ascii_uppercase)
            for i in range(5):
                d += random.choice(string.ascii_uppercase + string.digits)
            if not self.MCLS.find_one({'role_code': d}):
                return d

    def add_role_data(self):
        name = self.request_data.get('name')
        note = self.request_data.get('note')
        if not name:
            return self.xtjson.json_params_error('缺少数据！')
        _data = {
            'name': name.strip(),
            'note': note.strip(),
            'permissions': [],
            'role_code':self.get_role_code()
        }
        _uuid = self.MCLS.insert_one(_data)
        self.add_SystemLog(f'添加角色信息！角色UUID：{_uuid}')
        return self.xtjson.json_result()

    def edit_role_data(self):
        name = self.request_data.get('name')
        note = self.request_data.get('note')
        if not name:
            return self.xtjson.json_params_error('缺少数据！')
        _data = {
            'name': name.strip(),
            'note': note.strip(),
        }
        self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set':_data})
        self.add_SystemLog(f'编辑角色信息！角色UUID：{self.data_dict.get("uuid")}')
        return self.xtjson.json_result()

    def post_other_way(self):
        if self.action == 'add_role_data':
            return self.add_role_data()

    def post_data_other_way(self):
        if self.action == 'edit_role_data':
            return self.edit_role_data()
        if self.action == 'del':
            if CmsUserTable.count({'role_code': self.data_dict.get('role_code')}):
                return self.xtjson.json_params_error('有用户绑定该角色！不可删除！')
            self.MCLS.delete_one({'_id': self.data_dict.get('_id')})
            self.add_SystemLog(f'删除角色，角色名称：{self.data_dict.get("name")}，角色UUID：{self.data_uuid}',)
            return self.xtjson.json_result()
        if self.action == 'updatePermissions':
            per = self.request_data.get('perCode') or []
            self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {'permissions': per}})
            self.add_SystemLog(f'修改角色权限，角色UUID:{self.data_dict.get("uuid")}', method='POST')
            return self.xtjson.json_result()


