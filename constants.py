# -*- coding: utf-8 -*-
CMS_USER_SESSION_KEY = 'cms_user_session_@13141152099'
FRONT_USER_SESSION_KEY = 'front_user_session_@13141152099'
MERCHANT_USER_SESSION_KEY = 'merchant_user_session_@13141152099'
AGENT_USER_SESSION_KEY = 'agent_user_session_@13141152099'

MGR_SESSION_VERSION = 'MGR_SESSION_VERSION'
AGENT_SESSION_VERSION = 'AGENT_SESSION_VERSION'
MCH_SESSION_VERSION = 'MCH_SESSION_VERSION'

# 静态文件夹名称
STATIC_FOLDER = 'static'
# 静态文件夹名称
ASSETS_FOLDER = 'assets'
# 私有目录
PRIVATE_FOLDER = 'private'
# 公开目录
PUBLIC_FOLDER = 'public'
# 导出文件夹名称
EXPORT_FOLDER = 'export_data'
# 上传文件夹
UPLOAD_FOLDER = 'upload'
# 备份文件夹
DATA_BACKUP_FOLDER = 'backup'
# 图片文件夹名称
IMAGES_FOLDER = 'images'
# 限制项目文件大小
MAX_CONTENT_LENGTH = 100 * 1024 * 1024

# 图片类型限制
IMAGES_EXTENSIONS = ['png', 'jpeg', 'jpg', 'svg', 'gif']
# 文件类型格式
FIEL_EXTENSIONS = ['txt', 'xlsx', 'csv', 'word', 'doc', 'dot']
# 音频类型格式
AUDIO_EXTENSIONS = ['wav', 'flac', 'ape', 'alac', 'mp3', 'aac', 'vorbis', 'opus']
# 视频类型格式
VIDEO_EXTENSIONS = ['wmv', 'saf', 'rm', 'rmvb', 'mp4', '3gp', 'mov', 'm4v', 'avi', 'dat', 'mkv']
# 项目上传文件限制
ALLOWED_FILENAME_EXTENSIONS = IMAGES_EXTENSIONS + FIEL_EXTENSIONS + AUDIO_EXTENSIONS + VIDEO_EXTENSIONS


GLOBAL_PROJECT_CONFIG = {}


# URL前缀
class URL_PREFIX:
    FRONT_PREFIX = '/'
    API_PREFIX = '/api'
    COMMON_PREFIX = '/common'
    CMS_PREFIX = '/SJP4-padmin'


# 导出状态
class EXPORT_STATU:
    successed = 'successed'
    failed = 'failed'
    ongoing = 'ongoing'
    name_all = (successed, failed, ongoing,)
    name_dict = {
        successed: '导出成功', failed: '导出失败', ongoing: '导出中',
    }


# 编码类型
class CODING_TYPES:
    UTF8 = 'UTF-8'
    GB2312 = 'GB2312'
    GBK = 'GBK'
    GB18030 = 'GB18030'
    name_all = (UTF8, GB2312, GBK, GB18030,)
    name_dict = {UTF8: 'UTF-8', GB2312: 'GB2312', GBK: 'GBK', GB18030: 'GB18030', }


# 角色
class ROlE_ALL:
    SUPER_ADMIN = 'SUPER_ADMIN'
    MCH_SUPER_ADMIN = 'MCH_SUPER_ADMIN'


SUPER_ADMIN_IPS = [
    '47.84.201.155',
]



