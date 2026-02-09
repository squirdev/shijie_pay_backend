from . import dbModel



# 三方表
class ThreePartyTable(dbModel):
    __tablename__ = 'three_party_table'
    name = dbModel.StringField('三方名称')
    note = dbModel.StringField('备注', fuzzy_search=True)
    create_time = dbModel.DateTimeField('创建时间')
    country = dbModel.StringField('国家')
    balance_amount = dbModel.FloatField('余额')
    mch_id = dbModel.StringField('上游分配ID')
    mch_secretkey = dbModel.StringField('上游秘钥')
    mch_secretkey2 = dbModel.StringField('上游秘钥')
    mch_login_url = dbModel.StringField('上游商户登陆地址')
    mch_account = dbModel.StringField('上游商户登陆账户')
    mch_password = dbModel.StringField('上游商户登陆密码')
    callback_ip = dbModel.StringField('回调IP')
    module_code = dbModel.StringField('处理模块')
    payout_statu = dbModel.BooleanField('支持代付状态')
    payment_statu = dbModel.BooleanField('支持代收状态')

    update_time = dbModel.DateTimeField('最新修改时间')
    max_consecutive_failures = dbModel.IntegerField('最大连续失败错误')
    min_limit_balance_amount = dbModel.IntegerField('余额最低提醒金额')
    max_limit_balance_amount = dbModel.IntegerField('余额最高提醒金额')

    payout_amount_min = dbModel.FloatField('接单金额最小值')
    payout_amount_max = dbModel.FloatField('接单金额最大值')
    payout_ck_amount_min = dbModel.FloatField('出款金额最小值')
    payout_ck_amount_max = dbModel.FloatField('出款金额最大值')
    payout_daily_limit_count = dbModel.IntegerField('代付单日限制笔数')

    payment_amount_min = dbModel.FloatField('代收接单金额最小值')
    payment_amount_max = dbModel.FloatField('代收接单金额最大值')

    set_rejection_information = dbModel.StringField('配置驳回信息')

    payout_zdzf_statu = dbModel.BooleanField('代付失败自动转发')
    payout_qqsfxd_statu = dbModel.BooleanField('请求三方下单')
    payout_znjdqjdd_statu = dbModel.BooleanField('只能接收接单区间的订单')
    sf_not_callback_close = dbModel.BooleanField('3分钟内三方未回调单子停用')

    @classmethod
    def field_search(cls):
        return ['name', 'note', 'country', 'balance', 'mch_id', 'payout_statu', 'payment_statu']



# 三方代付银行配置
class ThreePartyBankTable(dbModel):
    __tablename__ = 'three_party_bank'
    three_party_uuid = dbModel.StringField('三方uuid', is_index=True)
    bank_uuid = dbModel.StringField('银行UUID', is_index=True)
    bank_code = dbModel.StringField('银行code', is_index=True)
    three_party_bank_code = dbModel.StringField('三方银行code')
    statu = dbModel.BooleanField('开启状态')
    amount_min = dbModel.FloatField('代付接单金额最小值')
    amount_max = dbModel.FloatField('代付接单金额最大值')



# 三方代收配置
class ThreePartyPaymentConfigTable(dbModel):
    __tablename__ = 'three_party_config_table'
    three_party_uuid = dbModel.StringField('三方uuid')
    tunnel_uuid = dbModel.StringField('收款通道类型UUID')
    rate = dbModel.FloatField('费率')
    statu = dbModel.StringField('状态')
    mapping_param = dbModel.StringField('映射参数')
    wallet_type_uuid = dbModel.StringField('钱包类型', is_index=True)
    daily_limit_count = dbModel.IntegerField('单日限制笔数')
    amount_max = dbModel.FloatField('收款最大值')
    amount_min = dbModel.FloatField('收款最小值')
    weight = dbModel.IntegerField('权重值，三方同收款类型下的权重值')



