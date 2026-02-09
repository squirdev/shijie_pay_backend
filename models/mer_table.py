from . import dbModel
from werkzeug.security import generate_password_hash, check_password_hash



# 商戶表
class MerchantTable(dbModel):
    __tablename__ = 'merchant_table'
    merchant_id = dbModel.StringField('商户ID', default=10000, is_index=True)
    merchant_name = dbModel.StringField('商户名称')

    statu = dbModel.BooleanField('状态', is_index=True)
    account = dbModel.StringField('登录账户名', nullable=False, is_index=True)
    password = dbModel.PasswordField('密码', nullable=False)
    note = dbModel.StringField('备注', fuzzy_search=True)
    country = dbModel.StringField('国家', is_index=True)

    test_account = dbModel.BooleanField('测试账户')

    current_login_time = dbModel.DateTimeField('当前登录时间')
    current_login_ip = dbModel.StringField('当前登录IP')
    last_login_time = dbModel.DateTimeField('上次登录时间')
    last_login_ip = dbModel.StringField(u'上次登录IP')
    secret_key = dbModel.StringField('密钥')
    is_deleted = dbModel.StringField('删除', is_index=True)
    login_ip_whitelist = dbModel.StringField('登录IP白名单')
    logoUrl = dbModel.StringField('Logo地址')
    collect_money_switch = dbModel.BooleanField('代收功能')
    paybehalf_switch = dbModel.BooleanField('代付功能')
    paybehalf_max_money = dbModel.IntegerField('代付金额最大值')
    paybehalf_min_money = dbModel.IntegerField('代付金额最小值')
    google_key = dbModel.StringField('谷歌密钥')
    is_clear_token = dbModel.BooleanField('清除登录Token')
    bill_statement_index = dbModel.IntegerField('账单变更索引')

    merchant_classify_uuid = dbModel.StringField('商户分类')
    is_test = dbModel.BooleanField('测试模式')
    is_test_account = dbModel.BooleanField('测试账户')

    payment_rate = dbModel.FloatField('代付利率')
    issued_money_rate = dbModel.FloatField('下发默认利率')
    recharge_money_rate = dbModel.FloatField('内充默认利率')

    telegram_group_id = dbModel.StringField('飞机群ID')
    telegram_balance_group_id = dbModel.StringField('余额查询飞机群ID')
    use_independent_domain = dbModel.BooleanField('使用独立子域名')
    tg_group_review_user = dbModel.StringField('商户飞机群审核人员，一行一个')
    payout_verification_amount = dbModel.IntegerField('代付审核金额')
    balance_reminder = dbModel.IntegerField('余额提醒阈值')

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

    @classmethod
    def field_search(cls):
        return [
            'merchant_id',
            'note',
            'merchant_name',
            'account',
            'create_time',
            'statu',
            'country',
            'balance_amount',
            'wallet_balance',
            'merchant_classify_uuid',
        ]



# 商户子账户
class MerchantSubTable(dbModel):
    __tablename__ = 'merchant_sub_table'
    account_name = dbModel.StringField('账户名称')
    statu = dbModel.BooleanField('状态', is_index=True)
    role_code = dbModel.BooleanField('角色code', is_index=True)
    account = dbModel.StringField('登录账户名', nullable=False, is_index=True)
    password = dbModel.PasswordField('密码', nullable=False)
    note = dbModel.StringField('备注', fuzzy_search=True)
    country = dbModel.StringField('国家', is_index=True)
    merchant_uuid = dbModel.StringField('商户uuid', is_index=True)
    sub_account = dbModel.BooleanField('子账户')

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

    @classmethod
    def field_search(cls):
        return ['account_name', 'statu', 'account', 'password', 'note', 'country']


# 商户角色
class MerchantRoleTable(dbModel):
    __tablename__ = 'merchant_role_table'
    name = dbModel.StringField('角色名称')
    role_code = dbModel.StringField('角色Code')
    note = dbModel.StringField('备注', fuzzy_search=True)
    merchant_uuid = dbModel.StringField('商户uuid', is_index=True)
    permissions = []
    @classmethod
    def field_search(cls):
        return ['name', 'note']


# 商户当天账单累计
class MerchantDayTotalTable(dbModel):
    __tablename__ = 'merchant_day_total_table'
    mkey = dbModel.StringField('原子键', is_index=True, unique=True)
    amount = dbModel.FloatField('金额')