# CMS权限
class CMS_PERMISSION_ALL:
    # 后台主页
    INDEX_TOTAL_NUMBER_SHOW = 'INDEX_TOTAL_NUMBER_SHOW'

    # 系统用户管理
    adminUserManage = 'adminUserManage'
    adminUserAdd = 'adminUserAdd'
    adminUserEdit = 'adminUserEdit'
    adminUserDel = 'adminUserDel'
    adminUserCatGoogleCode = 'adminUserCatGoogleCode'
    adminUserupdateGoogleCode = 'adminUserupdateGoogleCode'
    adminUserUpdateStatu = 'adminUserUpdateStatu'
    adminUserUpdatePwd = 'adminUserUpdatePwd'
    adminUserClearLoginLimit = 'adminUserClearLoginLimit'
    # 角色列表
    roleMange = 'roleMange'
    systemLogMange = 'systemLogMange'
    systemConfig = 'systemConfig'
    apiLogManage = 'apiLogManage'
    channelApiManage = 'channelApiManage'
    ExportFilesManage = 'ExportFilesManage'
    mgrBrowserList = 'mgrBrowserList'
    mgrBrowserListEdit = 'mgrBrowserListEdit'

    # 代理
    agentList = 'agentList'

    # 商户
    MerchantListManage = 'MerchantListManage'
    MerchantSubManage = 'MerchantSubManage'
    MerchantRole = 'MerchantRole'
    merchantAdd = 'merchantAdd'
    merchantEdit = 'merchantEdit'
    merchantDel = 'merchantDel'
    merchantUpdateStatu = 'merchantUpdateStatu'
    merchantCharge = 'merchantCharge'
    merchantDeduction = 'merchantDeduction'
    merchantCashflow = 'merchantCashflow'
    merchantCashflowExport = 'merchantCashflowExport'
    merchantCatReat = 'merchantCatReat'
    merchantClearLoginToken = 'merchantClearLoginToken'
    merchantCatGoogleCode = 'merchantCatGoogleCode'
    merchantUpdateGoogleCode = 'merchantUpdateGoogleCode'
    merchantUpdateSecretKey = 'merchantUpdateSecretKey'
    merchantCatSecretKey = 'merchantCatSecretKey'
    merchantUpdatePwd = 'merchantUpdatePwd'
    merchantQcdlError = 'merchantQcdlError'

    # 商户日志页面
    MerchantLog = 'MerchantLog'

    # 内充列表
    rechargeMoneyListManage = 'rechargeMoneyListManage'
    rechargeMoneyTotal = 'rechargeMoneyTotal'
    # 扣除列表
    reduceMoneyListManage = 'reduceMoneyListManage'
    reduceMoneyTotal = 'reduceMoneyTotal'
    # 提现申请
    withdrawManage = 'withdrawManage'
    withdrawTotal = 'withdrawTotal'
    withdrawExport = 'withdrawExport'
    withdrawSuccess = 'withdrawSuccess'
    withdrawReject = 'withdrawReject'
    withdrawUpdateNote = 'withdrawUpdateNote'

    # 商户分类
    merchantClassify = 'merchantClassify'
    merchantClassifyAdd = 'merchantClassifyAdd'
    merchantClassifyDel = 'merchantClassifyDel'
    merchantClassifyEdit = 'merchantClassifyEdit'
    merchantClassifyUpdateStatu = 'merchantClassifyUpdateStatu'
    merchantClassifyTdInfo = 'merchantClassifyTdInfo'

    # 通道管理
    threePartyManage = 'threePartyManage'
    threePartyDjxx = 'threePartyDjxx'
    threePartyAdd = 'threePartyAdd'
    threePartyEdit = 'threePartyEdit'
    threePartyDel = 'threePartyDel'
    threePartyUpdateBalance = 'threePartyUpdateBalance'
    threePartyDsDfKz = 'threePartyDsDfKz'
    threePartyPayountYThPz = 'threePartyPayountYThPz'
    threePartyPaymentTdPz = 'threePartyPaymentTdPz'
    threePartyPaymentDsXdTest = 'threePartyPaymentDsXdTest'
    threePartyPaymentDfXdTest = 'threePartyPaymentDfXdTest'
    threePartyCatMy = 'threePartyCatMy'
    threePartyPzBhxx = 'threePartyPzBhxx'
    threePartyDfCallbacksPz = 'threePartyDfCallbacksPz'
    threePartyDfjdpz = 'threePartyDfjdpz'
    threePartyDsCallbacksPz = 'threePartyDsCallbacksPz'

    threePartyPayoutzdzfstatu = 'threePartyPayoutzdzfstatu'
    threePartyPayoutqqsfxdstatu = 'threePartyPayoutqqsfxdstatu'
    threePartyPayoutznjdqjddstatu = 'threePartyPayoutznjdqjddstatu'

    tunnelRateManage = 'tunnelRateManage'
    tunnelRateAdd = 'tunnelRateAdd'
    tunnelRateEdit = 'tunnelRateEdit'
    tunnelRateDel = 'tunnelRateDel'

    # 收款通道类型
    tunnleManage = 'tunnleManage'
    tunnleManageKg = 'tunnleManageKg'
    tunnleManageAdd = 'tunnleManageAdd'
    tunnleManageEdit = 'tunnleManageEdit'
    tunnleManageDel = 'tunnleManageDel'
    tunnleManageQzPz = 'tunnleManageQzPz'
    threePartyApiManage = 'threePartyApiManage'
    threePartyApiConfig = 'threePartyApiConfig'
    # 商户钱包配置
    walletManage = 'walletManage'
    walletEdit = 'walletEdit'
    walletPlXgfl = 'walletPlXgfl'
    walletXgqjfy = 'walletXgqjfy'
    # 商户代付银行
    mchPayoutBankManage = 'mchPayoutBankManage'
    mchPayoutBankPlXgfl = 'mchPayoutBankPlXgfl'
    mchPayoutBankDeit = 'mchPayoutBankDeit'
    mchPayoutBankStatu = 'mchPayoutBankStatu'
    mchPayoutBankFyqjpz = 'mchPayoutBankFyqjpz'
    # 商户钱包类型
    WalletTypes = 'WalletTypes'
    WalletTypesAdd = 'WalletTypesAdd'
    WalletTypesDel = 'WalletTypesDel'
    WalletTypesEdit = 'WalletTypesEdit'

    # 代收列表
    collectionOrderList = 'collectionOrderList'
    paymentTotal = 'paymentTotal'
    paymentExportData = 'paymentExportData'
    paymentQzrk = 'paymentQzrk'
    paymentOrderProcess = 'paymentOrderProcess'
    paymentQueryOrder = 'paymentQueryOrder'
    paymentZzrk = 'paymentZzrk'
    paymentOrderCallback = 'paymentOrderCallback'
    paymentUpdateNote = 'paymentUpdateNote'
    paymentCallbackLog = 'paymentCallbackLog'
    # 掉单列表
    loseOrderManage = 'loseOrderManage'
    loseOrderUpdateNote = 'loseOrderUpdateNote'
    loseOrderClzt = 'loseOrderClzt'
    loseOrderCallbackOrder = 'loseOrderCallbackOrder'
    loseOrderForceIsPay = 'loseOrderForceIsPay'

    payCallbackLog = 'payCallbackLog'
    # 批量提交下发
    batchDistribution = 'batchDistribution'
    batchDistributionExportData = 'batchDistributionExportData'
    batchDistributionAdd = 'batchDistributionAdd'
    batchDistributionTotal = 'batchDistributionTotal'
    batchDistributionReview = 'batchDistributionReview'
    batchDistributionUpdateNote = 'batchDistributionUpdateNote'
    batchDistributionOrderProcess = 'batchDistributionOrderProcess'
    batchDistributionSfxd = 'batchDistributionSfxd'
    batchDistributionJlgl = 'batchDistributionJlgl'

    # 代付列表
    payoutOrderList = 'payoutOrderList'
    payoutExportData = 'payoutExportData'
    payoutTotal = 'payoutTotal'
    payoutCreateOrder = 'payoutCreateOrder'
    payoutReject = 'payoutReject'
    payoutOrderPassing = 'payoutOrderPassing'
    payoutSfcreateOrder = 'payoutSfcreateOrder'
    payoutSfCallbackLog = 'payoutSfCallbackLog'
    payoutQueryOrder = 'payoutQueryOrder'
    payoutOrderCallback = 'payoutOrderCallback'
    payoutCatCallbackLog = 'payoutCatCallbackLog'
    payoutOrderProcess = 'payoutOrderProcess'
    payoutUpdateNote = 'payoutUpdateNote'
    payoutGfkjt = 'payoutGfkjt'
    payoutPlzfsf = 'payoutPlzfsf'

    # 代付回调记录
    payoutCallbackLog = 'payoutCallbackLog'


    # 系统到付配置
    PayoutConfig = 'PayoutConfig'


    # 安全监控
    orderMonitor = 'orderMonitor'
    payoutOrderCheck = 'payoutOrderCheck'

    # 財務管理
    merchantForm = 'merchantForm'
    merchantFormExportData = 'merchantFormExportData'
    mchDataStatistics = 'mchDataStatistics'
    threePartyForm = 'threePartyForm'
    threePartyDataStatistics = 'threePartyDataStatistics'

    sys_all = ()

    name_all = (
        # 后台主页
        INDEX_TOTAL_NUMBER_SHOW,
        # 后台用户列表
        adminUserManage,
        adminUserAdd,
        adminUserEdit,
        adminUserDel,
        adminUserCatGoogleCode,
        adminUserupdateGoogleCode,
        adminUserUpdateStatu,
        adminUserUpdatePwd,
        adminUserClearLoginLimit,


        roleMange,
        systemLogMange,
        systemConfig,
        apiLogManage,
        channelApiManage,
        ExportFilesManage,
        mgrBrowserList,
        mgrBrowserListEdit,

        agentList,

        # 商户列表
        MerchantListManage,
        MerchantSubManage,
        MerchantRole,
        merchantAdd,
        merchantEdit,
        merchantDel,
        merchantUpdateStatu,
        merchantCharge,
        merchantDeduction,
        merchantCashflow,
        merchantCashflowExport,
        merchantCatReat,
        merchantClearLoginToken,
        merchantCatGoogleCode,
        merchantUpdateGoogleCode,
        merchantUpdateSecretKey,
        merchantCatSecretKey,
        merchantUpdatePwd,
        merchantQcdlError,

        # 商户日志
        MerchantLog,

        # 提现申请
        withdrawManage,
        withdrawTotal,
        withdrawExport,
        withdrawSuccess,
        withdrawReject,
        withdrawUpdateNote,

        # 商户分类
        merchantClassify,
        merchantClassifyAdd,
        merchantClassifyDel,
        merchantClassifyEdit,
        merchantClassifyUpdateStatu,
        merchantClassifyTdInfo,

        # 内充列表
        rechargeMoneyListManage,
        rechargeMoneyTotal,
        # 扣除列表
        reduceMoneyListManage,
        reduceMoneyTotal,

        # 通道管理
        threePartyManage,
        threePartyDjxx,
        threePartyAdd,
        threePartyEdit,
        threePartyDel,
        threePartyUpdateBalance,
        threePartyDsDfKz,
        threePartyPayountYThPz,
        threePartyPaymentTdPz,
        threePartyPaymentDsXdTest,
        threePartyPaymentDfXdTest,
        threePartyCatMy,
        threePartyPzBhxx,
        threePartyDfCallbacksPz,
        threePartyDsCallbacksPz,
        threePartyPayoutzdzfstatu,
        threePartyPayoutqqsfxdstatu,
        threePartyPayoutznjdqjddstatu,
        threePartyDfjdpz,

        # 通道费率管理
        tunnelRateManage,
        tunnelRateAdd,
        tunnelRateEdit,
        tunnelRateDel,

        # 代收通道类型
        tunnleManage,
        tunnleManageKg,
        tunnleManageKg,
        tunnleManageAdd,
        tunnleManageEdit,
        tunnleManageDel,
        tunnleManageQzPz,
        # 商户代付银行
        mchPayoutBankManage,
        mchPayoutBankPlXgfl,
        mchPayoutBankDeit,
        mchPayoutBankStatu,
        mchPayoutBankFyqjpz,
        # 商户钱包配置
        walletManage,
        walletEdit,
        walletPlXgfl,
        walletXgqjfy,
        # 商户钱包类型
        WalletTypes,
        WalletTypesAdd,
        WalletTypesDel,
        WalletTypesEdit,
        # 系统代付配置
        PayoutConfig,

        threePartyApiManage,
        threePartyApiConfig,

        # 代收列表
        collectionOrderList,
        paymentTotal,
        paymentExportData,
        paymentQzrk,
        paymentOrderProcess,
        paymentQueryOrder,
        paymentZzrk,
        paymentOrderCallback,
        paymentUpdateNote,
        paymentCallbackLog,
        # 掉单列表
        loseOrderManage,
        loseOrderUpdateNote,
        loseOrderClzt,
        loseOrderCallbackOrder,
        loseOrderForceIsPay,

        payCallbackLog,

        # 代付列表
        payoutOrderList,
        payoutExportData,
        payoutCallbackLog,
        payoutCatCallbackLog,
        payoutTotal,
        payoutCreateOrder,
        payoutReject,
        payoutOrderPassing,
        payoutSfcreateOrder,
        payoutSfCallbackLog,
        payoutQueryOrder,
        payoutOrderCallback,
        payoutOrderProcess,
        payoutUpdateNote,
        payoutGfkjt,
        payoutPlzfsf,

        # 批量提交下发
        batchDistribution,
        batchDistributionAdd,
        batchDistributionTotal,
        batchDistributionReview,
        batchDistributionUpdateNote,
        batchDistributionOrderProcess,
        batchDistributionSfxd,
        batchDistributionJlgl,
        batchDistributionExportData,

        orderMonitor,
        payoutOrderCheck,

        merchantForm,
        merchantFormExportData,
        threePartyForm,
        mchDataStatistics,
        threePartyDataStatistics,
    )

    PER = [
        {"code": INDEX_TOTAL_NUMBER_SHOW, "name": "主页", "parentCode": "", "parentName": "", "permission": []},

        {"code": "channelManageTop", "name": "通道管理", "parentCode": "", "parentName": "", "permission": []},
        {"code": threePartyManage, "name": "三方列表", "parentCode": "channelManageTop", "parentName": "通道管理", "permission": [
            {"code": threePartyDjxx, "name": "查看三方对接信息"},
            {"code": threePartyAdd, "name": "三方添加"},
            {"code": threePartyEdit, "name": "三方编辑"},
            {"code": threePartyDel, "name": "三方删除"},
            {"code": threePartyUpdateBalance, "name": "三方更新余额"},
            {"code": threePartyDsDfKz, "name": "三方代收代付开关"},
            {"code": threePartyPayountYThPz, "name": "三方代付银行配置"},
            {"code": threePartyPaymentTdPz, "name": "三方代收通道配置"},
            {"code": threePartyPaymentDsXdTest, "name": "三方代收下单测试"},
            {"code": threePartyPaymentDfXdTest, "name": "三方代付下单测试"},
            {"code": threePartyCatMy, "name": "三方查看对接密钥"},
            {"code": threePartyPzBhxx, "name": "配置驳回信息"},
            {"code": threePartyDfCallbacksPz, "name": "代付回调配置"},
            {"code": threePartyDsCallbacksPz, "name": "代收回调配置"},
            {"code": threePartyDfjdpz, "name": "接单配置"},

            {"code": threePartyPayoutzdzfstatu, "name": "代付失败自动转发"},
            {"code": threePartyPayoutqqsfxdstatu, "name": "请求三方下单"},
            {"code": threePartyPayoutznjdqjddstatu, "name": "只能接收接单区间的订单"},
        ]},
        {"code": tunnleManage, "name": "系统收款通道", "parentCode": "channelManageTop", "parentName": "通道管理", "permission": [
            {"code": tunnleManageKg, "name": "通道状态开关"},
            {"code": tunnleManageAdd, "name": "通道添加"},
            {"code": tunnleManageEdit, "name": "通道编辑"},
            {"code": tunnleManageDel, "name": "通道删除"},
            {"code": tunnleManageQzPz, "name": "通道权重配置"},
        ]},
        {"code": tunnelRateManage, "name": "通道费率管理", "parentCode": "channelManageTop", "parentName": "通道管理", "permission": [
            {"code": tunnelRateAdd, "name": "添加"},
            {"code": tunnelRateEdit, "name": "编辑"},
            {"code": tunnelRateDel, "name": "删除"},
        ]},
        {"code": mchPayoutBankManage, "name": "商户代付银行", "parentCode": "channelManageTop","parentName": "通道管理", "permission": [
            {"code": mchPayoutBankPlXgfl, "name": "批量修改费率"},
            {"code": mchPayoutBankDeit, "name": "编辑"},
            {"code": mchPayoutBankStatu, "name": "状态调整"},
            {"code": mchPayoutBankFyqjpz, "name": "区间费用配置"},
        ]},
        {"code": walletManage, "name": "商户钱包配置", "parentCode": "channelManageTop", "parentName": "通道管理", "permission": [
            {"code": walletEdit, "name": "编辑"},
            {"code": walletPlXgfl, "name": "批量修改费率"},
            {"code": walletXgqjfy, "name": "修改区间费用"},
        ]},
        {"code": WalletTypes, "name": "商户钱包类型", "parentCode": "channelManageTop", "parentName": "通道管理","permission": [
            {"code": WalletTypesAdd, "name": "添加"},
            {"code": WalletTypesEdit, "name": "编辑"},
            {"code": WalletTypesDel, "name": "删除"},
        ]},
        {"code": PayoutConfig, "name": "系统代付配置", "parentCode": "channelManageTop", "parentName": "通道管理", "permission": [

        ]},

        {"code": "mchlManageTop", "name": "商户管理", "parentCode": "", "parentName": "", "permission": []},
        {"code": MerchantListManage, "name": "商户列表", "parentCode": "mchlManageTop", "parentName": "商户管理",
         "permission": [
             {"code": merchantAdd, "name": "添加", },
             {"code": merchantEdit, "name": "编辑", },
             {"code": merchantUpdateStatu, "name": "状态更新", },
             {"code": merchantCharge, "name": "内充", },
             {"code": merchantDeduction, "name": "扣费", },
             {"code": merchantCashflow, "name": "资金流水", },
             {"code": merchantCashflowExport, "name": "资金流水导出", },
             {"code": merchantCatReat, "name": "查看费率", },
             {"code": merchantClearLoginToken, "name": "清除登录Token", },
             {"code": merchantCatGoogleCode, "name": "查看google码", },
             {"code": merchantUpdateGoogleCode, "name": "更新google码", },
             {"code": merchantUpdateSecretKey, "name": "更新密钥", },
             {"code": merchantCatSecretKey, "name": "查看密钥", },
             {"code": merchantUpdatePwd, "name": "修改密码", },
             {"code": merchantDel, "name": "删除", },
             {"code": MerchantSubManage, "name": "商户子账户", },
             {"code": MerchantRole, "name": "商户子账户角色", },
             {"code": merchantQcdlError, "name": "清除登录错误限制", },
         ]},
        {"code": MerchantLog, "name": "商户日志", "parentCode": "mchlManageTop", "parentName": "商户管理","permission": []},
        {"code": rechargeMoneyListManage, "name": "内充列表权限", "parentCode": "mchlManageTop", "parentName": "商户管理", "permission": [
            {"code": rechargeMoneyTotal, "name": "统计", },
        ]},
        {"code": reduceMoneyListManage, "name": "扣除列表", "parentCode": "mchlManageTop", "parentName": "商户管理", "permission": [
            {"code": reduceMoneyTotal, "name": "统计", },
        ]},
        {"code": withdrawManage, "name": "提现列表", "parentCode": "mchlManageTop", "parentName": "商户管理", "permission": [
            {"code": withdrawTotal, "name": "统计", },
            {"code": withdrawExport, "name": "导出数据", },
            {"code": withdrawSuccess, "name": "通过申请", },
            {"code": withdrawReject, "name": "拒绝申请", },
            {"code": withdrawUpdateNote, "name": "更新备注", },
        ]},
        {"code": merchantClassify, "name": "商户分类管理权限", "parentCode": "mchlManageTop", "parentName": "商户管理", "permission": [
            {"code": merchantClassifyAdd, "name": "添加分类", },
            {"code": merchantClassifyDel, "name": "删除分类", },
            {"code": merchantClassifyEdit, "name": "编辑分类", },
            {"code": merchantClassifyUpdateStatu, "name": "更新状态", },
            {"code": merchantClassifyTdInfo, "name": "编辑通道信息", },
        ]},

        {"code": "orderManageTop", "name": "订单管理", "parentCode": "", "parentName": "", "permission": []},
        {"code": collectionOrderList, "name": "代收列表", "parentCode": "orderManageTop", "parentName": "订单管理", "permission": [
            {"code": paymentTotal, "name": "代收统计", },
            {"code": paymentExportData, "name": "代收导出数据", },
            {"code": paymentQzrk, "name": "强制入款", },
            {"code": paymentOrderProcess, "name": "详细", },
            {"code": paymentQueryOrder, "name": "查询订单", },
            {"code": paymentZzrk, "name": "设置入款", },
            {"code": paymentOrderCallback, "name": "订单回调", },
            {"code": paymentUpdateNote, "name": "更新备注", },
            {"code": paymentCallbackLog, "name": "回调记录", },
        ]},
        {"code": loseOrderManage, "name": "掉单列表", "parentCode": "orderManageTop", "parentName": "订单管理","permission": [
            {"code": loseOrderUpdateNote, "name": "更新备注", },
            {"code": loseOrderClzt, "name": "更新处理状态", },
            {"code": loseOrderCallbackOrder, "name": "回调订单", },
            {"code": loseOrderForceIsPay, "name": "强制入款", },
        ]},
        {"code": payCallbackLog, "name": "代收回调", "parentCode": "orderManageTop", "parentName": "订单管理","permission": []},
        {"code": payoutOrderList, "name": "代付列表", "parentCode": "orderManageTop", "parentName": "订单管理","permission": [
            {"code": payoutCreateOrder, "name": "批量创建订单权限"},
            {"code": payoutExportData, "name": "导出订单数据"},
            {"code": payoutCatCallbackLog, "name": "回调记录"},
            {"code": payoutTotal, "name": "统计"},
            {"code": payoutReject, "name": "驳回订单"},
            {"code": payoutOrderProcess, "name": "订单流程"},
            {"code": payoutOrderPassing, "name": "通过"},
            {"code": payoutSfcreateOrder, "name": "请求三方下单"},
            {"code": payoutSfCallbackLog, "name": "三方回调记录"},
            {"code": payoutQueryOrder, "name": "订单查询"},
            {"code": payoutOrderCallback, "name": "订单回调"},
            {"code": payoutUpdateNote, "name": "更新备注"},
            {"code": payoutGfkjt, "name": "获取三方支付图"},
            {"code": payoutPlzfsf, "name": "批量转发其它三方"},
        ]},
        {"code": payoutCallbackLog, "name": "代付回调", "parentCode": "orderManageTop", "parentName": "订单管理","permission": []},
        {"code": batchDistribution, "name": "批量下发三方", "parentCode": "orderManageTop", "parentName": "订单管理","permission": [
            {"code": batchDistributionAdd, "name": "添加"},
            {"code": batchDistributionTotal, "name": "数据统计"},
            {"code": batchDistributionReview, "name": "批量审核"},
            {"code": batchDistributionUpdateNote, "name": "更新备注"},
            {"code": batchDistributionOrderProcess, "name": "订单流程"},
            {"code": batchDistributionSfxd, "name": "请求三方下单"},
            {"code": batchDistributionJlgl, "name": "积累归零"},
            {"code": batchDistributionExportData, "name": "导出数据"},
        ]},

        {"code": "cwManageTop", "name": "财务管理", "parentCode": "", "parentName": "", "permission": []},
        {"code": merchantForm, "name": "商户报表", "parentCode": "cwManageTop", "parentName": "财务管理","permission": [
            {"code": merchantFormExportData, "name": "导出当前数据"}
        ]},
        {"code": threePartyForm, "name": "三方报表", "parentCode": "cwManageTop", "parentName": "财务管理","permission": []},
        {"code": mchDataStatistics, "name": "商户数据统计", "parentCode": "cwManageTop", "parentName": "财务管理","permission": []},
        {"code": threePartyDataStatistics, "name": "三方数据统计", "parentCode": "cwManageTop", "parentName": "财务管理","permission": []},

        {"code": "aqjkManageTop", "name": "安全监控", "parentCode": "", "parentName": "", "permission": []},
        {"code": orderMonitor, "name": "安全监控", "parentCode": "aqjkManageTop", "parentName": "安全监控","permission": []},
        {"code": payoutOrderCheck, "name": "代付订单检测权限", "parentCode": "aqjkManageTop", "parentName": "安全监控","permission": []},

        {"code": "systeryManager", "name": "系统管理", "parentCode": "", "parentName": "", "permission": []},
        {"code": adminUserManage, "name": "用户列表", "parentCode": "systeryManager", "parentName": "系统管理","permission": [
            {"code": adminUserAdd, "name": "添加"},
            {"code": adminUserEdit, "name": "编辑"},
            {"code": adminUserDel, "name": "删除"},
            {"code": adminUserCatGoogleCode, "name": "查看用户Google码"},
            {"code": adminUserupdateGoogleCode, "name": "更新用户Google码"},
            {"code": adminUserUpdateStatu, "name": "更新状态"},
            {"code": adminUserUpdatePwd, "name": "修改密码"},
            {"code": adminUserClearLoginLimit, "name": "清除登录Token"},
        ]},
        {"code": roleMange, "name": "角色列表", "parentCode": "systeryManager", "parentName": "系统管理","permission": [

        ]},
        {"code": systemLogMange, "name": "操作日志", "parentCode": "systeryManager", "parentName": "系统管理","permission": []},
        {"code": systemConfig, "name": "系统配置", "parentCode": "systeryManager", "parentName": "系统管理","permission": []},
        {"code": ExportFilesManage, "name": "系统导出文件", "parentCode": "systeryManager", "parentName": "系统管理","permission": []},
        {"code": mgrBrowserList, "name": "设备审核列表", "parentCode": "systeryManager", "parentName": "系统管理", "permission": [
            {"code": mgrBrowserListEdit, "name": "编辑"},
        ]},

        {"code": "apiLogManager", "name": "API日志", "parentCode": "", "parentName": "", "permission": []},
        {"code": apiLogManage, "name": "系统API日志", "parentCode": "apiLogManager", "parentName": "API日志", "permission": []},
        {"code": channelApiManage, "name": "通道API日志", "parentCode": "apiLogManager", "parentName": "API日志", "permission": []},

    ]