# 三方通道API日志
class ChannelApiLogTable(dbModel):
    __tablename__ = 'channel_api_log_table'
    three_party_api_uuid = dbModel.StringField('接口API uuid',is_index=True)
    three_party_uuid = dbModel.StringField('三方', is_index=True)
    api_type = dbModel.StringField('接口类型', is_index=True)
    request_type = dbModel.StringField('请求方式')
    request_url = dbModel.StringField('请求Url')
    request_ip = dbModel.StringField('请求Ip')
    request_data = dbModel.StringField('请求内容', fuzzy_search=True)
    response_data = dbModel.StringField('响应内容')
    response_code = dbModel.StringField('响应Code')
    error_text= dbModel.StringField('错误原因')
    note= dbModel.StringField('备注')
    order_id = dbModel.StringField('订单号', is_index=True)
    @classmethod
    def field_search(cls):
        return ['channel_uuid', 'order_id', 'api_type', 'request_url', 'request_data', 'request_type']



# 钱包-国家-代付银行配置
class walletCountryPayoutBankTable(dbModel):
    __tablename__ = 'wallet_country_payout_bank_table'
    wallet_type_uuid = dbModel.StringField('钱包', is_index=True)
    country = dbModel.StringField('国家', is_index=True)
    rate = dbModel.FloatField('费率')
    bank_code = dbModel.StringField('银行code', is_index=True)
    bank_uuid = dbModel.StringField('银行uuid', is_index=True)
    update_time = dbModel.DateTimeField('最近修改时间')

    @classmethod
    def field_search(cls):
        return ['wallet_type_uuid', 'country', 'bank_code', 'bank_uuid']


# 商户代付银行
class mchPayoutBankTable(dbModel):
    __tablename__ = 'mch_payout_bank_table'
    merchant_uuid = dbModel.StringField('商户UUID', is_index=True)
    merchant_id = dbModel.StringField('商户ID', is_index=True)
    bank_uuid = dbModel.StringField('银行uuid', is_index=True)
    bank_code = dbModel.StringField('银行code', is_index=True)
    statu = dbModel.BooleanField('状态')
    rate = dbModel.FloatField('费率')
    single_fee_amount = dbModel.FloatField('单笔费用')
    update_time = dbModel.DateTimeField('最近修改时间')
    wallet_type_uuid = dbModel.StringField('钱包UUID', is_index=True)
    country = dbModel.StringField('国家', is_index=True)

    @classmethod
    def field_search(cls):
        return ['wallet_type_uuid', 'country', 'bank_code', 'bank_uuid', 'merchant_id', 'statu', 'country']


# 群信息
class groupsTable(dbModel):
    __tablename__ = 'groups_table'
    group_name = dbModel.StringField('群名称')
    group_id = dbModel.StringField('群id')
    language = dbModel.StringField('语言')



#################################################

# 三方接口列表
class ThreePartyAPiTable(dbModel):
    __tablename__ = 'three_party_apis_table'
    name = dbModel.StringField('名称', is_index=True)
    note = dbModel.StringField('备注')
    three_party_uuid = dbModel.StringField('三方uuid', is_index=True)
    create_time = dbModel.StringField('创建时间')
    country = dbModel.StringField('国家', is_index=True)
    api_type = dbModel.StringField('接口类型', is_index=True)
    statu = dbModel.BooleanField('状态')
    @classmethod
    def field_search(cls):
        return ['name', 'note', 'three_party_uuid', 'country', 'api_type', 'statu']



# 三方API接口配置
class ThreePartyAPiConfigTable(dbModel):
    __tablename__ = 'three_party_apis_config'
    three_party_api_uuid =  dbModel.StringField('接口API uuid',is_index=True)
    api_url = dbModel.StringField('api Url')
    request_method = dbModel.StringField('请求模式')
    encrypt_type = dbModel.StringField('签名加密方式')
    is_null_value_encrypt = dbModel.BooleanField('空值是否参与签名')
    fields_col = [] # 固定字段数组
    header_col = [] # 请求头
    add_fields = [] # 灵活添加字段数组
    return_data = {} # 接口返回信息处理配置