# 商户分类
class MerchantClassifyTable(dbModel):
    __tablename__ = 'merchant_classify_table'
    classify_name = dbModel.StringField('分类名称', is_index=True)
    note = dbModel.StringField('备注', fuzzy_search=True)
    country = dbModel.StringField('国家', is_index=True)

    @classmethod
    def field_search(cls):
        return ['classify_name', 'note', 'country']



# 商户分类通道管理
class MerClassifyTunnelTable(dbModel):
    __tablename__ = 'merclassify_tunnel_table'
    classify_uuid = dbModel.StringField('分类UUID')
    tunnel_uuid = dbModel.StringField('代收通道UUID')
    statu = dbModel.BooleanField('通道状态')
    max_amount = dbModel.IntegerField('代收金额最大值')
    min_amount = dbModel.IntegerField('代收金额最小值')
    rate = dbModel.FloatField('费率')
    tunnel_rate_uuid = dbModel.StringField('通道费率uuid')

    @classmethod
    def field_search(cls):
        return ['tunnel_uuid', 'statu', 'classify_uuid']



# 商户操作日志
class MerchantLogTable(dbModel):
    __tablename__ = 'merchant_log_table'
    user_uuid = dbModel.StringField('用户uuid', is_index=True)
    mch_uuid = dbModel.StringField('商户uuid', is_index=True)
    ip = dbModel.StringField('IP', is_index=True)
    ua = dbModel.StringField('UA')
    address = dbModel.StringField('地理位置')
    note = dbModel.StringField('备注', fuzzy_search=True)
    url_path = dbModel.StringField('请求路径')
    @classmethod
    def field_search(cls):
        return ['ip', 'note', 'create_time']



# 商家通道（废弃）
class MerchantTunnleTable(dbModel):
    __tablename__ = 'merchant_tunnle_table'
    tunnle_name = dbModel.StringField('通道名称')
    tunnle_id = dbModel.StringField('通道id', is_index=True)
    statu = dbModel.BooleanField('状态')
    single_amount_max = dbModel.IntegerField('单笔金额最大')
    single_amount_min = dbModel.IntegerField('单笔金额最小')
    merchant_uuid = dbModel.StringField('商户uuId', is_index=True)
    rate = dbModel.FloatField('利率%')



# 商户资金流水
class MerFundflowTable(dbModel):
    __tablename__ = 'merchant_fundflow_table'
    merchant_uuid = dbModel.StringField('商户UUID', is_index=True)
    merchant_id = dbModel.StringField('商户ID', is_index=True)
    start_balance = dbModel.FloatField('原余额')
    amount = dbModel.IntegerField('金额')

    wallet_type_uuid = dbModel.StringField('钱包类型', is_index=True)
    balance_amount = dbModel.FloatField('普通钱包余额')
    native_balance_amount = dbModel.FloatField('原生钱包余额')
    total_balance = dbModel.FloatField('总余额')

    repay_amount = dbModel.FloatField('手续费')
    note = dbModel.StringField('备注')
    bill_type = dbModel.StringField('账单类型')
    order_id = dbModel.StringField('订单号', is_index=True)
    merchant_order_id = dbModel.StringField('商户订单号', is_index=True)
    bill_statement_index = dbModel.IntegerField('索引', is_index=True)
    @classmethod
    def field_search(cls):
        return ['bill_type', 'order_id', 'merchant_order_id', 'note', 'amount', 'wallet_type_uuid']



# 充值记录
class RechargeMoneyTable(dbModel):
    __tablename__ = 'recharge_money_table'
    operate_user_uuid = dbModel.StringField('操作人员UUID')
    merchant_id = dbModel.StringField('商户id', is_index=True)
    order_id = dbModel.StringField('单号', is_index=True)
    amount = dbModel.FloatField('金额')
    actual_amount = dbModel.FloatField('实际充值金额')
    wallet_type_uuid = dbModel.StringField('钱包类型', is_index=True)
    repay_amount = dbModel.FloatField('手续费')
    note = dbModel.StringField('备注')

    @classmethod
    def field_search(cls):
        return [
            'merchant_id',
            'create_time',
            'wallet_type_uuid',
            'order_id',
        ]



