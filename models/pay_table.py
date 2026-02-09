from . import dbModel


# 收款通道类型
class TunnelTable(dbModel):
    __tablename__ = 'tunnel_table'
    tunnel_name = dbModel.StringField('通道名称')
    code = dbModel.StringField('编码')
    note = dbModel.StringField('备注', fuzzy_search=True)
    tunnel_statu = dbModel.BooleanField('通道状态')
    country = dbModel.StringField('国家')
    @classmethod
    def field_search(cls):
        return ['tunnel_name', 'code', 'tunnel_statu', 'country', 'note']


# 收款通道费率设置类型
class TunnelRateTable(dbModel):
    __tablename__ = 'tunnel_rate_table'
    name = dbModel.StringField('名称')
    tunnel_uuid = dbModel.StringField('通道uuid')
    country = dbModel.StringField('国家')
    rate = dbModel.FloatField('费率')
    @classmethod
    def field_search(cls):
        return ['name', 'tunnel_uuid', 'country']



# 银行表
class BankTable(dbModel):
    __tablename__ = 'back_table'
    name = dbModel.StringField('银行名称', is_index=True)
    shortName = dbModel.StringField('银行简称', is_index=True)
    code = dbModel.StringField('银行代码', is_index=True)
    bin = dbModel.StringField('银行编码')
    logo = dbModel.StringField('logo')
    local_logo = dbModel.StringField('logo本地地址')
    statu = dbModel.BooleanField('状态')
    country = dbModel.StringField('国家',is_index=True)
    @classmethod
    def field_search(cls):
        return [
            'statu', 'name', 'code'
        ]


# 代收订单
class CollectionOrderTable(dbModel):
    __tablename__ = 'collection_order_table'
    order_id = dbModel.StringField('订单号', is_index=True, unique=True)
    channel_order_id = dbModel.StringField('三方订单号', is_index=True)
    merchant_id = dbModel.StringField('商户id', is_index=True)
    merchant_order_id = dbModel.StringField('商户订单号', is_index=True)
    repay_amount = dbModel.FloatField('手续费')
    order_amount = dbModel.IntegerField('订单金额')
    actual_amount = dbModel.IntegerField('实际支付金额')
    order_time = dbModel.DateTimeField('订单时间', nullable=False)
    pay_statu = dbModel.StringField('支付状态', is_index=True)

    tunnel_uuid = dbModel.StringField('支付类型通道', is_index=True)
    payment_channel_uuid = dbModel.StringField('代收通道', is_index=True)
    three_party_uuid = dbModel.StringField('三方UUID', is_index=True)

    back_url = dbModel.StringField('跳转Url')
    bank_memo = dbModel.StringField('附言', fuzzy_search=True)
    pay_time = dbModel.DateTimeField('支付时间')
    force_ispay = dbModel.BooleanField('强制入款')
    note = dbModel.StringField('备注', fuzzy_search=True)

    setup_deposit = dbModel.BooleanField('设置入款')

    is_lose = dbModel.BooleanField('是否掉单')
    lose_type = dbModel.StringField('掉单类型',is_index=True)
    lose_dealwith_statu = dbModel.BooleanField('掉单处理状态')
    lose_reason = dbModel.StringField('掉单原因', fuzzy_search=True)
    lose_note = dbModel.StringField('掉单备注', fuzzy_search=True)
    lose_dealwith_time = dbModel.DateTimeField('掉单处理时间')

    callback_statu = dbModel.StringField('回调状态', is_index=True)
    callback_time = dbModel.DateTimeField('回调时间')
    callback_url = dbModel.StringField('回调地址')
    callback_type = dbModel.StringField('回调类型', is_index=True)

    payee_account = dbModel.StringField('收款银行卡账户')
    payee_username = dbModel.StringField('收款人姓名')
    bank_code = dbModel.StringField('银行code')
    mathe = dbModel.StringField('刮刮卡mathe')
    seri = dbModel.StringField('刮刮卡seri', is_index=True)
    recharge_type_uuid = dbModel.StringField('刮刮卡充值通道UUID')

    payqrcode_url = dbModel.StringField('支付码Url')
    pay_url = dbModel.StringField('支付Url')

    channel_callback_statu = dbModel.BooleanField('三方回调状态')
    channel_callback_amount = dbModel.FloatField('三方回调金额')
    channel_callback_time = dbModel.DateTimeField('三方回调时间')
    is_manual_check = dbModel.BooleanField('手动向三方验证订单')
    wallet_type_uuid = dbModel.StringField('钱包类型', is_index=True)
    is_test = dbModel.StringField('测试订单', is_index=True)
    country = dbModel.StringField('国家', is_index=True)
    timeout_callback = dbModel.BooleanField('支付超时需要回调订单')

    @classmethod
    def field_search(cls):
        return [
            'pay_statu', 'order_id', 'merchant_id', 'merchant_order_id',
            'pay_statu', 'callback_type', 'callback_statu', 'lose_reason', 'lose_dealwith_statu', 'lose_dealwith_time', 'wallet_type_uuid', 'three_party_uuid',
            'channel_order_id', 'country', 'note'
        ]


# 代收订单信息表
class CollectionOrderInfoTable(dbModel):
    __tablename__ = 'collection_order_info_table'
    order_id = dbModel.StringField('订单号', is_index=True)
    payqrcode = dbModel.StringField('支付码')



# 代收订单流程
class paymentOrderProcessTable(dbModel):
    __tablename__ = 'payment_order_process_table'
    order_id = dbModel.StringField('订单号', is_index=True)
    text = dbModel.StringField('文本')



# 代收回调记录
class PayCallbackLogTable(dbModel):
    __tablename__ = 'pay_callback_log_table'
    order_uuid = dbModel.StringField('订单uuid', is_index=True)
    order_id = dbModel.StringField('订单order_id', is_index=True)
    merchant_uuid = dbModel.StringField('商户uuid')
    request_text = dbModel.StringField('请求内容')
    affidavit_text = dbModel.StringField('加签原文')
    callback_url = dbModel.StringField('回调地址')
    response_code = dbModel.IntegerField('响应code')
    response_text = dbModel.StringField('响应内容', fuzzy_search=True)
    statu = dbModel.BooleanField('状态')
    note = dbModel.StringField('备注', fuzzy_search=True)
    callback_type = dbModel.StringField('回调类型')
    admin_uuid = dbModel.StringField('手动回调操作人')
    @classmethod
    def field_search(cls):
        return [
            'order_id',
            'statu',
            'create_time',
            'order_id',
            'request_text',
            'callback_type',
        ]