# 商户端权限
class MCH_PERMISSION_ALL:
    # 后台主页
    INDEX_TOTAL_NUMBER_SHOW = 'INDEX_TOTAL_NUMBER_SHOW'

    # 账户管理
    subMerchantList = 'subMerchantList'
    mchSubAdd = 'mchSubAdd'
    mchSubEdit = 'mchSubEdit'
    mchSubDel = 'mchSubDel'
    CatMchSubGoogleCode = 'CatMchSubGoogleCode'
    UpdateMchSubGoogleCode = 'UpdateMchSubGoogleCode'
    mchSubUpdateStatu = 'mchSubUpdateStatu'
    mchSubUpdatePasswd = 'mchSubUpdatePasswd'
    # 账户角色
    mchRole = 'mchRole'
    mchRoleAdd = 'mchRoleAdd'
    mchRoleEdit = 'mchRoleEdit'
    mchRoleDel = 'mchRoleDel'
    mchRoleUpdatePermissions = 'mchRoleUpdatePermissions'
    # 银行卡
    merchantBankCard = 'merchantBankCard'
    merchantBankCardAdd = 'merchantBankCardAdd'
    merchantBankCardEdit = 'merchantBankCardEdit'
    merchantBankCardDel = 'merchantBankCardDel'

    # 代收订单
    paymentOrder = 'paymentOrder'
    paymentTotal = 'paymentTotal'
    paymentExport = 'paymentExport'

    # 代付订单
    payoutOrder = 'payoutOrder'
    payoutTotal = 'payoutTotal'
    payoutExport = 'payoutExport'

    # 资金流水
    merFundflow = 'merFundflow'
    merFundflowExport = 'merFundflowExport'

    # 数据下载
    merExportData = 'merExportData'
    merExportDataDel = 'merExportDataDel'

    # 商户报表
    merFormTotal = 'merFormTotal'

    # 结算记录
    Withdraw = 'Withdraw'
    WithdrawTotal = 'WithdrawTotal'
    WithdrawExport = 'WithdrawExport'

    per_all = (
        INDEX_TOTAL_NUMBER_SHOW,
        # 账户管理
        subMerchantList,
        mchSubAdd,
        mchSubEdit,
        mchSubDel,
        CatMchSubGoogleCode,
        UpdateMchSubGoogleCode,
        mchSubUpdateStatu,
        mchSubUpdatePasswd,
        # 账户角色
        mchRole,
        mchRoleAdd,
        mchRoleEdit,
        mchRoleDel,
        mchRoleUpdatePermissions,
        # 银行卡
        merchantBankCard,
        merchantBankCardAdd,
        merchantBankCardEdit,
        merchantBankCardDel,
        # 代收订单
        paymentOrder,
        paymentTotal,
        paymentExport,
        # 代付订单
        payoutOrder,
        payoutTotal,
        payoutExport,

        merFundflow,
        merFundflowExport,

        merExportData,
        merExportDataDel,

        Withdraw,
        WithdrawTotal,
        WithdrawExport,
    )
    PER = [
        {"code": INDEX_TOTAL_NUMBER_SHOW, "name": "主页", "parentCode": "", "parentName": "", "permission": []},

        {"code": subMerchantList, "name": "账户管理", "parentCode": "", "parentName": "", "permission": [
            {"code": mchSubAdd, "name": "添加"},
            {"code": mchSubEdit, "name": "编辑"},
            {"code": mchSubDel, "name": "删除"},
            {"code": CatMchSubGoogleCode, "name": "查看用户Google码"},
            {"code": UpdateMchSubGoogleCode, "name": "更新用户Google码"},
            {"code": mchSubUpdateStatu, "name": "更新状态"},
            {"code": mchSubUpdatePasswd, "name": "修改密码"},
        ]},

        {"code": mchRole, "name": "账户角色", "parentCode": "", "parentName": "", "permission": [
            {"code": mchRoleAdd, "name": "添加"},
            {"code": mchRoleEdit, "name": "编辑"},
            {"code": mchRoleDel, "name": "删除"},
            {"code": mchRoleUpdatePermissions, "name": "更新权限"},
        ]},

        {"code": merchantBankCard, "name": "商户银行卡", "parentCode": "", "parentName": "", "permission": [
            {"code": merchantBankCardAdd, "name": "添加"},
            {"code": merchantBankCardEdit, "name": "编辑"},
            {"code": merchantBankCardDel, "name": "删除"},
        ]},

        {"code": paymentOrder, "name": "代收订单", "parentCode": "", "parentName": "", "permission": [
            {"code": paymentTotal, "name": "统计"},
            {"code": paymentExport, "name": "导出"},
        ]},

        {"code": payoutOrder, "name": "代付订单", "parentCode": "", "parentName": "", "permission": [
            {"code": payoutTotal, "name": "统计"},
            {"code": payoutExport, "name": "导出"},
        ]},

        {"code": merFundflow, "name": "资金流水", "parentCode": "", "parentName": "", "permission": [
            {"code": merFundflowExport, "name": "导出"},
        ]},

        {"code": merExportData, "name": "数据下载", "parentCode": "", "parentName": "", "permission": [
            {"code": merExportDataDel, "name": "删除"},
        ]},

        {"code": merFormTotal, "name": "商户报表", "parentCode": "", "parentName": "", "permission": [
        ]},

        {"code": Withdraw, "name": "结算记录", "parentCode": "", "parentName": "", "permission": [
            {"code": WithdrawTotal, "name": "统计"},
            {"code": WithdrawExport, "name": "导出"},
        ]},

    ]


