from constants import ManualVerificationTypes
from . import dbModel



# 代付配置
class payountConfigTable(dbModel):
    __tablename__ = 'payount_config'
    payount_statu = dbModel.BooleanField('代付功能开关')
    check_aname_switch = dbModel.BooleanField('代付检测姓名功能开关')

    vn_maintain_bankcodes = dbModel.StringField('越南-代付银行维护设置')
    vn_payount_statu = dbModel.BooleanField('越南-代付功能开关')

    ph_maintain_bankcodes = dbModel.StringField('菲律宾-代付银行维护设置')
    ph_payount_statu = dbModel.BooleanField('菲律宾-代付功能开关')

    batch_payout_amount_limit = dbModel.IntegerField('批量下发金额限制')
    # 商户下发收费区间范围
    fisbursed_amount_interval = [{'amount_min': 0, 'amount_max': 0, 'amount': 0}]



# 代付订单
class payoutOrderTable(dbModel):
    __tablename__ = 'payout_order_table'
    order_id = dbModel.StringField('订单号', is_index=True)
    merchant_id = dbModel.StringField('商户id', is_index=True)
    merchant_order_id = dbModel.StringField('商户订单号', is_index=True)
    channel_order_id = dbModel.StringField('三方订单号', is_index=True)
    wallet_type_uuid = dbModel.StringField('钱包类型', is_index=True)

    payee_bank_code = dbModel.StringField('收款银行Code', is_index=True)
    payee_account = dbModel.StringField('收款银行卡号', is_index=True)
    payee_owner = dbModel.StringField('收款人')

    repay_amount = dbModel.FloatField('手续费', is_index=True)
    order_amount = dbModel.IntegerField('订单金额', is_index=True)
    actual_amount = dbModel.IntegerField('实际支付金额', is_index=True)
    order_time = dbModel.DateTimeField('订单时间', nullable=False)
    pay_statu = dbModel.StringField('支付状态', is_index=True)

    dealwith_time = dbModel.DateTimeField('处理时间')

    callback_statu = dbModel.StringField('回调状态', is_index=True)
    callback_time = dbModel.DateTimeField('回调时间')
    callback_url = dbModel.StringField('回调地址')
    callback_type = dbModel.StringField('回调类型', is_index=True)

    pay_time = dbModel.DateTimeField('支付时间')
    bank_memo = dbModel.StringField('附言')
    force_ispay = dbModel.BooleanField('强制支付')
    processor_uid = dbModel.StringField('处理人', is_index=True)
    out_money_userid = dbModel.StringField('出款人', is_index=True)
    payqrcode_url = dbModel.StringField('支付码')

    channel_callback_statu = dbModel.BooleanField('三方回调状态')
    channel_callback_amount = dbModel.FloatField('三方回调金额')
    channel_callback_time = dbModel.DateTimeField('三方回调s时间')
    is_manual_check = dbModel.BooleanField('手动向三方验证订单')
    tp_create_order_statu = dbModel.StringField('三方下单状态')

    payout_channel_uuid = dbModel.StringField('三方代付通道 uuid',is_index=True)
    three_party_uuid = dbModel.StringField('三方 uuid',is_index=True)
    country = dbModel.StringField('国家', is_index=True)
    three_party_create_order = dbModel.BooleanField('是否向三方下单')
    is_test_order = dbModel.StringField('测试订单', is_index=True)
    sf_create_error_msg = dbModel.StringField('三方下单失败原因')
    automatic_rejection = dbModel.BooleanField('自动驳回')
    rejection_msg = dbModel.StringField('驳回信息')
    timeout_callback = dbModel.BooleanField('支付超时需要回调订单')
    manual_verification_type = dbModel.StringField('审核状态',is_index=True)

    @classmethod
    def field_search(cls):
        return [
            'order_id',
            'merchant_id',
            'merchant_order_id',
            'receive_bank_code',
            'receive_account',
            'receive_owner',
            'order_amount',
            'order_time',
            'callback_type',
            'pay_time',
            'bank_memo',
            'pay_statu',
            'processor_uid',
            'out_money_userid',
            'callback_time',
            'check_aname_state',
            'tp_create_order_statu',
            'wallet_type_uuid',
            'channel_order_id',
            'three_party_uuid',
            'channel_callback_statu',
        ]


# 订单流程
class payoutOrderProcessTable(dbModel):
    __tablename__ = 'payout_order_process_table'
    order_id = dbModel.StringField('订单号', is_index=True)
    text = dbModel.StringField('文本')


# 回调记录
class payoutCallbackLogTable(dbModel):
    __tablename__ = 'payout_callback_log_table'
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
            'order_uuid',
            'order_id',
            'statu',
            'create_time',
            'order_id',
            'request_text',
            'callback_type',
        ]


# 批量下发三方
class BatchDistributionTable(dbModel):
    __tablename__ = 'batch_distribution_table'
    order_id = dbModel.StringField('订单号', is_index=True)
    channel_order_id = dbModel.StringField('三方订单号', is_index=True)
    three_party_uuid = dbModel.StringField('三方 uuid',is_index=True)
    pay_statu = dbModel.StringField('支付状态', is_index=True)
    country = dbModel.StringField('国家', is_index=True)

    order_amount = dbModel.IntegerField('订单金额', is_index=True)
    payee_bank_code = dbModel.StringField('收款银行Code', is_index=True)
    payee_account = dbModel.StringField('收款银行卡号', is_index=True)
    payee_owner = dbModel.StringField('收款人')
    processor_uuid = dbModel.StringField('处理人', is_index=True)

    channel_callback_statu = dbModel.BooleanField('三方回调状态')
    channel_callback_amount = dbModel.FloatField('三方回调金额')
    channel_callback_time = dbModel.DateTimeField('三方回调时间')
    tp_create_order_statu = dbModel.BooleanField('三方下单状态')
    payout_error_msg = dbModel.StringField('三方支付失败原因')
    sf_create_error_msg = dbModel.StringField('三方下单失败原因')

    three_party_create_order = dbModel.BooleanField('是否向三方下单')
    note = dbModel.StringField('备注', fuzzy_search=True)
    review_status = dbModel.BooleanField('审核状态')
    scientist_uuid = dbModel.StringField('审核人', is_index=True)

    @classmethod
    def field_search(cls):
        return ['order_id', 'create_time', 'pay_statu', 'three_party_uuid', 'processor_uuid', 'review_status', 'scientist_uuid']


# 批量下发三方-号码出款金额累计
class cumulativeWithdrawalAmountTable(dbModel):
    __tablename__ = 'cumulative_withdrawal_amount_table'
    payee_account = dbModel.StringField('卡号', is_index=True)
    total_payout_amount = dbModel.FloatField('出款金额')