# 扣除记录
class reduceMoneyTable(dbModel):
    __tablename__ = 'reduce_money_table'
    order_id = dbModel.StringField('单号', is_index=True)
    operate_user_uuid = dbModel.StringField('操作人员UUID')
    merchant_id = dbModel.StringField('商户id', is_index=True)
    amount = dbModel.FloatField('金额')
    note = dbModel.StringField('备注', fuzzy_search=True)
    wallet_type_uuid = dbModel.StringField('钱包类型', is_index=True)

    @classmethod
    def field_search(cls):
        return [
            'order_id',
            'merchant_id',
            'create_time',
            'wallet_type_uuid',
        ]



# 商户收款银行
class MerchantBankCardTable(dbModel):
    __tablename__ = 'merchant_bankcard_table'
    bank_uid = dbModel.StringField('银行', is_index=True)
    account = dbModel.StringField('银行卡账户', is_index=True)
    account_username = dbModel.StringField('账户人姓名', is_index=True)
    merchant_uuid = dbModel.StringField('商户uuId', is_index=True)
    note = dbModel.StringField('note')
    delete_flag = dbModel.BooleanField('删除')
    @classmethod
    def field_search(cls):
        return [
            'bank_uid', 'account', 'account_username', 'delete_flag', 'create_time'
        ]


# 提现申请
class WithdrawTable(dbModel):
    __tablename__ = 'withdraw_table'
    order_id = dbModel.StringField('单号', is_index=True)
    merchant_uuid = dbModel.StringField('商户uuId', is_index=True)
    amount = dbModel.IntegerField('金额', is_index=True)
    actual_amount = dbModel.FloatField('实际金额')
    repay_amount = dbModel.FloatField('手续费', is_index=True)
    wallet_type_uuid = dbModel.StringField('钱包类型', is_index=True)
    statu = dbModel.StringField('申请状态')
    bankcard_uuid = dbModel.StringField('银行卡UUID', is_index=True)
    admin_uuid = dbModel.StringField('处理人', is_index=True)
    dealwith_time = dbModel.DateTimeField('处理时间')
    payee_bank = dbModel.StringField('收款银行', is_index=True)
    payee_bankcard = dbModel.StringField('收款银行卡', is_index=True)
    payee_username = dbModel.StringField('收款人姓名', is_index=True)
    @classmethod
    def field_search(cls):
        return [
            'amount',
            'statu',
            'create_time',
            'payee_bank',
            'payee_bankcard',
            'payee_username',
            'wallet_type_uuid',
        ]



# 异常订单
class orderMonitorTable(dbModel):
    __tablename__ = 'order_monitor_table'
    order_id = dbModel.StringField('订单号', is_index=True)
    merchant_id = dbModel.StringField('商户id', is_index=True)
    merchant_order_id = dbModel.StringField('商户订单号', is_index=True)
    order_time = dbModel.DateTimeField('订单时间')
    order_type = dbModel.StringField('订单类型')
    abnormal_type = dbModel.StringField('订单异常类型', is_index=True)
    @classmethod
    def field_search(cls):
        return [
            'order_id',
            'merchant_order_id',
            'order_type',
            'abnormal_type',
            'create_time',
        ]



# 导出数据
class merExportDataModel(dbModel):
    __tablename__ = 'mer_export_data_table'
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



# 钱包类型
class WalletTypesTable(dbModel):
    __tablename__ = 'wallet_types_table'
    name = dbModel.StringField('钱包名称')
    country = dbModel.StringField('国家')
    code = dbModel.StringField('code')
    note = dbModel.StringField('备注')
    @classmethod
    def field_search(cls):
        return ['name', 'country']



# 商户钱包
class MchWalletTable(dbModel):
    __tablename__ = 'mch_wallet_table'
    wallet_type_uuid = dbModel.StringField('钱包UUID', is_index=True)
    mch_uuid = dbModel.StringField('商户uuid', is_index=True)
    balance_amount = dbModel.FloatField('余额')
    freeze_amount = dbModel.FloatField('冻结金额')



# 消费者线程：顺序消费队列日志
class consume_fund_changes_log_table(dbModel):
    __tablename__ = 'consume_fund_changes_log_table'
    bill_type = dbModel.StringField('账单类型', is_index=True)
    order_id = dbModel.StringField('订单号', is_index=True)
    merchant_uuid = dbModel.StringField('商户uuid', is_index=True)
    statu = dbModel.BooleanField('执行状态')
    note = dbModel.StringField('备注')
    amount = dbModel.IntegerField('金额')