# 操作日志类型
class OPERATION_LOG_TYPES:
    LOGIN = 'login'
    OUTLOG = 'outlog'
    ADD = 'add'
    DEL = 'del'
    UPDATE = 'update'
    ACCESS = 'access'
    ONLINE = 'online'
    BEBUSY = 'bebusy'
    OFFLINE = 'offline'
    name_arr = (LOGIN, OUTLOG, ADD, DEL, UPDATE, ACCESS, ONLINE, BEBUSY, OFFLINE)
    name_dict = {
        LOGIN: '登录成功',
        OUTLOG: '退出登录',
        ADD: '添加数据',
        DEL: '删除数据',
        UPDATE: '更新数据',
        ACCESS: '访问页面',
    }


class CallbackState:
    '''
    回调状态
    '''
    SUCCESS = 'success'
    FAILED = 'failed'
    PROGRESS = 'progress'
    NOT_CALLEDBACK = 'not_calledback'
    TIME_OUT_NOT_CALLEDBACK = 'time_out_not_calledback'
    name_arr = (SUCCESS, FAILED, NOT_CALLEDBACK)
    name_dict = {
        FAILED: '失败',
        SUCCESS: '成功',
        PROGRESS: '回调中',
        NOT_CALLEDBACK: '未回调',
        TIME_OUT_NOT_CALLEDBACK: '超时未回调',
    }


