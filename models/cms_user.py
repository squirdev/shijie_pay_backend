# -*- coding: utf-8 -*-
from . import dbModel
from werkzeug.security import generate_password_hash, check_password_hash
from constants import CMS_PERMISSION_ALL, ROlE_ALL



class CmsUserTable(dbModel):
    """CMS-管理员表"""
    __tablename__ = 'cms_user_table'
    id = dbModel.IDField()
    username = dbModel.StringField('姓名', nullable=False, is_index=True)
    account = dbModel.StringField('登录账户名', nullable=False)
    password = dbModel.PasswordField('密码',nullable=False)
    zalo = dbModel.StringField('zalo')
    telephone = dbModel.StringField('电话')
    email = dbModel.StringField('邮箱')
    portrait = dbModel.StringField('头像')
    statu = dbModel.BooleanField('状态', default=True, nullable=False, true_text='正常', false_text='禁用')
    current_login_time = dbModel.DateTimeField('当前登录时间')
    current_login_ip = dbModel.StringField('当前登录IP')
    last_login_time = dbModel.DateTimeField('上次登录时间')
    last_login_ip = dbModel.StringField(u'上次登录IP')
    intro = dbModel.StringField('介绍')
    note = dbModel.StringField('备注', fuzzy_search=True)
    role_code = dbModel.StringField('角色')
    introduce = dbModel.StringField('个人介绍')
    @classmethod
    def field_search(cls):
        return ['statu', 'username', 'account', 'note', 'create_time', 'role_code']

    @property
    def is_superadmin(self):
        if self.role_code == ROlE_ALL.SUPER_ADMIN:
            return True
        return

    def has_permission(self, *args):
        if self.is_superadmin:
            return True
        for p in args:
            if p and p in self.permissions:
                return True
        return False

    @classmethod
    def encry_password(cls, raspwd):
        return generate_password_hash(raspwd)

    @classmethod
    def check_password(cls, pwd, rawpwd):
        """
        :param pwd: 密文
        :param rawpwd: 明文
        """
        return check_password_hash(pwd, rawpwd)



# 管理员角色
class RoleTable(dbModel):
    __tablename__ = 'role_table'
    name = dbModel.StringField('角色名称')
    role_code = dbModel.StringField('角色Code')
    note = dbModel.StringField('备注', fuzzy_search=True)
    permissions = []
    @classmethod
    def field_search(cls):
        return ['name', 'note']


