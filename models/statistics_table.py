from . import dbModel

# 商户报表小时统计快照
class merchantFormHourTotalTable(dbModel):
    __tablename__ = 'merchant_form_hour_total_table'
    merchant_uuid = dbModel.StringField('商户UUID', is_index=True)
    mkey = dbModel.StringField('Mkey', is_index=True)
    agentadmin_uuid = dbModel.StringField('代理ID', is_index=True)

    ds_aomunt_total = dbModel.FloatField('代收金额')
    dssxf_aomunt_total = dbModel.FloatField('代收手续费')
    df_aomunt_total = dbModel.FloatField('代付金额')
    dfsxf_aomunt_total = dbModel.FloatField('代付手续费')
    sdxf_aomunt_total = dbModel.FloatField('手动下发金额')
    sdxfsxf_aomunt_total = dbModel.FloatField('手动下发手续费')
    internal_charge_amount = dbModel.FloatField('内部费用金额')
    internal_fee_amount = dbModel.FloatField('内部收费')



# 报表数据缓存
class FormTotalCacheTable(dbModel):
    __tablename__ = 'form_total_cache_table'
    merchant_uuid = dbModel.StringField('商户UUID', is_index=True)
    date = dbModel.StringField('日期', is_index=True)
    data = {}


# 数据统计缓存
class DataTotalCacheTable(dbModel):
    __tablename__ = 'data_total_cache_table'
    merchant_uuid = dbModel.StringField('商户UUID', is_index=True)
    sf_uuid = dbModel.StringField('三方UUID', is_index=True)
    date = dbModel.StringField('日期', is_index=True)