class CallbankType:
    '''
    回调类型
    '''
    MANUAL = 'manual'
    AUTOMATIC = 'automatic'
    name_arr = (MANUAL, AUTOMATIC)
    name_dict = {
        MANUAL: '手动',
        AUTOMATIC: '自动',
    }


class reviewStatus:
    military_core = 'military_core'
    unknown_core = 'unknown_core'
    autonomous_laboratory = 'autonomous_laboratory'
    reject = 'reject'
    name_arr = (military_core, unknown_core, autonomous_laboratory, reject)
    name_dict = {
        military_core: "未审核",
        unknown_core: "已审核",
        autonomous_laboratory: "已自动审核",
        reject: "拒绝",
    }



class unusualTypes:
    '''
    异常类型
    '''
    # 重复
    REPEAT = 'repeat'
    # 实付不一致
    DIFFERENT = 'different'
    # 没订单
    NOT_NUMBER = 'not_number'
    # 收到订单未回调
    NOT_CALLEDBACK = 'not_calledback'
    # 收款卡与绑定卡不一致
    BANKCARD_DIFFERENT = 'bankcard_different'


# 支付通道
class PAY_METHODS:
    BANKQR = 'BANKQR'
    ZALOQR = 'ZALOQR'
    MOMOQR = 'VNMOMO'
    VIETTELQR = 'VIETTELQR'
    MOMO2QR = 'MOMO2QR'
    ZALO2QR = 'ZALO2QR'
    VIETTEL2QR = 'VIETTEL2QR'
    BANK2QR = 'BANK2QR'
    GGCARD = 'GGCARD'
    GGCARD2 = 'GGCARD2'
    USDT = 'USDT'
    name_arr = (BANKQR, ZALOQR, MOMOQR, VIETTELQR, MOMO2QR, ZALO2QR, VIETTEL2QR, BANK2QR, GGCARD, GGCARD2, USDT)
    name_dict = {
        BANKQR: '收银台(BANKQR)',
        ZALOQR: '扫码到卡(ZALO)',
        MOMOQR: '扫码到卡(MOMO)',
        VIETTELQR: '扫码到卡(Viettel)',
        GGCARD: '刮刮卡直接提交数据',
        GGCARD2: '刮刮卡收银台',
        BANK2QR: '卡转卡(BANKQR)',
        MOMO2QR: '原生h5跳转(MOMO)',
        ZALO2QR: '原生h5跳转(ZALO)',
        VIETTEL2QR: '原生h5跳转(Viettel)',
        USDT: 'USDT',
    }


