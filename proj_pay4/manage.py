# -*- coding: utf-8 -*-
import sys, datetime
sys.path.append('/www/shijiepay_BE')
from proj_pay4.config import PROJ_CONFIG
from create_app import create_app
app = create_app(PROJ_CONFIG)
from modules.command_mod.init_cmd import mainFunc
from constants import GLOBAL_PROJECT_CONFIG, ThreepartyApiTypes, PAY_STATUS, CallbackState, OrderTypes
from models.pay_table import CollectionOrderTable
from modules.view_helpres.view_func import callback_payOrder




@mainFunc.command()
def test():
    import json
    from models.mer_table import MerchantTable, MerchantSubTable, MerchantLogTable
    from modules.view_helpres.total_func import MerchantForm, MerFundflowTable
    from models.statistics_table import FormTotalCacheTable
    from models.payout_table import payoutOrderTable
    from constants import SF_CREATE_ORDER_STATU


if __name__ == '__main__':
    mainFunc()
