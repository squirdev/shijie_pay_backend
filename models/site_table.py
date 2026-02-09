from . import dbModel


# 网站配置
class SiteConfigTable(dbModel):
    __tablename__ = 'site_config_table'
    project_name = dbModel.StringField('项目名', nullable=False)
    secret_key = dbModel.StringField('项目秘钥', nullable=False)
    cms_prefix = dbModel.StringField('CMS登录目录', nullable=False)
    max_filesize = dbModel.IntegerField('项目最大文件限制/KB')
    cms_text = dbModel.StringField('后台名称')
    cms_icon = dbModel.StringField('后台ICON图标')
    front_domain = dbModel.StringField('网站前端域名', nullable=False)
    cms_domain = dbModel.StringField('网站后台域名', nullable=False)
    site_name = dbModel.StringField('网站名称')
    site_logo = dbModel.StringField('网站logo')

    # 网站功能
    site_statu = dbModel.BooleanField('网站状态', default=0, true_text='已开启', false_text='已关闭')
    cms_captcha = dbModel.BooleanField('CMS登录图片验证码', default=0, true_text='已开启', false_text='已关闭')
    cms_log_save_time = dbModel.IntegerField('CMS操作日志保存时间/天')
    front_log_save_time = dbModel.IntegerField('前端日志保存时间/天')
    site_domain = dbModel.StringField('网站域名')

    cms_login_ip_whitelist = dbModel.StringField('后台登陆ip白名单')
    login_google_verify_statu = dbModel.BooleanField('谷歌登录验证开关')

    merchant_session_validity = dbModel.IntegerField('商户端登陆SESSION有效期')
    cms_session_validity = dbModel.IntegerField('运营端登陆SESSION有效期')

    mch_domain = dbModel.StringField('商户端域名')
    api_domain = dbModel.StringField('接口域名')
    payout_timeout_callbank = dbModel.BooleanField('代付超时自动回调')
    payment_timeout_callbank = dbModel.BooleanField('代收超时自动回调')

# 系统日志
class SystemLogTable(dbModel):
    __tablename__ = 'system_log_table'
    user_uuid = dbModel.StringField('用户uuid', is_index=True)
    state_code = dbModel.IntegerField('状态码')
    ip = dbModel.StringField('请求IP')
    url_path = dbModel.StringField('请求路径')
    note = dbModel.StringField('备注', fuzzy_search=True)
    method = dbModel.StringField('请求方式')

    @classmethod
    def field_search(cls):
        return [
            'ip',
            'url_path',
            'note',
            'method',
        ]


# 垃圾收集
class TrashCollectionTable(dbModel):
    __tablename__ = 'trash_collection_table'
    original_table_name = dbModel.StringField('原始表名', is_index=True)
    del_time = dbModel.DateTimeField('删除时间')


# 导出数据
class ExportDataModel(dbModel):
    __tablename__ = 'export_data_table'
    uuid = dbModel.UUIDField()
    filename = dbModel.StringField('文件名', nullable=False, is_index=True)
    path = dbModel.StringField('文件路径', nullable=False)
    file_size = dbModel.IntegerField('文件大小(KB)', nullable=False)
    total = dbModel.IntegerField('数据量', nullable=False)
    out_count = dbModel.IntegerField('已导出')
    statu = dbModel.DictField('导出状态', is_index=True)
    note = dbModel.StringField('备注')
    user_uuid = dbModel.StringField('商户UUID', is_index=True)

    @classmethod
    def field_search(cls):
        return ['statu', 'filename', 'create_time', 'note', 'user_uuid']


# 项目计数器表
class AtomCountTable(dbModel):
    __tablename__ = 'atom_count_table'
    mkey = dbModel.StringField('原子键', is_index=True, unique=True)
    number = dbModel.IntegerField('计数')


# API请求日志
class ApiRequestLogTable(dbModel):
    __tablename__ = 'api_request_log_table'
    ip = dbModel.StringField('IP', is_index=True)
    request_method = dbModel.StringField('请求模式')
    request_data = dbModel.StringField('请求内容', fuzzy_search=True)
    response_code = dbModel.IntegerField('响应状态')
    response_text = dbModel.StringField('响应内容')
    url_path = dbModel.StringField('请求路径', fuzzy_search=True)

    @classmethod
    def field_search(cls):
        return [
            'ip',
            'request_method',
            'request_data',
            'response_code',
            'response_text',
            'url_path',
            'create_time',
        ]


# 项目订单原子性操作
class AtomKeyTable(dbModel):
    __tablename__ = 'atom_ket_table'
    mkey = dbModel.StringField('原子键', is_index=True, unique=True)


#项目缓存数据
class cacheDataTable(dbModel):
    __tablename__ = 'cache_data_table'
    mkey = dbModel.StringField('Mkey', is_index=True, unique=True)


# 刷新token黑名单
class TokenBlacklistTable(dbModel):
    __tablename__ = 'token_blacklist_table'
    token = dbModel.StringField('token', is_index=True)
    account = dbModel.StringField('账户', is_index=True)


# Tg信息
class TelegramSendMessageTable(dbModel):
    __tablename__ = 'telegram_send_message_table'
    order_id = dbModel.StringField('订单ID', is_index=True)
    order_type = dbModel.StringField('订单类型', is_index=True)
    sned_state = dbModel.BooleanField('发送状态')
    note = dbModel.StringField('备注')
    ip = dbModel.StringField('操作ip')
    option_user_account = dbModel.StringField('操作人账户')
    option_user_uuid = dbModel.StringField('操作人账户UUID')
    msg_type = dbModel.StringField('消息类型', is_index=True)
    send_monitor_group = dbModel.BooleanField('监控群')
    send_mch_group = dbModel.BooleanField('商户群')



# 浏览器审核
class mgrBrowserTables(dbModel):
    __tablename__ = 'mgr_browser_tables'
    account = dbModel.StringField('申请账户', is_index=True)
    browser_fingerprint = dbModel.StringField('浏览器指纹')
    browser_info = dbModel.StringField('浏览器信息')
    review_statu = dbModel.StringField('审核状态')
    verification_code = dbModel.StringField('验证码')
    note = dbModel.StringField('备注', fuzzy_search=True)
    @classmethod
    def field_search(cls):
        return [
            'account',
            'browser_fingerprint',
            'review_statu',
            'note',
        ]