# 账单流水类型
class BILL_STATEMEN_TYPES:
    INCOME_ORDER = 'income_order'
    INCOME_ORDER_GOBACK = 'incomeOrder_goback'
    RECHARGE = 'recharge'
    REDUCE = 'reduce'
    SETTLEMENT = 'settlement'
    GOBACK_SETTLEMENT = 'gobackSettlEment'
    PAY_PAYOUT = 'pay_payout'
    PAY_BEHALF_GOBACK = 'payBehalf_goback'
    name_arr = (
    INCOME_ORDER, PAY_PAYOUT, RECHARGE, SETTLEMENT, GOBACK_SETTLEMENT, REDUCE, INCOME_ORDER_GOBACK, PAY_BEHALF_GOBACK)
    name_dict = {
        INCOME_ORDER: '代收',
        RECHARGE: '内充',
        SETTLEMENT: '结算',
        REDUCE: '减金额',
        GOBACK_SETTLEMENT: '退回结算',
        PAY_PAYOUT: "代付",
        PAY_BEHALF_GOBACK: "代付退回",
        INCOME_ORDER_GOBACK: "代收退回",
    }


# 项目计数器Key
class AtomCountKeys:
    # 代收计数器
    R_DS = 'R_DS'
    # 代付计数器
    Y_DF = 'Y_DF'


class PAY_STATUS:
    ispay = 'ispay'
    notpay = 'notpay'
    pay_timeout = 'pay_timeout'
    pay_failed = 'pay_failed'
    pay_reject = 'pay_reject'
    paying = 'paying'
    name_arr = (ispay, notpay, pay_timeout, pay_failed, pay_reject, paying)
    name_dict = {
        ispay: '已支付',
        notpay: '未支付',
        pay_timeout: '支付超时',
        pay_failed: '支付失败',
        pay_reject: '驳回支付',
        paying: '支付中',
    }


class REQUEST_METHOD:
    GET = 'get'
    POST = 'post'
    name_all = (GET, POST)
    name_dict = {
        GET: 'GET',
        POST: 'POST',
    }


# API类型
class ThreepartyApiTypes:
    payment = 'payment'
    payout = 'payout'
    payment_check_order = 'payment_check_order'
    payout_check_order = 'payout_check_order'
    get_balance = 'get_balance'
    name_all = (payment, payout, payout_check_order, payment_check_order, get_balance)
    name_dict = {
        payment: "代收",
        payout: "代付",
        payment_check_order: "代收查单",
        payout_check_order: "代付查单",
        get_balance: "余额查询",
    }


# 加密类型
class EncryptTypes:
    not_encrypt = 'not_encrypt'
    md5 = 'md5'
    name_all = (not_encrypt, md5)
    name_dict = {
        not_encrypt: "不加密",
        md5: "md5",
    }


# 参数类型
class fieldTypes:
    Int = 'int'
    String = 'string'
    Float = 'float'


# 人工检测
class ManualVerificationTypes:
    Unverified = 'Unverified'
    Verified = 'Verified'
    VerificationFailed = 'VerificationFailed'
    name_all = (Unverified, Verified, VerificationFailed)
    name_dict = {
        Unverified: '未验证',
        Verified: '已验证',
        VerificationFailed: '验证未通过',
    }


# 余额API固定参数
class BalanceAmountApiParames:
    mch_id = 'mch_id'
    sign = 'sign'
    name_all = (mch_id, sign)
    name_dict = {
        mch_id: "上游分配ID",
        sign: "签名",
    }


# 代收API固定参数
class PaymentParames:
    mch_id = 'mch_id'
    amount = 'amount'
    pay_type = 'pay_type'
    mch_order_id = 'mch_order_id'
    notifyurl = 'notifyurl'
    callbackurl = 'callbackurl'
    sign = 'sign'
    name_all = (mch_id, amount, pay_type, mch_order_id, notifyurl, callbackurl)
    name_dict = {
        mch_id: "上游分配ID",
        amount: "订单金额",
        pay_type: "收款类型",
        mch_order_id: "订单号",
        notifyurl: "回调地址",
        callbackurl: "支付成功后跳转到该页面",
        sign: "签名",
    }


# 代收API查单固定参数
class PaymentCheckOrderParames:
    mch_id = 'mch_id'
    mch_order_id = 'mch_order_id'
    sign = 'sign'
    name_all = (mch_id, mch_order_id)
    name_dict = {
        mch_id: "上游分配ID",
        mch_order_id: "订单号",
        sign: "签名",
    }


# 代付API固定参数
class PayoutParames:
    mch_id = 'mch_id'
    mch_order_id = 'mch_order_id'
    back_code = 'back_code'
    bank_owner = 'bank_owner'
    account_number = 'account_number'
    amount = 'amount'
    notifyurl = 'notifyurl'
    sign = 'sign'
    name_all = (mch_id, mch_order_id, back_code, bank_owner, account_number, amount, notifyurl, sign)
    name_dict = {
        mch_id: "上游分配ID",
        mch_order_id: "订单号",
        back_code: "银行类型",
        bank_owner: "收款人姓名",
        account_number: "收款账号",
        amount: "订单金额",
        notifyurl: "回调地址",
        sign: "签名",
    }


# 代收查单固定参数
class PayouttCheckOrderParames:
    mch_id = 'mch_id'
    mch_order_id = 'mch_order_id'
    sign = 'sign'
    name_all = (mch_id, mch_order_id)
    name_dict = {
        mch_id: "上游分配ID",
        mch_order_id: "订单号",
        sign: "签名",
    }


# 代收回调参数配置
class PaymentCallbacksParames:
    mch_id = 'mch_id'
    order_id = 'order_id'
    remark = 'remark'
    opstate = 'opstate'
    amount = 'amount'
    info = 'info'
    sign = 'sign'
    name_all = (mch_id, order_id, opstate, remark, amount, sign, info)
    name_dict = {
        mch_id: "上游分配ID",
        amount: "交易金额",
        opstate: "交易状态",
        remark: "回调携带参数，不为空的时候要参与签名",
        sign: "签名",
        info: "备注",
    }


# 代收回调参数配置
class PayoutCallbacksParames:
    mch_id = 'mch_id'
    order_id = 'order_id'
    remark = 'remark'
    opstate = 'opstate'
    amount = 'amount'
    info = 'info'
    sign = 'sign'
    name_all = (mch_id, order_id, opstate, remark, amount, sign, info)
    name_dict = {
        mch_id: "上游分配ID",
        amount: "交易金额",
        opstate: "交易状态",
        remark: "回调携带参数，不为空的时候要参与签名",
        info: "备注",
        sign: "签名",
    }


