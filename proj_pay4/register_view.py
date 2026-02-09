# -*- coding:utf-8 -*-
from views.cms_views import bp as cms_bp
from views.api_views import bp as api_bp
from views.front_views import bp as front_bp
from views.common_views import bp as common_bp
from views.merchant_view import bp as merchant_bp
from views.common_views.common_view import img_cap

from views.cms_views.cms_view import CmsIndexView, getConstInfoView, TotalDataView, userInfoDataView
from views.cms_views.cms_login import CmsLogin, CmsLoginOut
from views.cms_views.cms_user import RoleListView, UserListView
from views.cms_views.system_view import SystemLogListView, SettingView, ApiLogView, ExportFilesView, ICNCallbackTestView, mgrBrowserListView
from views.cms_views.pay_view import TunnelView, collectionOrderListView, LoseOrderListView, PayCallbackLogView
from views.cms_views.mer_view import (
    MerchantListView, MerchantFundflowView, RechargeMoneyView, reduceMoneyListView, WithdrawListView, MerchantClassifyView, MerchantSubView, MerchantRoleView, MerchantLogView
)
from views.cms_views.channel_view import (
    ChannelApiLogView, ThreePartyListView, walletManageView, mchPayoutBankView, WalletTypesView, TunnelRateView
)
from views.cms_views.payout import PayoutConfigView, payoutOrderView, payoutCallbackLogView, BatchDistributionView
from views.cms_views.security_view import orderMonitorView, payoutOrderCheckView
from views.cms_views.finance_view import MerchantBillFormView, ChannelFormView, MerchantDataTotalView, ThreePartyDataTotalView

from views.api_views.pay_api import (
    PayCallbackApiView, paymentApi, payOrderQuery, payoutApi, payoutQueryApi, payoutCallbackApiView, TestIDNCallbackView, InfoQueryApi, batchDistributionApiView
)
from views.api_views.other_api import UploadApiView, DocVerifyApIView


from views.front_views.front_view import PaySuccessView, TestView

from views.merchant_view.login import MerchantLoginOut, MerchantLogin
from views.merchant_view.index_view import (
    mchTotalDataView, MerchantUserView, MerchantBankCardView, MerchantOrderListView, merPayoutListView, MerFundflowView,
    FileDownload, merFormTotalView, WithdrawApplyView, DataReqView, subMerchantListView, MchRoleListView, getMchConstInfoView
)


CMS_VIEWS = [
    CmsIndexView, getConstInfoView, userInfoDataView,
    CmsLogin, CmsLoginOut,
    RoleListView, UserListView,
    SystemLogListView, SettingView, ApiLogView, ExportFilesView, ICNCallbackTestView, mgrBrowserListView,
    TunnelView, collectionOrderListView, LoseOrderListView, PayCallbackLogView,
    MerchantListView, MerchantFundflowView, RechargeMoneyView, reduceMoneyListView, WithdrawListView, MerchantClassifyView, MerchantSubView, MerchantRoleView, MerchantLogView,
    ChannelApiLogView, ThreePartyListView,
    walletManageView, mchPayoutBankView, WalletTypesView, TunnelRateView,
    PayoutConfigView, payoutOrderView, payoutCallbackLogView, BatchDistributionView,
    orderMonitorView, payoutOrderCheckView,
    MerchantBillFormView, ChannelFormView, TotalDataView, MerchantDataTotalView, ThreePartyDataTotalView
]

API_VIEWS = [
    PayCallbackApiView, paymentApi, payOrderQuery, payoutApi, payoutQueryApi, payoutCallbackApiView, InfoQueryApi,
    TestIDNCallbackView, UploadApiView, batchDistributionApiView, DocVerifyApIView
]

FRONT_VIEWS = [
    PaySuccessView, TestView
]

MERCHANT_VIEWS = [
    MerchantLoginOut, MerchantLogin,
    mchTotalDataView, MerchantUserView, MerchantBankCardView, MerchantOrderListView, merPayoutListView, MerFundflowView, FileDownload, merFormTotalView, WithdrawApplyView,
    DataReqView, subMerchantListView, MchRoleListView, getMchConstInfoView
]

AGENT_VIEWS = [
    # AgentLoginOut, AgentLogin,
    # AgentIndexView,
]


ALL_VIEWS = {
    cms_bp: CMS_VIEWS,
    api_bp: API_VIEWS,
    front_bp: FRONT_VIEWS,
    merchant_bp: MERCHANT_VIEWS,
}


for _bp, vs in ALL_VIEWS.items():
    for view_cls in vs:
        if not hasattr(view_cls, 'add_url_rules'):
            continue
        if not getattr(view_cls, 'add_url_rules'):
            continue
        for rule in view_cls.add_url_rules:
            try:
                _bp.add_url_rule(rule[0], view_func=view_cls.as_view(rule[1]))
            except Exception as e:
                print(f'{view_cls.__name__}  error:', e)
                exit()