# 三方下单状态
class SF_CREATE_ORDER_STATU:
    not_create = 'not_create'
    create_progress = 'create_progress'
    create_success = 'create_success'
    create_fail = 'create_fail'
    name_all = (not_create, create_success, create_fail)
    name_dict = {
        not_create: "未下单",
        create_progress: "下单中",
        create_success: "下单成功",
        create_fail: "下单失败",
    }


class CHANNEL_API_TYPES:
    # 代付下单
    CREATE_PAY = 'CREATE_PAY'
    # 代付下单-携带支付信息
    CREATE_PAY_INFO = 'CREATE_PAY_INFO'
    # 查询订单
    PAY_ORDER_INFO = 'PAY_ORDER_INFO'
    # 渠道API状态
    CHABBEL_STATUS = 'CHABBEL_STATUS'
    # balance 查询余额
    BALANCE = 'BALANCE'
    # 代付订单回调
    PAY_CALLBACK = 'PAY_CALLBACK'
    name_arr = (CREATE_PAY, CREATE_PAY_INFO, PAY_ORDER_INFO, CHABBEL_STATUS, BALANCE, PAY_CALLBACK)
    name_dict = {
        CREATE_PAY: "代付-下单",
        CREATE_PAY_INFO: "代付下单-携带支付信息",
        PAY_ORDER_INFO: "查询订单",
        CHABBEL_STATUS: "渠道API状态",
        BALANCE: "查询余额",
        PAY_CALLBACK: "代付订单回调",
    }


# 结算申请状态
class WITHDRAW_STATUS:
    review = 'review'
    reject = 'reject'
    success = 'success'
    name_arr = (review, reject, success)
    name_dict = {
        review: '待审核',
        reject: '拒绝',
        success: '成功',
    }


# 订单类型
class OrderTypes:
    payment = 'payment'
    payout = 'payout'
    name_all = (payment, payout)
    name_dict = {
        payment: '代收',
        payout: '代付',
    }


# 订单异常类型
class OrderAbnormalTypes:
    payout_zfsb_wt = 'payout_zfsb_wt'
    payout_zfsb_ct = 'payout_zfsb_ct'
    payout_wk = 'payout_wk'
    payout_ck = 'payout_ck'

    payment_wa = 'payment_wa'
    payment_ca = 'payment_ca'
    payment_sa = 'payment_sa'
    name_all = (payout_zfsb_wt, payout_zfsb_ct, payout_wk, payout_ck, payment_wa, payment_ca, payment_sa)
    name_dict = {
        payout_zfsb_wt: '支付失败未退费',
        payout_zfsb_ct: '支付失败重复退费',
        payout_wk: '未扣费',
        payout_ck: '重复扣费',
        payment_wa: '支付成功未添加金额',
        payment_ca: '支付成功重复添加金额',
        payment_sa: '支付失败添加金额',
    }


# api类型
class ApiNames:
    Payoutt = 'payout'
    name_all = (Payoutt,)


# 刮刮卡充值通道
class rechargeTypes:
    Viettel = 'Viettel'
    Mobifone = 'Mobifone'
    Vinaphone = 'Vinaphone'
    Vietnamobile = 'Vietnamobile'
    name_all = (Viettel, Mobifone, Vinaphone, Vietnamobile)
    name_dict = {
        Viettel: "Viettel",
        Mobifone: "Mobifone",
        Vinaphone: "Vinaphone",
        Vietnamobile: "Vietnamobile",
    }


class COUNTRYS:
    ID = 'ID'   # Indonesia
    PH = 'PH'   # Philippines
    VN = 'VN'   # Vietnam
    MM = 'MM'   # Myanmar
    IN = 'IN'   # India
    name_all = (ID, PH, VN, MM, IN)
    # 国家
    COUNTRY_DICT = {
        'ID': {
            "name": "印度尼西亚",
            "code": "ID",
            "countryName": "Indonesian Rupiah",
            "countryCode": "IDR",
            "flag": "https://flagcdn.com/id.svg",
        },
        'PH': {
            "name": "菲律宾",
            "code": "PH",
            "countryName": "Philippine Peso",
            "countryCode": "PHP",
            "flag": "https://flagcdn.com/ph.svg",
        },
        'VN': {
            "name": "越南",
            "code": "VN",
            "countryName": "Vietnamese Dongh",
            "countryCode": "VND",
            "flag": "https://flagcdn.com/vn.svg",
        },
        'MM': {
            "name": "缅甸",
            "code": "MM",
            "countryName": "Myanmar Kyat",
            "countryCode": "MMK",
            "flag": "https://flagcdn.com/mm.svg",
        },
        'IN': {
            "name": "印度",
            "code": "IN",
            "countryName": "Indian Rupee",
            "countryCode": "INR",
            "flag": "https://flagcdn.com/in.svg",
        },
    }

# 菲律宾银行信息
PH_BANKS = [
    {"name": "GCash", "code": "GCash"},
    {"name": "PayMaya", "code": "maya"},
    {"name": "QueenCityDevelopmentBank,Inc.", "code": "QCDF"},
    {"name": "RizalCommercialBankingCorp.", "code": "rcbc"},
    {"name": "Metrobank", "code": "mb"},
    {"name": "ProducersSavingsBank", "code": "PSCO"},
    {"name": "OwnBank", "code": "OWNB"},
    {"name": "BancoLaguna,Inc./SeabankPhilippines,Inc.", "code": "LAUI"},
    {"name": "G-XchangeInc./GCash", "code": "GXCH"},
    {"name": "ZybiTechInc./JuanCash", "code": "GW_ZTI"},
    {"name": "WealthDevelopmentBank", "code": "GW_WDB"},
    {"name": "UCPBSavingsBank", "code": "GW_USB"},
    {"name": "UNObank", "code": "GW_UNO"},
    {"name": "USSCMoneyServices", "code": "GW_UMS"},
    {"name": "UnionDigitalBank", "code": "GW_UDB"},
    {"name": "UnitedCoconutPlantersBank", "code": "GW_UCPB"},
    {"name": "UnionBankofthePhilippines", "code": "GW_UBP"},
    {"name": "TraxionPay/DigiCOOP/COOPNET", "code": "GW_TPI"},
    {"name": "TonikBank", "code": "GW_TDB"},
    {"name": "TayoCash", "code": "GW_TCI"},
    {"name": "SunSavingsBank,Inc.", "code": "GW_SSB"},
    {"name": "Starpay", "code": "GW_SPY"},
    {"name": "ShopeePay", "code": "GW_SPP"},
    {"name": "SpeedyPay/eMangoPay", "code": "GW_SPI"},
    {"name": "CARDSMEBank", "code": "GW_SME"},
    {"name": "SecurityBankCorporation", "code": "GW_SEC"},
    {"name": "Seabank", "code": "GW_SEA"},
    {"name": "StandardCharteredBank", "code": "GW_SCB"},
    {"name": "SterlingBankofAsia,Inc(ASavingsBank)", "code": "GW_SBA"},
    {"name": "RCBC/DiskarTech", "code": "GW_RCI"},
    {"name": "RobinsonsBankCorporation", "code": "GW_RBN"},
    {"name": "RuralBankofGuinobatan/Asenso", "code": "GW_RBG"},
    {"name": "QuezonCapitalRuralBank", "code": "GW_QRB"},
    {"name": "Queenbank", "code": "GW_QCB"},
    {"name": "VeteransBank", "code": "GW_PVB"},
    {"name": "PhilippineTrustCompany", "code": "GW_PTC"},
    {"name": "PhilippineSavingsBank", "code": "GW_PSB"},
    {"name": "ProducersBank", "code": "GW_PRB"},
    {"name": "PalawanPay", "code": "GW_PPS"},
    {"name": "MayaPhilippines,Inc./MayaWallet", "code": "GW_PPI"},
    {"name": "PNBSavingsBank", "code": "GW_PNS"},
    {"name": "PhilippineNationalBank(PNB)", "code": "GW_PNB"},
    {"name": "PDAX", "code": "GW_PDX"},
    {"name": "PhilippineBankofCommunications", "code": "GW_PBC"},
    {"name": "PhilippineBusinessBank,Inc.,ASavingsBank", "code": "GW_PBB"},
    {"name": "PacificAceSavingsBank", "code": "GW_PAS"},
    {"name": "PartnerRuralBank(Cotabato),Inc.", "code": "GW_PAR"},
    {"name": "OmniPay,Inc.", "code": "GW_OPI"},
    {"name": "BDONetworkBank", "code": "GW_ONB"},
    {"name": "Netbank", "code": "GW_NBK"},
    {"name": "MayaBank,Inc.", "code": "GW_MYA"},
    {"name": "MalayanBankSavingsandMortgageBank,Inc.", "code": "GW_MSB"},
    {"name": "MaybankPhilippines,Inc.", "code": "GW_MPI"},
    {"name": "MetropolitanBankandTrustCo.", "code": "GW_MET"},
    {"name": "MindanaoConsolidatedCoopBank", "code": "GW_MCB"},
    {"name": "LegazpiSavingsBank", "code": "GW_LSB"},
    {"name": "LuzonDevelopmentBank", "code": "GW_LDB"},
    {"name": "LandBankofThePhilippines", "code": "GW_LBP"},
    {"name": "I-Remit/iCASH", "code": "GW_IRI"},
    {"name": "Infoserve/Nationlink", "code": "GW_IEM"},
    {"name": "ISLABank(AThriftBank),Inc.", "code": "GW_IBI"},
    {"name": "GoTymeBank", "code": "GW_GOT"},
    {"name": "GrabPay", "code": "GW_GBY"},
    {"name": "EastWestRuralBank/Komo", "code": "GW_EWR"},
    {"name": "EastWestBankingCorporation", "code": "GW_EWB"},
    {"name": "EntrepreneurRuralBank,Inc./ENTRP", "code": "GW_ERB"},
    {"name": "EquicomSavingsBank,Inc.", "code": "GW_EQB"},
    {"name": "DCPay/COINS.PH", "code": "GW_DCP"},
    {"name": "DCPayPhilippinesInc.", "code": "GW_DCP"},
    {"name": "DevelopmentBankofthePhilippines", "code": "GW_DBP"},
    {"name": "DungganonBank(AMicrofinanceRuralBank),Inc.", "code": "GW_DBI"},
    {"name": "CARDBankInc.", "code": "GW_CRD"},
    {"name": "CIMBPhilippines,Inc.", "code": "GW_CPI"},
    {"name": "CamaligBank", "code": "GW_CMG"},
    {"name": "CebuanaLhuillierBank/CebuanaXpress", "code": "GW_CLB"},
    {"name": "CISBayadCenter/Bayad", "code": "GW_CIS"},
    {"name": "CTBCBank(Philippines)Corporation", "code": "GW_CCB"},
    {"name": "ChinaBankSavings,Inc.", "code": "GW_CBS"},
    {"name": "CantilanBank", "code": "GW_CBI"},
    {"name": "ChinaBankingCorporation", "code": "GW_CBC"},
    {"name": "BPI/BPIFamilySavingsBank", "code": "GW_BPI"},
    {"name": "BankofCommerce", "code": "GW_BOC"},
    {"name": "BangkoMabuhay", "code": "GW_BMB"},
    {"name": "BanKo,ASubsidiaryofBPI", "code": "GW_BGB"},
    {"name": "BDOUnibank,Inc.", "code": "GW_BDO"},
    {"name": "BankofChina", "code": "GW_BCH"},
    {"name": "AsiaUnitedBankCorporation", "code": "GW_AUB"},
    {"name": "Alipay/LazadaWallet", "code": "GW_APY"},
    {"name": "AllBank(AThriftBank),Inc.", "code": "GW_ALB"},
    {"name": "GpayNetworkPh,Inc./GrabPay", "code": "GHP"},
    {"name": "DumagueteCityDevelopmentBank", "code": "DCDE"},
    {"name": "CARDMRI", "code": "CAM"},
    {"name": "BinangonanRuralBank/BRBDigital", "code": "BIU"},
    {"name": "BananaFintech/BananaPay", "code": "BFB"},
    {"name": "ChinaBankSavings", "code": "cbs"},
    {"name": "BancoDeOroUnibank,Inc(BDO)", "code": "bdoui"},
    {"name": "BankOfThePhilippineIslands(BPI)", "code": "botpi"},
    {"name": "MAYABUSINESS", "code": "GW_MBS"},
]


# 钱包类型
class WALLET_TYPES:
    ordinary_wallet = 'ordinary_wallet'
    native_wallet = 'native_wallet'
    name_all = (ordinary_wallet, native_wallet)
    name_dict = {
        ordinary_wallet: '普通钱包',
        native_wallet: '原生钱包',
    }



class TelegramMsgTypes:
    mer_recharge = 'mer_recharge'
    mch_reduceMoney = 'mch_reduceMoney'

    payment_timeout = 'payment_timeout'
    payment_callbank_fail = 'payment_callbank_fail'
    mer_update_api_ip_whitelist = 'mer_update_api_ip_whitelist'
    mer_update_login_whitelist = 'mer_update_login_whitelist'

    cat_cms_user_google_qrcode = 'cat_cms_user_google_qrcode'
    update_cms_user_google_qrcode = 'update_cms_user_google_qrcode'
    cat_mer_user_google_qrcode = 'cat_mer_user_google_qrcode'
    update_mer_user_google_qrcode = 'update_mer_user_google_qrcode'


    name_all = (
        mer_recharge, payment_timeout, payment_callbank_fail,
        mer_update_api_ip_whitelist, mer_update_login_whitelist,
        cat_cms_user_google_qrcode, update_cms_user_google_qrcode,
        mch_reduceMoney,
    )
    name_dict = {
        mer_recharge: "商户充值",
        mch_reduceMoney: "商户扣款",

        payment_timeout: "代收订单超时",
        payment_callbank_fail: "代收回调失败",
        mer_update_api_ip_whitelist: "商户API白名单修改",
        mer_update_login_whitelist: "商户登陆白名单修改",

        cat_cms_user_google_qrcode: "查看用户Google验证码",
        update_cms_user_google_qrcode: "更新用户Google验证码",
        cat_mer_user_google_qrcode: "查看商户Google验证码",
        update_mer_user_google_qrcode: "更新商户Google验证码",

    }


# 掉单类型
class loseOrderTypes:
    InconsistentAmounts = 'InconsistentAmounts'
    timeoutOrder = 'timeoutOrder'
    notCallback = 'notCallback'
    name_all = (InconsistentAmounts,timeoutOrder,notCallback)
    name_dict = {
        InconsistentAmounts: "回调支付金额与订单金额不一致",
        timeoutOrder: "超时订单",
        notCallback: "订单已支付，未回调成功",
    }

# 三方订单支付状态
class SfOrderPayStatus:
    ispay = 'ispay'
    notpay = 'notpay'
    pay_failed = 'pay_failed'
    paying = 'paying'
    not_exist = 'not_exist'

    name_arr = (ispay, notpay, pay_failed, paying, not_exist)
    name_dict = {
        ispay: '已支付',
        notpay: '未支付',
        pay_failed: '支付失败',
        paying: '支付中',
        not_exist: '订单不存在',
    }

