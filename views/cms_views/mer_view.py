import time, random, shortuuid, datetime, os, threading, json, string
from openpyxl import Workbook
from flask import request, abort, current_app, g
from .cms_base import CmsTableViewBase, CmsFormViewBase
from constants import (
    CMS_PERMISSION_ALL, BILL_STATEMEN_TYPES, WITHDRAW_STATUS, EXPORT_STATU, ASSETS_FOLDER, EXPORT_FOLDER, COUNTRYS, TelegramMsgTypes
)
from models.mer_table import (
    MerchantTable, MerchantTunnleTable, RechargeMoneyTable, MerFundflowTable,
    reduceMoneyTable, MerchantLogTable, MerchantBankCardTable, WithdrawTable,
    MerchantClassifyTable, MerClassifyTunnelTable, WalletTypesTable, MchWalletTable, MerchantSubTable, MerchantRoleTable
)
from models.third_party_table import (
    walletCountryPayoutBankTable, ThreePartyTable, ThreePartyPaymentConfigTable, mchPayoutBankTable
)
from common_utils.utils_funcs import encry_md5, PagingCLS, generate_unique_number
from models.pay_table import CollectionOrderTable, TunnelTable, BankTable, TunnelRateTable
from modules.site_mod.google_verify import GooleVerifyCls
from modules.view_helpres.view_func import system_generate_unique_order_id, mch_consume_fund_changes
from models.cms_user import CmsUserTable
from models.site_table import ExportDataModel
from modules.view_helpres.total_func import MgrTotalCls
from common_utils import xtjson
from models.site_table import TelegramSendMessageTable
from common_utils.lqredis import SiteRedis


# 商户分类
class MerchantClassifyView(CmsTableViewBase):
    add_url_rules = [['/merchantClassify', 'merchantClassify']]
    title = '商户分类'
    per_page = 30
    sort = [['create_time', -1]]
    MCLS = MerchantClassifyTable
    # MCLS = MerClassifyTunnelTable
    permission = CMS_PERMISSION_ALL.merchantClassify

    def get_filter_dict(self):
        fff = {}
        return fff

    def update_result_data(self):
        tunnel_rate_datas = []
        for data in TunnelRateTable.find_many({}):
            tunnel_rate_datas.append({
                'tunnel_rate_uuid': data.get('uuid'),
                'name': data.get('name'),
                'country': data.get('country'),
                'rate': data.get('rate') or 0,
            })
        return {'tunnel_rate_datas':tunnel_rate_datas}

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        for data in all_datas:
            mt_datas1 = MerClassifyTunnelTable.find_many({
                'classify_uuid': data.get('uuid'),
            })
            mt_datas2 = []
            for mt_data in mt_datas1:
                tdata = TunnelTable.find_one({'uuid': mt_data.get('tunnel_uuid')}) or {}
                tunnel_rate_data = TunnelRateTable.find_one({'uuid': mt_data.get('tunnel_rate_uuid')}) or {}
                mt_datas2.append({
                    'mt_uuid': mt_data.get('uuid'),
                    'tunnel_uuid': tdata.get('uuid'),
                    'code': tdata.get('code'),
                    'tunnel_name': tdata.get('tunnel_name'),
                    'min_amount': mt_data.get('min_amount'),
                    'max_amount': mt_data.get('max_amount'),
                    'tunnel_rate_uuid': mt_data.get('tunnel_rate_uuid'),
                    'statu': True if mt_data.get('statu') else False,
                    'rate': tunnel_rate_data.get('rate') or 0,
                })
            data['mt_datas'] = mt_datas2
            datas.append(data)
        self.context['all_datas'] = datas

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.merchantClassifyAdd):
            if self.action == 'add_classify_data':
                classify_name = self.request_data.get('classify_name')
                note = self.request_data.get('note')
                country = self.request_data.get('country')
                if not classify_name or not country:
                    return self.xtjson.json_params_error('缺少数据！')
                if self.MCLS.find_one({'classify_name': classify_name.strip()}):
                    return self.xtjson.json_params_error('分类名称已存在！')
                _data = {
                    'classify_name': classify_name,
                    'note': note,
                    'country': country,
                }
                c_uuid = MerchantClassifyTable.insert_one(_data)
                tdatas = TunnelTable.find_many({'country': country}) or []
                for tdata in tdatas:
                    _data = {
                        'classify_uuid': c_uuid,
                        'tunnel_uuid': tdata.get('uuid'),
                        'statu': False,
                        'max_amount': 0,
                        'min_amount': 0,
                        'rate': 0,
                    }
                    MerClassifyTunnelTable.insert_one(_data)
                self.add_SystemLog(f'添加商户分类！名称：{classify_name.strip()}')
                return self.xtjson.json_result()

    def post_data_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.merchantClassifyAdd):
            # 复制并新建分类
            if self.action == 'copyNewMchClassifyData':
                mclass_data = MerchantClassifyTable.find_one({'uuid': self.data_dict.get('classify_uuid')}) or {}
                if not mclass_data:
                    return self.xtjson.json_params_error('分类信息不存在！')

                name = self.request_data.get('name')
                _data = {
                    'country': mclass_data.get('country'),
                    'classify_name': name,
                }
                new_data_uuid = MerchantClassifyTable.insert_one(_data)
                _ttl = {'country': mclass_data.get('country')}
                tdatas = TunnelTable.find_many(_ttl)
                for tdata in tdatas:
                    _datas1 = MerClassifyTunnelTable.find_one({'classify_uuid': mclass_data.get('uuid'), 'tunnel_uuid': tdata.get('uuid')}) or {}
                    MerClassifyTunnelTable.insert_one({
                        'classify_uuid': new_data_uuid,
                        'tunnel_uuid': tdata.get('uuid'),
                        'statu': True if _datas1.get('statu') else False,
                        'min_amount': _datas1.get('min_amount') or 0,
                        'max_amount': _datas1.get('max_amount') or 0,
                    })
                self.add_SystemLog(f'复制并新建商户分类！复制分类的名称：{mclass_data.get("classify_name")}，新建分类的名称：{name}')
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.merchantClassifyEdit):
            # 编辑信息
            if self.action == 'editChannelInfo':
                classify_name = self.request_data.get('classify_name')
                note = self.request_data.get('note')
                if not classify_name:
                    return self.xtjson.json_params_error('缺少数据！')
                if self.MCLS.find_one({'classify_name': classify_name.strip()}):
                    return self.xtjson.json_params_error('分类名称已存在！')
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {
                    'classify_name': classify_name,
                    'note': note,
                }})
                _text = f'更新:商户分类信息！数据uuid：{self.data_uuid}'
                self.add_SystemLog(_text)
                return xtjson.json_result()
        # if self.check_permission(CMS_PERMISSION_ALL.merchantClassifyDel):
        #     # 删除分类
        #     if self.action == 'delClassify':
        #         if MerchantTable.find_one({'merchant_classify_uuid': self.data_uuid}):
        #             return self.xtjson.json_params_error('有商户绑定当前分类禁止删除！')
        #         classify_uuid = self.data_dict.get('classify_uuid')
        #         mclass_data = MerchantClassifyTable.find_one({'uuid': self.data_dict.get('classify_uuid')}) or {}
        #         self.MCLS.delete_many({'classify_uuid': classify_uuid})
        #         MerchantClassifyTable.delete_one({'uuid': classify_uuid})
        #         self.add_SystemLog(f'删除商户分类！分类名称：{mclass_data.get("name")}')
        #         return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.merchantClassifyTdInfo):
            if self.action == 'get_tunnel_rate_datas':
                trt_datas = TunnelRateTable.find_many({
                    'country': self.data_dict.get('country'),
                })
                trt_datas1 = []
                for trt_data in trt_datas:
                    trt_datas1.append({
                        'uuid': trt_data.get('uuid'),
                        'name': trt_data.get('name'),
                        'country': trt_data.get('country'),
                        'tunnel_uuid': trt_data.get('tunnel_uuid'),
                    })
                return self.xtjson.json_result(data=trt_datas1)
            if self.action == 'editClassifyTdInfo':
                datas = self.request_data.get('datas') or []
                if not datas:
                    return self.xtjson.json_params_error('数据为空！')
                _datas = []
                for data in datas:
                    try:
                        min_amount = data.get('min_amount') or 0
                        max_amount = data.get('max_amount') or 0
                        min_amount = int(min_amount)
                        max_amount = int(max_amount)
                        if min_amount > max_amount:
                            return self.xtjson.json_params_error('金额最小值不能大于最大值！')
                        tunnel_rate_uuid = data.get('tunnel_rate_uuid')
                        statu = True if data.get('statu') else False
                        if statu and not tunnel_rate_uuid:
                            return self.xtjson.json_params_error('未选择费率')
                    except:
                        return self.xtjson.json_params_error('金额存在错误！')
                    _datas.append({
                        'mt_uuid': data.get('mt_uuid'),
                        'min_amount': min_amount,
                        'max_amount': max_amount,
                        'tunnel_rate_uuid': tunnel_rate_uuid,
                        'statu': statu,
                    })
                for data in _datas:
                    MerClassifyTunnelTable.update_one({'uuid': data.get('mt_uuid')}, {'$set': data})
                self.add_SystemLog(f'编辑商户分类通道数据！')
                return self.xtjson.json_result()


# 商户列表
class MerchantListView(CmsTableViewBase):
    add_url_rules = [['/merchantList', 'MerchantListView']]
    title = '商户列表'
    per_page = 30
    sort = [['create_time', -1]]
    MCLS = MerchantTable
    permission = CMS_PERMISSION_ALL.MerchantListManage

    def get_filter_dict(self):
        fff = {
            'is_deleted': False
        }
        return fff

    def update_result_data(self):
        mch_classify_ls = MerchantClassifyTable.find_many({}) or []
        mch_classify_datas = []
        for data in mch_classify_ls:
            mch_classify_datas.append({
                'uuid': data.get('uuid'),
                'classify_name': data.get('classify_name'),
                'country': data.get('country'),
            })
        return {'mch_domain': self.site_data.get('mch_domain') or '', 'mch_classify_datas': mch_classify_datas}

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        for data in all_datas:
            if 'secret_key' in data:
                data['secret_key'] = ''
            merchant_classify_data = MerchantClassifyTable.find_one({'uuid': data.get('merchant_classify_uuid')}) or {}
            data['merchant_classify_name'] = merchant_classify_data.get('name')

            wwdatas = MchWalletTable.find_many({'mch_uuid': data.get('uuid')}) or []
            wallet_datas = []
            for wdata in wwdatas:
                wallet_data = WalletTypesTable.find_one({'uuid': wdata.get('wallet_type_uuid')}) or {}
                wallet_datas.append({
                    'uuid': wallet_data.get('uuid'),
                    'name': wallet_data.get('name'),
                    'balance_amount': wdata.get('balance_amount'),
                    'freeze_amount': wdata.get('freeze_amount'),
                })

            data['wallet_datas'] = wallet_datas
            datas.append(data)
        self.context['all_datas'] = datas

    def generate_merchant_id(self):
        while True:
            time.sleep(0.1)
            year_suffix = datetime.datetime.now().strftime("%y")  # 获取年份后两位，例如 2025 -> "25"
            random_part = str(random.randint(0, 99999999)).zfill(8)  # 生成 8 位随机数字，不足补 0
            _dd = year_suffix + random_part
            if len(_dd) != 10:
                continue
            if self.MCLS.find_one({'merchant_id': _dd}):
                continue
            return _dd

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.merchantAdd):
            if self.action == 'add_merchant_data':
                account = self.request_data.get('account')
                merchant_name = self.request_data.get('merchant_name')
                password = self.request_data.get('password')
                note = self.request_data.get('note')
                issued_money_rate = self.request_data.get('issued_money_rate')
                payment_rate = self.request_data.get('payment_rate')
                recharge_money_rate = self.request_data.get('recharge_money_rate')
                ip_whitelist = self.request_data.get('ip_whitelist') or ''
                login_ip_whitelist = self.request_data.get('login_ip_whitelist') or ''
                paybehalf_switch = self.request_data.get('paybehalf_switch') or ''
                collect_money_switch = self.request_data.get('collect_money_switch') or ''
                merchant_classify_uuid = self.request_data.get('merchant_classify_uuid') or ''
                country = self.request_data.get('country') or ''
                telegram_group_id = self.request_data.get('telegram_group_id') or ''
                telegram_balance_group_id = self.request_data.get('telegram_balance_group_id') or ''
                tg_group_review_user = self.request_data.get('tg_group_review_user') or ''
                is_test = self.request_data.get('is_test') or False
                is_test_account = self.request_data.get('is_test_account') or False
                use_independent_domain = self.request_data.get('use_independent_domain') or False
                payout_verification_amount = self.request_data.get('payout_verification_amount') or 0
                balance_reminder = self.request_data.get('balance_reminder') or 0

                kl = ['country', 'account', 'merchant_name', 'password', 'merchant_classify_uuid']
                for k in kl:
                    if not k:
                        return self.xtjson.json_params_error('缺少数据！')

                m_data = self.MCLS.find_one({'account': account.strip()})
                if m_data:
                    return self.xtjson.json_params_error(f'账户：{account},已存在！')

                m_data = self.MCLS.find_one({'merchant_name': merchant_name.strip()})
                if m_data:
                    return self.xtjson.json_params_error(f'商户名称：{merchant_name},已存在！')

                if issued_money_rate:
                    try:
                        issued_money_rate = float(issued_money_rate) or 0
                    except:
                        return self.xtjson.json_params_error('issued_money_rate: 参数错误！')
                else:
                    issued_money_rate = 0

                if payment_rate:
                    try:
                        payment_rate = float(payment_rate) or 0
                    except:
                        return self.xtjson.json_params_error('issued_money_rate: 参数错误！')
                else:
                    payment_rate = 0

                if recharge_money_rate:
                    try:
                        recharge_money_rate = float(recharge_money_rate) or 0
                    except:
                        return self.xtjson.json_params_error('recharge_money_rate: 参数错误！')
                else:
                    recharge_money_rate = 0

                statu, _res = self.check_password(password)
                if not statu:
                    return self.xtjson.json_params_error(_res)

                paybehalf_max_money = self.request_data.get('paybehalf_max_money') or 300000
                paybehalf_min_money = self.request_data.get('paybehalf_min_money') or 100
                balance_reminder = self.request_data.get('balance_reminder') or 100000
                try:
                    paybehalf_max_money = int(paybehalf_max_money)
                except:
                    return self.xtjson.json_params_error('代付金额最大值：错误！')
                try:
                    paybehalf_min_money = int(paybehalf_min_money)
                except:
                    return self.xtjson.json_params_error('代付金额最小值：错误！')
                try:
                    balance_reminder = int(balance_reminder)
                except:
                    return self.xtjson.json_params_error('余额提醒阈值：错误！')

                if country not in COUNTRYS.COUNTRY_DICT:
                    return self.xtjson.json_params_error('country:参数错误！')

                uuid = shortuuid.uuid()
                umd5 = encry_md5(uuid)
                secret_key = encry_md5(uuid+str(int(time.time()*1000)))

                try:
                    payout_verification_amount = int(payout_verification_amount)
                    self.data_from['payout_verification_amount'] = payout_verification_amount
                except:
                    return self.xtjson.json_params_error('代付审核金额错误！')

                _paybehalf_switch = False
                if paybehalf_switch == '1':
                    _paybehalf_switch = True
                self.data_from['paybehalf_switch'] = _paybehalf_switch

                _collect_money_switch = False
                if collect_money_switch == '1':
                    _collect_money_switch = True
                self.data_from['collect_money_switch'] = _collect_money_switch

                merchant_id = self.generate_merchant_id()
                _data = {
                    'uuid': uuid,
                    'umd5': umd5,
                    'secret_key': secret_key,
                    'merchant_id': merchant_id,
                    'account': account.strip(),
                    'merchant_name': merchant_name.strip(),
                    'ip_whitelist': ip_whitelist.strip(),
                    'login_ip_whitelist': login_ip_whitelist.strip(),
                    'password': self.MCLS.encry_password(password.strip()),
                    'note': note or '',

                    'balance_amount': 0,
                    'freeze_amount': 0,
                    'native_balance_amount': 0,
                    'native_freeze_amount': 0,

                    'statu': True,
                    'is_activate': False,
                    'is_review': True,
                    'issued_money_rate': issued_money_rate,
                    'payment_rate': payment_rate,
                    'recharge_money_rate': recharge_money_rate,
                    'collect_money_switch': True,
                    'paybehalf_switch': True,
                    'is_test': is_test,
                    'is_test_account': is_test_account,
                    'paybehalf_max_money': paybehalf_max_money,
                    'paybehalf_min_money': paybehalf_min_money,
                    'merchant_classify_uuid': merchant_classify_uuid,
                    'bill_statement_index': 0,
                    'country': country or '',
                    'telegram_group_id': telegram_group_id.strip() or '',
                    'telegram_balance_group_id': telegram_balance_group_id.strip() or '',
                    'tg_group_review_user': tg_group_review_user.strip() or '',
                    'is_deleted': False,
                    'use_independent_domain': use_independent_domain,
                    'balance_reminder': balance_reminder,
                }
                _data.update(self.data_from)
                merchant_uuid = self.MCLS.insert_one(_data)

                _wdatas = walletCountryPayoutBankTable.find_many({'country': country})
                for data in _wdatas:
                    _mcc = {
                        'merchant_uuid': merchant_uuid,
                        'merchant_id': merchant_id,
                        'wallet_type_uuid': data.get('wallet_type_uuid'),
                        'bank_uuid': data.get('bank_uuid'),
                        'bank_code': data.get('bank_code'),
                        'rate': data.get('rate'),
                        'single_fee_amount': data.get('single_fee_amount'),
                        'update_time': datetime.datetime.now(),
                        'statu': True,
                        'country': country,
                        'interval_datas': data.get('interval_datas') or [],
                    }
                    mchPayoutBankTable.insert_one(_mcc)

                wt_datas = WalletTypesTable.find_many({'country': country})
                for data in wt_datas:
                    MchWalletTable.insert_one({
                        'wallet_type_uuid': data.get('uuid'),
                        'mch_uuid': merchant_uuid,
                        'balance_amount': 0,
                        'freeze_amount': 0,
                    })

                self.add_SystemLog(f'添加商户成功, 商户账户: {account.strip()}')
                return self.xtjson.json_result()

    def post_data_other_way(self):
        # 修改商户密码
        if self.check_permission(CMS_PERMISSION_ALL.merchantUpdatePwd):
            if self.action == 'updatePwd':
                google_code = self.request_data.get('google_key')
                password = self.request_data.get('password')
                if not google_code or not password:
                    return self.xtjson.json_params_error('缺少数据！')

                statu, _res = self.check_password(password)
                if not statu:
                    return self.xtjson.json_params_error(_res)

                google_key = self.current_admin_dict.get('google_key')
                if not google_key:
                    google_key = self.current_admin_dict.get('uuid')
                googleObj = GooleVerifyCls(
                    pwd=google_key, s_label=self.project_other_config.get('GOOGLR_LABLE_MGR'),
                    account=self.current_admin_dict.get('account')
                )
                if not googleObj.check_goole_code(google_code):
                    return self.xtjson.json_params_error('Google码错误！')
                self.MCLS.update_one({'_id': self.data_dict['_id']}, {'$set':{
                    "password": self.MCLS.encry_password(password.strip()),
                }})
                self.add_SystemLog(f'修改商户密码，商户id:{self.data_dict.get("merchant_id")}')

                _text = '🚫🚫【更新商户密码】🚫🚫\n'
                _text += f'商户id: {self.data_dict.get("merchant_id")}\n'
                _text += f'商户账户: {self.data_dict.get("account")}\n'
                _text += f'操作人: {self.current_admin_dict.get("account")}\n'
                _text += f'操作IP: {self.getIp()}\n'
                _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
                TelegramSendMessageTable.insert_one({
                    'sned_state': False,
                    'text': _text,
                    'option_user_account': self.current_admin_dict.get('account'),
                    'option_user_uuid': self.current_admin_dict.get('uuid'),
                    'send_monitor_group': True,
                })

                _text = '🚫🚫【更新商户密码】🚫🚫\n'
                _text += f'商户id: {self.data_dict.get("merchant_id")}\n'
                _text += f'商户账户: {self.data_dict.get("account")}\n'
                _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
                TelegramSendMessageTable.insert_one({
                    'sned_state': False,
                    'text': _text,
                    'send_mch_group': True,
                    'merchant_id': self.data_dict.get('merchant_id'),
                })
                return self.xtjson.json_result()
        # 修改商户信息
        if self.check_permission(CMS_PERMISSION_ALL.merchantEdit):
            if self.action == 'edit_merchant_data':
                account = self.request_data.get('account')
                merchant_name = self.request_data.get('merchant_name')
                password = self.request_data.get('password')
                note = self.request_data.get('note')
                issued_money_rate = self.request_data.get('issued_money_rate')
                ip_whitelist = self.request_data.get('ip_whitelist') or ''
                login_ip_whitelist = self.request_data.get('login_ip_whitelist') or ''
                payment_rate = self.request_data.get('payment_rate')
                recharge_money_rate = self.request_data.get('recharge_money_rate')
                paybehalf_switch = self.request_data.get('paybehalf_switch') or ''
                collect_money_switch = self.request_data.get('collect_money_switch') or ''
                merchant_classify_uuid = self.request_data.get('merchant_classify_uuid') or ''
                country = self.request_data.get('country') or ''
                telegram_group_id = self.request_data.get('telegram_group_id') or ''
                telegram_balance_group_id = self.request_data.get('telegram_balance_group_id') or ''
                is_test = self.request_data.get('is_test') or False
                is_test_account = self.request_data.get('is_test_account') or False
                use_independent_domain = self.request_data.get('use_independent_domain') or False
                tg_group_review_user = self.request_data.get('tg_group_review_user') or ''
                payout_verification_amount = self.request_data.get('payout_verification_amount') or 0
                balance_reminder = self.request_data.get('balance_reminder') or 100000

                if not account or not merchant_name or not account.strip() or not merchant_name.strip() or not merchant_classify_uuid.strip() or not country:
                    self.add_SystemLog(f'修改商户信息: {self.data_dict.get("account") or ""}', code=400)
                    return self.xtjson.json_params_error('缺少数据！')

                m_data = self.MCLS.find_one({'account': account.strip()})
                if m_data and m_data.get('uuid') != self.data_uuid:
                    self.add_SystemLog(f'修改商户信息: {self.data_dict.get("account") or ""}', code=400)
                    return self.xtjson.json_params_error(f'账户：{account},已存在！')

                m_data = self.MCLS.find_one({'merchant_name': merchant_name.strip()})
                if m_data and m_data.get('uuid') != self.data_uuid:
                    self.add_SystemLog(f'修改商户信息: {self.data_dict.get("account") or ""}', code=400)
                    return self.xtjson.json_params_error(f'商户名称：{merchant_name},已存在！')

                if issued_money_rate:
                    try:
                        issued_money_rate = float(issued_money_rate) or 0
                    except:
                        self.add_SystemLog(f'修改商户信息: {self.data_dict.get("account") or ""}', code=400)
                        return self.xtjson.json_params_error('issued_money_rate: 参数错误！')
                else:
                    issued_money_rate = 0

                if payment_rate:
                    try:
                        payment_rate = float(payment_rate) or 0
                    except:
                        self.add_SystemLog(f'修改商户信息: {self.data_dict.get("account") or ""}', code=400)
                        return self.xtjson.json_params_error('issued_money_rate: 参数错误！')
                else:
                    payment_rate = 0

                if recharge_money_rate:
                    try:
                        recharge_money_rate = float(recharge_money_rate) or 0
                    except:
                        self.add_SystemLog(f'修改商户信息: {self.data_dict.get("account") or ""}', code=400)
                        return self.xtjson.json_params_error('recharge_money_rate: 参数错误！')
                else:
                    recharge_money_rate = 0

                if country not in COUNTRYS.COUNTRY_DICT:
                    return self.xtjson.json_params_error('country：参数错误！')

                paybehalf_max_money = self.request_data.get('paybehalf_max_money') or 300000
                paybehalf_min_money = self.request_data.get('paybehalf_min_money') or 100
                balance_reminder = self.request_data.get('balance_reminder') or 100
                try:
                    paybehalf_max_money = int(paybehalf_max_money)
                except:
                    self.add_SystemLog(f'修改商户信息: {self.data_dict.get("account") or ""}', code=400)
                    return self.xtjson.json_params_error('代付金额最大值：错误！')
                try:
                    paybehalf_min_money = int(paybehalf_min_money)
                except:
                    self.add_SystemLog(f'修改商户信息: {self.data_dict.get("account") or ""}', code=400)
                    return self.xtjson.json_params_error('代付金额最小值：错误！')
                try:
                    balance_reminder = int(balance_reminder)
                except:
                    return self.xtjson.json_params_error('余额提醒阈值：错误！')

                try:
                    payout_verification_amount = int(payout_verification_amount)
                    self.data_from['payout_verification_amount'] = payout_verification_amount
                except:
                    return self.xtjson.json_params_error('代付审核金额错误！')

                _paybehalf_switch = False
                if paybehalf_switch == '1':
                    _paybehalf_switch = True
                self.data_from['paybehalf_switch'] = _paybehalf_switch

                _collect_money_switch = False
                if collect_money_switch == '1':
                    _collect_money_switch = True
                self.data_from['collect_money_switch'] = _collect_money_switch

                _data = {
                    'account': account.strip(),
                    'merchant_name': merchant_name.strip(),
                    'ip_whitelist': ip_whitelist.strip(),
                    'login_ip_whitelist': login_ip_whitelist.strip(),
                    'note': note or '',
                    'issued_money_rate': round(issued_money_rate / 100, 6),
                    'payment_rate': round(payment_rate / 100, 6),
                    'recharge_money_rate': round(recharge_money_rate / 100, 6),
                    'paybehalf_max_money': paybehalf_max_money,
                    'paybehalf_min_money': paybehalf_min_money,
                    'merchant_classify_uuid': merchant_classify_uuid,
                    'country': country or '',
                    'telegram_group_id': telegram_group_id.strip() or '',
                    'telegram_balance_group_id': telegram_balance_group_id.strip() or '',
                    'tg_group_review_user': tg_group_review_user.strip() or '',
                    'is_test': is_test,
                    'is_test_account': is_test_account,
                    'use_independent_domain': use_independent_domain,
                    'balance_reminder': balance_reminder,
                }
                if password:
                    _data['password'] = self.MCLS.encry_password(password.strip())

                if ip_whitelist != self.data_dict.get('ip_whitelist'):
                    low_ip_whitelist = self.data_dict.get("ip_whitelist")
                    new_ls = []
                    for ipp in ip_whitelist.strip().split('\n'):
                        if ipp not in low_ip_whitelist:
                            new_ls.append(ipp)
                    new_ip_str = "\n".join(new_ls)

                    text = '🚫🚫【商户API IP白名单调整】🚫🚫\n'
                    text += f"商户账户: {self.data_dict.get('account')}\n"
                    text += f"商户ID: {self.data_dict.get('merchant_id')}\n"
                    text += f"操作人: {self.current_admin_dict.get('account')}\n"
                    text += f"操作IP: {self.getIp()}\n"
                    text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                    text += f'原：\n{low_ip_whitelist}\n新：\n{ip_whitelist.strip()}\n新增：\n{new_ip_str}'

                    _ddl = {
                        'sned_state': False,
                        'option_user_account': self.current_admin_dict.get('account'),
                        'option_user_uuid': self.current_admin_dict.get('uuid'),
                        'ip': self.getIp(),
                        'msg_type': TelegramMsgTypes.mer_recharge,
                        'text': text,
                        'send_monitor_group': True,
                    }
                    TelegramSendMessageTable.insert_one(_ddl)
                    text = '🚫🚫【商户API IP白名单调整】🚫🚫\n'
                    text += f"商户账户: {self.data_dict.get('account')}\n"
                    text += f"商户ID: {self.data_dict.get('merchant_id')}\n"
                    text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                    text += f'原：\n{low_ip_whitelist}\n新：\n{ip_whitelist.strip()}\n新增：\n{new_ip_str}'
                    _ddl = {
                        'sned_state': False,
                        'option_user_account': self.current_admin_dict.get('account'),
                        'option_user_uuid': self.current_admin_dict.get('uuid'),
                        'text': text,
                        'send_mch_group': True,
                        'merchant_id': self.data_dict.get('merchant_id'),
                    }
                    TelegramSendMessageTable.insert_one(_ddl)

                if login_ip_whitelist != self.data_dict.get('login_ip_whitelist'):
                    low_login_ip_whitelist = self.data_dict.get("login_ip_whitelist")
                    new_ls = []
                    for ipp in login_ip_whitelist.strip().split('\n'):
                        if ipp not in low_login_ip_whitelist:
                            new_ls.append(ipp)
                    new_ip_str = "\n".join(new_ls)

                    text = '🚫🚫【商户登录IP白名单调整】🚫🚫\n'
                    text += f"商户账户: {self.data_dict.get('account')}\n"
                    text += f"商户ID: {self.data_dict.get('merchant_id')}\n"
                    text += f"操作人: {self.current_admin_dict.get('account')}\n"
                    text += f"操作IP: {self.getIp()}\n"
                    text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                    text += f'原：\n{low_login_ip_whitelist}\n新：\n{login_ip_whitelist.strip()}\n新增：\n{new_ip_str}'
                    _ddl = {
                        'sned_state': False,
                        'option_user_account': self.current_admin_dict.get('account'),
                        'option_user_uuid': self.current_admin_dict.get('uuid'),
                        'ip': self.getIp(),
                        'msg_type': TelegramMsgTypes.mer_recharge,
                        'text': text,
                        'send_monitor_group': True,
                    }
                    TelegramSendMessageTable.insert_one(_ddl)

                    text = '🚫🚫【商户登录IP白名单调整】🚫🚫\n'
                    text += f"商户账户: {self.data_dict.get('account')}\n"
                    text += f"商户ID: {self.data_dict.get('merchant_id')}\n"
                    text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                    text += f'原：\n{low_login_ip_whitelist}\n新：\n{login_ip_whitelist.strip()}\n新增：\n{new_ip_str}'
                    _ddl = {
                        'sned_state': False,
                        'option_user_account': self.current_admin_dict.get('account'),
                        'option_user_uuid': self.current_admin_dict.get('uuid'),
                        'text': text,
                        'send_mch_group': True,
                        'merchant_id': self.data_dict.get('merchant_id'),
                    }
                    TelegramSendMessageTable.insert_one(_ddl)
                _data.update(self.data_from)
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': _data})
                self.add_SystemLog(f'修改商户信息: {self.data_dict.get("account") or ""},内容：{_data}')
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.merchantUpdateStatu):
            if self.action == 'update_statu':
                if self.data_dict.get('statu'):
                    self.data_from['statu'] = False
                else:
                    self.data_from['statu'] = True
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': self.data_from})
                self.add_SystemLog(f'更新商户状态: {self.data_dict.get("account") or ""}', method='POST')
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.merchantCharge):
            # 内充
            if self.action == 'rechargeMoney':
                note = self.request_data.get('note') or ''
                cz_amount = self.request_data.get('cz_amount')
                recharge_money_rate = self.request_data.get('recharge_money_rate')
                wallet_type_uuid = self.request_data.get('wallet_type_uuid')
                if not wallet_type_uuid:
                    return self.xtjson.json_params_error('缺少数据！')
                wallet_type_data = WalletTypesTable.find_one({'uuid': wallet_type_uuid}) or {}
                if recharge_money_rate:
                    try:
                        recharge_money_rate = float(recharge_money_rate) or 0
                    except:
                        return self.xtjson.json_params_error('recharge_money_rate: 参数错误！')
                else:
                    recharge_money_rate = 0

                if cz_amount:
                    try:
                        cz_amount = float(cz_amount) or 0
                    except:
                        return self.xtjson.json_params_error('cz_amount: 参数错误！')
                else:
                    cz_amount = 0

                if cz_amount <= 0:
                    return self.xtjson.json_params_error('充值金额要大于0！')

                repay_amount = 0
                if recharge_money_rate:
                    repay_amount = round(float(cz_amount * recharge_money_rate / 100), 2)

                zs_cz_money = cz_amount - repay_amount
                order_id = system_generate_unique_order_id()
                _RechargeMoney = {
                    'operate_user_uuid': self.current_admin_dict.get('uuid'),
                    'merchant_id': self.data_dict.get('merchant_id'),
                    'merchant_uuid': self.data_uuid,
                    'amount': cz_amount,
                    'order_id': order_id,
                    'actual_amount': zs_cz_money,
                    'repay_amount': repay_amount,
                    'wallet_type_uuid': wallet_type_uuid,
                    'note': note.strip(),
                }
                _ddd = {
                    'merchant_uuid': self.data_uuid,
                    'amount': zs_cz_money,
                    'repay_amount': repay_amount,
                    'bill_type': BILL_STATEMEN_TYPES.RECHARGE,
                    'order_id': order_id,
                    'note': note.strip(),
                    'recharge_money_data': _RechargeMoney,
                    'funds_amount': zs_cz_money,
                    'wallet_type_uuid': wallet_type_uuid,
                }
                mch_consume_fund_changes(self.data_dict.get('merchant_id'), {'data': json.dumps(_ddd)})

                if cz_amount >= 50:
                    text = '【商户内充提醒】\n'
                    text += f"商户名称: {self.data_dict.get('merchant_name')}\n"
                    text += f"订单号: {order_id}\n"
                    text += f"内充金额: {self.format_money(cz_amount)}\n"
                    text += f"钱包类型: {wallet_type_data.get('name')}\n"
                    text += f"操作人: {self.current_admin_dict.get('account')}\n"
                    text += f"操作IP: {self.getIp()}\n"
                    text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                    text += f"备注: {note or ''}"
                    _ddl = {
                        'order_id': order_id,
                        'sned_state': False,
                        'option_user_account': self.current_admin_dict.get('account'),
                        'option_user_uuid': self.current_admin_dict.get('uuid'),
                        'ip': self.getIp(),
                        'msg_type': TelegramMsgTypes.mer_recharge,
                        'amount': int(zs_cz_money),
                        'text': text,
                        'send_monitor_group': True,
                    }
                    TelegramSendMessageTable.insert_one(_ddl)

                _statu = False
                for i in range(15):
                    if MerFundflowTable.find_one({
                        'bill_type': BILL_STATEMEN_TYPES.RECHARGE,
                        'order_id': order_id,
                        'merchant_uuid': self.data_uuid,
                    }):
                        _statu = True
                        break
                    time.sleep(1)
                if not _statu:
                    return self.xtjson.json_params_error('充值失败！')

                text = f'商户充值，金额：{cz_amount}, 商户账户: {self.data_dict.get("account") or ""}，钱包类型：{wallet_type_data.get("name")}'
                self.add_SystemLog(text)
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.merchantDeduction):
            # 扣除金额
            if self.action == 'reduceMoney':
                kc_amount = self.request_data.get('kc_amount')
                note = self.request_data.get('note') or '减金额'
                wallet_type_uuid = self.request_data.get('wallet_type_uuid')
                if not kc_amount:
                    return self.xtjson.json_params_error('扣除金额不可为空！')
                if not wallet_type_uuid:
                    return self.xtjson.json_params_error('缺少数据！')
                wallet_type_data = WalletTypesTable.find_one({'uuid': wallet_type_uuid}) or {}
                mchw_data = MchWalletTable.find_one({'wallet_type_uuid': wallet_type_uuid, 'mch_uuid': self.data_uuid}) or {}
                try:
                    aumot = float(kc_amount)
                except:
                    return self.xtjson.json_params_error('金额错误！')

                if aumot <= 0:
                    return self.xtjson.json_params_error('金额不能小于0！')

                balance_amount = mchw_data.get('balance_amount') or 0
                if balance_amount < aumot:
                    return self.xtjson.json_params_error('余额不足！')

                order_id = system_generate_unique_order_id()
                _rm_data = {
                    "operate_user_uuid": self.current_admin_dict.get('uuid'),
                    "merchant_id": self.data_dict.get('merchant_id'),
                    "amount": aumot,
                    "wallet_type_uuid": wallet_type_uuid,
                    "note": note,
                    "order_id": order_id,
                }
                _mbs_data = {
                    'merchant_uuid': self.data_dict.get('uuid'),
                    'merchant_id': self.data_dict.get('merchant_id'),
                    'amount': int(aumot),
                    "wallet_type_uuid": wallet_type_uuid,
                    'note': note,
                    'repay_amount': 0,
                    'bill_type': BILL_STATEMEN_TYPES.REDUCE,
                    "order_id": order_id,
                    'reduce_money_data': _rm_data,
                    'funds_amount': aumot,
                }
                mch_consume_fund_changes(self.data_dict.get('merchant_id'), {'data': json.dumps(_mbs_data)})

                _statu = False
                for i in range(6):
                    if MerFundflowTable.find_one({
                        'bill_type': BILL_STATEMEN_TYPES.REDUCE,
                        'order_id': order_id,
                        'merchant_uuid': self.data_uuid,
                    }):
                        _statu = True
                        break
                    time.sleep(1)
                if not _statu:
                    return self.xtjson.json_params_error('商户扣除金额失败！')

                if aumot > 60:
                    text = '【商户手动扣款】\n'
                    text += f"商户名称: {self.data_dict.get('merchant_name')}\n"
                    text += f"订单号: {order_id}\n"
                    text += f"扣款金额: {self.format_money(aumot)}\n"
                    text += f"钱包类型: {wallet_type_data.get('name')}\n"
                    text += f"操作人: {self.current_admin_dict.get('account')}\n"
                    text += f"操作IP: {self.getIp()}\n"
                    text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                    text += f"备注: {note or ''}"
                    _ddl = {
                        'order_id': order_id,
                        'sned_state': False,
                        'option_user_account': self.current_admin_dict.get('account'),
                        'option_user_uuid': self.current_admin_dict.get('uuid'),
                        'ip': self.getIp(),
                        'msg_type': TelegramMsgTypes.mer_recharge,
                        'text': text,
                        'send_monitor_group': True,
                    }
                    TelegramSendMessageTable.insert_one(_ddl)

                text = f'商户减金额，减去金额：{aumot}, 商户账户: {self.data_dict.get("account") or ""}，钱包类型：{wallet_type_data.get("name")}'
                self.add_SystemLog(text)
                return self.xtjson.json_result()
        # 删除商户
        if self.check_permission(CMS_PERMISSION_ALL.merchantDel):
            if self.action == 'del':
                self.add_SystemLog(f'删除商户，商户账户：{self.data_dict.get("account")}', code=200, method='POST')
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {'is_deleted': True}})
                mchPayoutBankTable.delete_many({'merchant_id': self.data_dict.get('merchant_id')})
                # CollectionOrderTable.delete_many({'merchant_id': self.data_dict.get('merchant_id')})
                # RechargeMoneyTable.delete_many({'merchant_id': self.data_dict.get('merchant_id')})
                # MerchantTunnleTable.delete_many({'merchant_uuid': self.data_uuid})
                # MerchantBankCardTable.delete_many({'merchant_uuid': self.data_uuid})
                # MerchantLogTable.delete_many({'merchant_uuid': self.data_uuid})
                return self.xtjson.json_result()
        # 登录管理
        if self.check_permission(CMS_PERMISSION_ALL.merchantClearLoginToken):
            if self.action == 'clearLogToken':
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {'is_clear_token': True}})
                self.add_SystemLog(f'清除商户登录Token，商户id:{self.data_dict.get("merchant_id")}')
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.merchantCatGoogleCode):
            if self.action == 'getGoogleQrcode':
                if not self.data_uuid:
                    return self.xtjson.json_params_error()
                user_dict = self.MCLS.find_one({'uuid': self.data_uuid})
                if not user_dict:
                    return self.xtjson.json_params_error()

                pwd = user_dict.get('google_key')
                if not pwd:
                    pwd = user_dict.get('uuid')
                google_cls = GooleVerifyCls(pwd=pwd, account=user_dict.get('account'), s_label='pay4mch')
                generate_qrcode = google_cls.secret_generate_qrcode()
                self.add_SystemLog(f'查看商户google码，商户id:{self.data_dict.get("merchant_id")}')
                _text = '🚫🚫【查看商户Google码】🚫🚫\n'
                _text += f'商户id: {self.data_dict.get("merchant_id")}\n'
                _text += f'商户账户: {self.data_dict.get("account")}\n'
                _text += f'操作人: {self.current_admin_dict.get("account")}\n'
                _text += f'操作IP: {self.getIp()}\n'
                _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
                TelegramSendMessageTable.insert_one({
                    'sned_state': False,
                    'text': _text,
                    'option_user_account': self.current_admin_dict.get('account'),
                    'option_user_uuid': self.current_admin_dict.get('uuid'),
                    'send_monitor_group': True,
                })
                return self.xtjson.json_result(data={'generate_qrcode': generate_qrcode})
        if self.check_permission(CMS_PERMISSION_ALL.merchantUpdateGoogleCode):
            if self.action == 'updateGooglePwd':
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {'google_key': shortuuid.uuid()}})
                _text = '🚫🚫【更新商户google码】🚫🚫\n'
                _text += f'商户id: {self.data_dict.get("merchant_id")}\n'
                _text += f'商户账户: {self.data_dict.get("account")}\n'
                _text += f'操作人: {self.current_admin_dict.get("account")}\n'
                _text += f'操作IP: {self.getIp()}\n'
                _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
                TelegramSendMessageTable.insert_one({
                    'sned_state': False,
                    'text': _text,
                    'option_user_account': self.current_admin_dict.get('account'),
                    'option_user_uuid': self.current_admin_dict.get('uuid'),
                    'send_monitor_group': True,
                })
                self.add_SystemLog(f'更新商户google码，商户id:{self.data_dict.get("merchant_id")}')
                return self.xtjson.json_result()
        # 商户秘钥管理
        if self.check_permission(CMS_PERMISSION_ALL.merchantUpdateSecretKey):
            if self.action == 'updateSerkey':
                _new_serkey = encry_md5(self.data_uuid + str(int(time.time()*1000)))
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {'secret_key': _new_serkey}})
                _text = '🚫🚫【更新商户秘钥】🚫🚫\n'
                _text += f'商户id: {self.data_dict.get("merchant_id")}\n'
                _text += f'商户账户: {self.data_dict.get("account")}\n'
                _text += f'操作人: {self.current_admin_dict.get("account")}\n'
                _text += f'操作IP: {self.getIp()}\n'
                _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
                TelegramSendMessageTable.insert_one({
                    'sned_state': False,
                    'text': _text,
                    'option_user_account': self.current_admin_dict.get('account'),
                    'option_user_uuid': self.current_admin_dict.get('uuid'),
                    'send_monitor_group': True,
                })
                self.add_SystemLog(f'更新商户秘钥，商户ID:{ self.data_dict.get("merchant_id") }')
                return self.xtjson.json_result()
        # if self.check_permission(CMS_PERMISSION_ALL.merchantCatSecretKey):
        #     if self.action == 'get_secret_key':
        #         google_key = self.current_admin_dict.get('google_key')
        #         if not google_key:
        #             google_key = self.current_admin_dict.get('uuid')
        #         googleCap = self.request_data.get('google_key')
        #         googleObj = GooleVerifyCls(
        #             pwd=google_key, s_label=self.project_other_config.get('GOOGLR_LABLE_MCH'),
        #             account=self.current_admin_dict.get('account')
        #         )
        #         if not googleObj.check_goole_code(googleCap):
        #             return self.xtjson.json_params_error('Google码错误！')
        #         _text = '🚫🚫【查看商户秘钥】🚫🚫\n'
        #         _text += f'商户id: {self.data_dict.get("merchant_id")}\n'
        #         _text += f'商户账户: {self.data_dict.get("account")}\n'
        #         _text += f'操作人: {self.current_admin_dict.get("account")}\n'
        #         _text += f'操作IP: {self.getIp()}\n'
        #         _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
        #         TelegramSendMessageTable.insert_one({
        #             'sned_state': False,
        #             'text': _text,
        #             'option_user_account': self.current_admin_dict.get('account'),
        #             'option_user_uuid': self.current_admin_dict.get('uuid'),
        #             'send_monitor_group': True,
        #         })
        #         self.add_SystemLog(f'查看商户秘钥，商户id:{self.data_dict.get("merchant_id")}')
        #         return self.xtjson.json_result(data={'secret_key': self.data_dict.get('secret_key')})
        # 获取商户费率
        if self.action == 'getMchRate':
            class_data = MerchantClassifyTable.find_one({'uuid': self.data_dict.get('merchant_classify_uuid')}) or {}
            if not class_data:
                return self.xtjson.json_params_error('商户分类信息不存在！')
            _ttl = {
                'classify_uuid': class_data.get('uuid'),
            }
            tdatas = MerClassifyTunnelTable.find_many(_ttl)
            datas = []
            for tdata in tdatas:
                tunnel_data = TunnelTable.find_one({'uuid': tdata.get('tunnel_uuid')}) or {}
                _d = {
                    "tunnel_name": tunnel_data.get('tunnel_name'),
                    "code": tunnel_data.get('code'),
                    'rate': tdata.get('rate') or 0,
                    'min_amount': tdata.get('min_amount') or 0,
                    'max_amount': tdata.get('max_amount') or 0,
                }
                datas.append(_d)
            self.add_SystemLog(f'查看商户费率！商户id：{self.data_dict.get("merchant_id")}')
            return self.xtjson.json_result(data={'datas': datas})
        # 新建并复制商户配置
        if self.check_permission(CMS_PERMISSION_ALL.merchantAdd):
            if self.action == 'copyNewMch':
                merchant_name = self.request_data.get('merchant_name') or ''
                account = self.request_data.get('account') or ''
                password = self.request_data.get('password') or ''
                note = self.request_data.get('note') or ''
                if not merchant_name:
                    return self.xtjson.json_params_error('商户名称不存在！')
                if not account:
                    return self.xtjson.json_params_error('商户账户不存在！')
                statu, _res = self.check_password(password)
                if not statu:
                    return self.xtjson.json_params_error(_res)

                mch_uuid = shortuuid.uuid()
                umd5 = encry_md5(mch_uuid)
                secret_key = encry_md5(mch_uuid+str(int(time.time()*1000)))
                merchant_id = self.generate_merchant_id()
                _data = {
                    'uuid': mch_uuid,
                    'umd5': umd5,
                    'secret_key': secret_key,
                    'merchant_id': merchant_id,
                    'account': account.strip(),
                    'merchant_name': merchant_name.strip(),
                    'ip_whitelist': '',
                    'login_ip_whitelist': '',
                    'password': self.MCLS.encry_password(password.strip()),
                    'note': note or '',

                    'balance_amount': 0,
                    'freeze_amount': 0,
                    'native_balance_amount': 0,
                    'native_freeze_amount': 0,

                    'statu': True,
                    'is_activate': False,
                    'is_review': True,
                    'issued_money_rate': self.data_dict.get('issued_money_rate') or 0,
                    'payment_rate': self.data_dict.get('payment_rate') or 0,
                    'recharge_money_rate': self.data_dict.get('recharge_money_rate') or 0,
                    'collect_money_switch': True,
                    'paybehalf_switch': True,
                    'is_test': False,
                    'is_test_account': False,
                    'paybehalf_max_money': self.data_dict.get('paybehalf_max_money') or 0,
                    'paybehalf_min_money': self.data_dict.get('paybehalf_min_money') or 0,
                    'merchant_classify_uuid': self.data_dict.get('merchant_classify_uuid') or 0,
                    'bill_statement_index': 0,
                    'country': self.data_dict.get('country') or '',
                    'telegram_id': self.data_dict.get('telegram_id') or '',
                    'is_deleted': False,
                }
                self.MCLS.insert_one(_data)

                _wdatas = walletCountryPayoutBankTable.find_many({'country': self.data_dict.get('country')})
                for data in _wdatas:
                    _mcc = {
                        'merchant_uuid': mch_uuid,
                        'merchant_id': merchant_id,
                        'wallet_type_uuid': data.get('wallet_type_uuid'),
                        'bank_uuid': data.get('bank_uuid'),
                        'bank_code': data.get('bank_code'),
                        'rate': data.get('rate'),
                        'single_fee_amount': data.get('single_fee_amount'),
                        'update_time': datetime.datetime.now(),
                        'statu': True,
                        'country': self.data_dict.get('country'),
                        'interval_datas': data.get('interval_datas') or [],
                    }
                    mchPayoutBankTable.insert_one(_mcc)

                wt_datas = WalletTypesTable.find_many({'country': self.data_dict.get('country')})
                for data in wt_datas:
                    MchWalletTable.insert_one({
                        'wallet_type_uuid': data.get('uuid'),
                        'mch_uuid': mch_uuid,
                        'balance_amount': 0,
                        'freeze_amount': 0,
                    })

                self.add_SystemLog(f'新建并复制商户配置！复制的商户ID：{self.data_dict.get("merchant_id")}，新建的商户ID：{merchant_id}')
                return self.xtjson.json_result()
        # 清除商户账户登录错误次数限制
        if self.check_permission(CMS_PERMISSION_ALL.merchantQcdlError):
            if self.action == 'ClearLoginErrorLimit':
                key = 'MERCHANT_ADMIN_LOGIN_LIMIT_NUM_%s' % self.data_dict.get('account')
                SiteRedis.dele(key)
                self.add_SystemLog(f'清除商户账户登录错误次数限制！商户账户：{self.data_dict.get("account")}')
                return self.xtjson.json_result()


# 商户子账户
class MerchantSubView(CmsTableViewBase):
    add_url_rules = [['/merchantSubList/<string:mchuuid>', 'MerchantSubView']]
    title = '商户子列表'
    per_page = 30
    sort = [['create_time', -1]]
    MCLS = MerchantSubTable
    permission = CMS_PERMISSION_ALL.MerchantSubManage

    def get_filter_dict(self):
        fff = {}
        mchuuid = self.kwargs.get('mchuuid')
        mch_data = MerchantTable.find_one({'uuid': mchuuid}) or {}
        fff.update({
            'merchant_uuid': mch_data.get('uuid'),
        })
        return fff

    def update_result_data(self):
        mchuuid = self.kwargs.get('mchuuid')
        _role_datas = []
        for data in MerchantRoleTable.find_many({'merchant_uuid': mchuuid}):
            _role_datas.append({
                'role_code': data.get('role_code'),
                'name': data.get('name'),
            })
        return {'role_datas': _role_datas}

    def post_other_way(self):
        if self.action == 'addAccount':
            mchuuid = self.kwargs.get('mchuuid')
            account_name = self.request_data.get('account_name') or ''
            account = self.request_data.get('account') or ''
            password = self.request_data.get('password') or ''
            note = self.request_data.get('note') or ''
            role_code = self.request_data.get('role_code') or ''
            if not account or not password or not account_name or not role_code:
                return self.xtjson.json_params_error('缺少数据！')

            _statu, _res = self.check_password(password.strip())
            if not _statu:
                return self.xtjson.json_params_error(_res)

            _data = self.MCLS.find_one({
                'merchant_uuid': mchuuid,
                'account': account.strip(),
            })
            if _data:
                return self.xtjson.json_params_error('该账户已存在！')
            _form_data = {
                'account': account.strip(),
                'account_name': account_name.strip(),
                'password': self.MCLS.encry_password(password.strip()),
                'merchant_uuid': mchuuid,
                'note': note.strip(),
                'sub_account': True,
                'role_code': role_code.strip(),
            }
            self.MCLS.insert_one(_form_data)
            self.add_SystemLog(f'添加商户子账户！商户id: {_data.get("merchant_id")}，新增子账户：{account}')
            return self.xtjson.json_result()

    def post_data_other_way(self):
        mdata = MerchantTable.find_one({'uuid': self.data_dict.get('merchant_uuid')})
        if not mdata:
            return self.xtjson.json_params_error()
        if self.action == 'editAccount':
            mchuuid = self.kwargs.get('mchuuid')
            account_name = self.request_data.get('account_name') or ''
            account = self.request_data.get('account') or ''
            note = self.request_data.get('note') or ''
            role_code = self.request_data.get('role_code') or ''
            if not account or not account_name or not role_code:
                return self.xtjson.json_params_error('缺少数据！')
            _data = self.MCLS.find_one({
                'merchant_uuid': mchuuid,
                'account': account.strip(),
            })
            if _data.get('uuid') != self.data_uuid:
                return self.xtjson.json_params_error('该账户已存在！')
            _form_data = {
                'account': account.strip(),
                'account_name': account_name.strip(),
                'merchant_uuid': mchuuid,
                'note': note.strip(),
                'role_code': role_code.strip(),
            }
            self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': _form_data})
            self.add_SystemLog(f'编辑商户子账户！商户id: {_data.get("merchant_id")}，子账户：{account}，内容：{json.dumps(_form_data)}')
            return self.xtjson.json_result()
        if self.action == 'deleteAccount':
            self.MCLS.delete_one({'_id': self.data_dict.get('_id')})
            self.add_SystemLog(f'删除商户子账户！商户uuid: {self.data_dict.get("merchant_uuid")}，新增子账户：{self.data_dict.get("account")}')
            return self.xtjson.json_result()
        if self.action == 'updateStatu':
            if self.data_dict.get('statu'):
                self.data_from['statu'] = False
            else:
                self.data_from['statu'] = True
            self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': self.data_from})
            self.add_SystemLog(f'{ "开启" if self.data_from["statu"] else "关闭" }商户子账户！商户uuid: {self.data_dict.get("merchant_uuid")}，新增子账户：{self.data_dict.get("account")}')
            return self.xtjson.json_result()
        if self.action == 'updatePwd':
            google_code = self.request_data.get('google_key')
            password = self.request_data.get('password')
            if not google_code or not password:
                return self.xtjson.json_params_error('缺少数据！')

            statu, _res = self.check_password(password.strip())
            if not statu:
                return self.xtjson.json_params_error(_res)

            google_key = self.current_admin_dict.get('google_key')
            if not google_key:
                google_key = self.current_admin_dict.get('uuid')
            googleObj = GooleVerifyCls(
                pwd=google_key, s_label=self.project_other_config.get('GOOGLR_LABLE_MGR'),
                account=self.current_admin_dict.get('account')
            )
            if not googleObj.check_goole_code(google_code):
                return self.xtjson.json_params_error('Google码错误！')
            self.MCLS.update_one({'_id': self.data_dict['_id']}, {'$set': {
                "password": self.MCLS.encry_password(password.strip()),
            }})
            self.add_SystemLog(f'修改商户密码，商户id:{self.data_dict.get("merchant_id")}')
            _text = '🚫🚫【修改商户子账户密码】🚫🚫\n'
            _text += f'商户id: {mdata.get("merchant_id")}\n'
            _text += f'商户账户: {mdata.get("account")}\n'
            _text += f'商户子账户: {self.data_dict.get("account")}\n'
            _text += f'操作人: {self.current_admin_dict.get("account")}\n'
            _text += f'操作IP: {self.getIp()}\n'
            _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
            TelegramSendMessageTable.insert_one({
                'sned_state': False,
                'text': _text,
                'option_user_account': self.current_admin_dict.get('account'),
                'option_user_uuid': self.current_admin_dict.get('uuid'),
                'send_monitor_group': True,
            })
            return self.xtjson.json_result()
        if self.action == 'getGoogleQrcode':
            pwd = self.data_dict.get('google_key')
            if not pwd:
                pwd = self.data_dict.get('uuid')
            s_label = current_app.config.get('PROJ_OTHER_CONFIG').get('GOOGLR_LABLE_MCH')
            google_cls = GooleVerifyCls(pwd=pwd, account=self.data_dict.get('account'), s_label=s_label)
            generate_qrcode = google_cls.secret_generate_qrcode()
            _text = '🚫🚫【查看商户子账户Google码】🚫🚫\n'
            _text += f'商户id: {mdata.get("merchant_id")}\n'
            _text += f'商户账户: {mdata.get("account")}\n'
            _text += f'商户子账户: {self.data_dict.get("account")}\n'
            _text += f'操作人: {self.current_admin_dict.get("account")}\n'
            _text += f'操作IP: {self.getIp()}\n'
            _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
            TelegramSendMessageTable.insert_one({
                'sned_state': False,
                'text': _text,
                'option_user_account': self.current_admin_dict.get('account'),
                'option_user_uuid': self.current_admin_dict.get('uuid'),
                'send_monitor_group': True,
            })
            self.add_SystemLog(f'查看子账户google码，账户:{self.data_dict.get("account")}')
            return self.xtjson.json_result(data={'generate_qrcode': generate_qrcode})
        if self.action == 'updateGooglePwd':
            self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {'google_key': shortuuid.uuid()}})
            self.add_SystemLog(f'更新子账户google码，账户:{self.data_dict.get("account")}')
            _text = '🚫🚫【更新商户子账户Google码】🚫🚫\n'
            _text += f'商户id: {mdata.get("merchant_id")}\n'
            _text += f'商户账户: {mdata.get("account")}\n'
            _text += f'商户子账户: {self.data_dict.get("account")}\n'
            _text += f'操作人: {self.current_admin_dict.get("account")}\n'
            _text += f'操作IP: {self.getIp()}\n'
            _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
            TelegramSendMessageTable.insert_one({
                'sned_state': False,
                'text': _text,
                'option_user_account': self.current_admin_dict.get('account'),
                'option_user_uuid': self.current_admin_dict.get('uuid'),
                'send_monitor_group': True,
            })
            return self.xtjson.json_result()


# 商户子账户角色
class MerchantRoleView(CmsTableViewBase):
    add_url_rules = [['/merchantRole/<string:mchuuid>', 'MerchantRoleView']]
    title = '商户子账户角色'
    per_page = 30
    sort = [['create_time', -1]]
    MCLS = MerchantRoleTable
    permission = CMS_PERMISSION_ALL.MerchantRole

    def get_filter_dict(self):
        fff = {}
        mchuuid = self.kwargs.get('mchuuid')
        mch_data = MerchantTable.find_one({'uuid': mchuuid}) or {}
        fff.update({
            'merchant_uuid': mch_data.get('uuid'),
        })
        return fff

    def get_role_code(self):
        while True:
            d = ''
            d += random.choice(string.ascii_uppercase)
            d += random.choice(string.ascii_uppercase)
            for i in range(5):
                d += random.choice(string.ascii_uppercase + string.digits)
            if not self.MCLS.find_one({'role_code': d}):
                return d

    def add_role_data(self):
        mchuuid = self.kwargs.get('mchuuid')
        name = self.request_data.get('name')
        note = self.request_data.get('note')
        if not name:
            return self.xtjson.json_params_error('缺少数据！')
        _data = {
            'name': name.strip(),
            'note': note.strip(),
            'permissions': [],
            'role_code':self.get_role_code(),
            'merchant_uuid': mchuuid,
        }
        _uuid = self.MCLS.insert_one(_data)
        self.add_SystemLog(f'添加角色信息！角色UUID：{_uuid},名称:{name}')
        return self.xtjson.json_result()

    def edit_role_data(self):
        name = self.request_data.get('name')
        note = self.request_data.get('note')
        if not name:
            return self.xtjson.json_params_error('缺少数据！')
        _data = {
            'name': name.strip(),
            'note': note.strip(),
        }
        self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set':_data})
        self.add_SystemLog(f'编辑角色信息！角色UUID：{self.data_dict.get("uuid")},角色名称:{name}')
        return self.xtjson.json_result()

    def post_other_way(self):
        if self.action == 'add_role_data':
            return self.add_role_data()

    def post_data_other_way(self):
        if self.action == 'edit_role_data':
            return self.edit_role_data()
        if self.action == 'del':
            if MerchantSubTable.count({'role_code': self.data_dict.get('role_code')}):
                return self.xtjson.json_params_error('有用户绑定该角色！不可删除！')
            self.MCLS.delete_one({'_id': self.data_dict.get('_id')})
            self.add_SystemLog(f'删除角色，角色名称：{self.data_dict.get("name")}，角色UUID：{self.data_uuid}',)
            return self.xtjson.json_result()
        if self.action == 'updatePermissions':
            per = self.request_data.get('perCode') or []
            self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {'permissions': per}})
            self.add_SystemLog(f'修改角色权限，角色UUID:{self.data_dict.get("uuid")}')
            return self.xtjson.json_result()


# 商户日志
class MerchantLogView(CmsTableViewBase):
    add_url_rules = [['/merchantLog', 'MerchantLogView']]
    title = '商户日志'
    per_page = 50
    sort = [['create_time', -1]]
    MCLS = MerchantLogTable
    permission = CMS_PERMISSION_ALL.MerchantLog

    def get_filter_dict(self):
        fff = {}
        cz_account = request.args.get('cz_account')
        if cz_account:
            cz_data = MerchantTable.find_one({'account': cz_account}) or {}
            if not cz_data:
                cz_data = MerchantSubTable.find_one({'account': cz_account}) or {}
            fff['user_uuid'] = cz_data.get('uuid') or ''
        merchant_account = request.args.get('merchant_account')
        if merchant_account:
            merchant_data = MerchantTable.find_one({'account': merchant_account}) or {}
            fff['mch_uuid'] = merchant_data.get('uuid') or ''
        merchant_id = request.args.get('merchant_id')
        if merchant_id:
            merchant_data = MerchantTable.find_one({'merchant_id': merchant_id}) or {}
            fff['mch_uuid'] = merchant_data.get('uuid') or ''
        ip = request.args.get('ip')
        if ip:
            fff['ip'] = ip or ''
        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        cz_datas = {}
        mch_datas = {}
        for data in all_datas:
            user_uuid = data.get('user_uuid')
            mch_uuid = data.get('mch_uuid')
            cz_data = cz_datas.get(data.get('user_uuid'))
            if not cz_data:
                cz_data = MerchantTable.find_one({'uuid': data.get('user_uuid')}) or {}
                cz_datas[user_uuid] = cz_data
            mdata = mch_datas.get(mch_uuid)
            if not mdata:
                mdata = MerchantTable.find_one({'uuid': mch_uuid}) or {}
                mch_datas[mch_uuid] = mdata
            data['cz_account'] = cz_data.get('account') or ''
            data['merchant_account'] = mdata.get('account') or ''
            data['merchant_id'] = mdata.get('merchant_id') or ''
            datas.append(data)
        self.context['all_datas'] = datas


# 商户资金流水
class MerchantFundflowView(CmsTableViewBase):
    add_url_rules = [['/merchant/fundflow/<string:muid>', 'MerchantFundflowView']]
    per_page = 30
    MCLS = MerFundflowTable
    title = '资金流水'
    sort = [['bill_statement_index', -1]]
    permission = CMS_PERMISSION_ALL.merchantCashflow

    def exportData(self, datas, log_uuid, export_folder, filename):
        ''' 导出数据 '''
        export_data = ExportDataModel.find_one({'uuid': log_uuid})
        if not export_data:
            return
        try:
            if not os.path.exists(export_folder):
                os.makedirs(export_folder)
            crr_count = 0

            wb = Workbook()
            wa = wb.active
            row = 1
            header = ['商户ID', '商户名称', '交易订单号', '商户单号', '交易类型', '交易钱包类型', '交易金额', '手续费', '当前余额', '备注', '交易时间']
            for h in range(len(header)):
                wa.cell(row=row, column=h + 1, value=header[h])

            for data in datas:
                row += 1

                merchant_data = MerchantTable.find_one({'uuid': data.get('merchant_uuid')}) or {}
                wt_data = WalletTypesTable.find_one({'uuid': data.get('wallet_type_uuid')}) or {}

                wa.cell(row=row, column=1, value=merchant_data.get('merchant_id'))
                wa.cell(row=row, column=2, value=merchant_data.get('merchant_name') or '')
                wa.cell(row=row, column=3, value=data.get('order_id') or '')
                wa.cell(row=row, column=4, value=data.get('merchant_order_id') or '')
                wa.cell(row=row, column=5, value=BILL_STATEMEN_TYPES.name_dict.get(data.get('bill_type') or ''))
                wa.cell(row=row, column=6, value=wt_data.get('name'))
                wa.cell(row=row, column=7, value=data.get('amount') or '')
                wa.cell(row=row, column=8, value=data.get('repay_amount') or '')
                wa.cell(row=row, column=9, value=data.get('balance_amount') or '')
                wa.cell(row=row, column=10, value=data.get('note') or '')
                wa.cell(row=row, column=11, value=self.format_time_func(data.get('create_time') or ''))
                crr_count += 1
                if crr_count % 1000 == 0:
                    export_data['out_count'] = crr_count
                    ExportDataModel.save(export_data)

            file_path = os.path.join(export_folder, filename)
            wb.save(file_path)
            export_data['out_count'] = crr_count
            export_data['statu'] = EXPORT_STATU.successed
            ExportDataModel.save(export_data)
            return True
        except Exception as e:
            export_data['note'] = str(e)
            export_data['statu'] = EXPORT_STATU.failed
            ExportDataModel.save(export_data)
            return

    def get_filter_dict(self):
        muid = self.kwargs.get('muid')
        if not muid:
            return abort(404)

        merchant_data = MerchantTable.find_one({'uuid': muid})
        if not merchant_data:
            return abort(404)

        fff = {
            "merchant_uuid": merchant_data.get('uuid'),
            'create_time': self.get_req_time('create_time'),
        }

        SearchContent = request.args.get('SearchContent') or ''
        selectSearchType = request.args.get('selectSearchType') or ''
        SearchContent = SearchContent.strip()
        selectSearchType = selectSearchType.strip()
        if selectSearchType.strip() and SearchContent.strip():
            if selectSearchType == 'merchant_id':
                fff.update({'merchant_id': SearchContent})
            if selectSearchType == 'merchant_name':
                merchant_data = MerchantTable.find_one({'merchant_name': SearchContent}) or {}
                fff.update({'merchant_id': merchant_data.get('merchant_id') or ''})
            if selectSearchType == 'order_id':
                fff.update({'order_id': SearchContent})
            if selectSearchType == 'channel_order_id':
                fff.update({'channel_order_id': SearchContent})
            if selectSearchType == 'merchant_order_id':
                fff.update({'merchant_order_id': SearchContent})
            if selectSearchType == 'amount':
                fff.update({'amount': SearchContent})
            if selectSearchType == 'note':
                fff.update({'note': {'$regex': SearchContent}})
        return fff

    def update_result_data(self):
        muid = self.kwargs.get('muid')
        merchant_data = MerchantTable.find_one({'uuid': muid}) or {}
        country = merchant_data.get('country') or ''
        datas = []
        wt_datas = WalletTypesTable.find_many({'country': country})
        for data in wt_datas:
            datas.append({
                'uuid': data['uuid'],
                'name': data['name'],
            })
        return {'wt_datas': datas}

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        for da in all_datas:
            merchant_data = MerchantTable.find_one({'uuid': da.get('merchant_uuid')}) or {}
            da['merchant_id'] = merchant_data.get('merchant_id')
            da['merchant_name'] = merchant_data.get('merchant_name')
            datas.append(da)

        self.context['all_datas']=datas

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.merchantCashflowExport):
            if self.action == 'export_order':
                filter_dict = self.get_filter_dict()
                cc = self.MCLS.count(filter_dict)
                if cc > 500000:
                    return self.xtjson.json_params_error('导出数据量不能大于500000！')

                datas = self.MCLS.find_many(filter_dict, sort=[['bill_statement_index', -1]])
                absolute_folter = os.path.join(current_app.root_path, self.project_static_folder)
                FOLDER_name = self.current_admin_dict.get('uuid')
                export_folder = os.path.join(absolute_folter, ASSETS_FOLDER, EXPORT_FOLDER, FOLDER_name)
                filename = generate_unique_number() + '.xlsx'
                _out_data_dict = {
                    'filename': filename,
                    'statu': EXPORT_STATU.ongoing,
                    'path': os.path.join(export_folder, filename).replace(absolute_folter, ''),
                    'total': len(datas),
                    'out_count': 0,
                    'note': '商户资金流水-' + datetime.datetime.now().strftime('%Y%m%d%H%M%S'),
                    'admin_uuid': self.current_admin_dict.get('uuid'),
                }
                uuid = ExportDataModel.insert_one(_out_data_dict)
                threading.Thread(target=self.exportData, args=(datas, uuid, export_folder, filename)).start()
                self.add_SystemLog(f'导出商户资金流水！', method='POST')
                return self.xtjson.json_result(message='数据导出中，请稍后到"导出文件"中查看数据！')


# 商户内充列表
class RechargeMoneyView(CmsTableViewBase):
    add_url_rules = [['/rechargeMoney', 'rechargeMoney']]
    per_page = 30
    MCLS = RechargeMoneyTable
    title = '内充列表'
    permission = CMS_PERMISSION_ALL.rechargeMoneyListManage

    def get_filter_dict(self):
        fff = {'create_time': self.get_req_time('create_time')}
        merchant_name = request.args.get('merchant_name')
        if merchant_name and merchant_name.strip():
            mdata = MerchantTable.find_one({'merchant_name': merchant_name.strip()}) or {}
            fff['merchant_id'] = mdata.get('merchant_id')

        operate_user_name = request.args.get('operate_user_name')
        if operate_user_name and operate_user_name.strip():
            udata = CmsUserTable.find_one({'account': operate_user_name.strip()}) or {}
            fff['operate_user_uuid'] = udata.get('uuid')

        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas') or []
        datas = []
        for dd in all_datas:
            udata = CmsUserTable.find_one({'uuid': dd.get('operate_user_uuid')})
            dd['operate_user_name'] = udata.get('account')
            merchant_data = MerchantTable.find_one({'merchant_id': dd.get('merchant_id')})
            dd['merchant_id'] = merchant_data.get('merchant_id')
            dd['merchant_name'] = merchant_data.get('merchant_name')
            datas.append(dd)
        self.context['all_datas'] = datas

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.rechargeMoneyTotal):
            if self.action == 'getTotalData':
                _fff = self.get_filter_dict()
                qurey_datas_t1_1 = self.MCLS.collection().aggregate([
                    {"$match": _fff},
                    {"$group": {"_id": None, "amount": {"$sum": '$amount'}, "repay_amount": {"$sum": '$repay_amount'}}},
                ])
                # 总支付笔数
                qurey_datas_t1_2 = list(qurey_datas_t1_1)
                actual_amount_total, repay_amount_total = 0, 0
                if qurey_datas_t1_2:
                    # 总支付金额
                    actual_amount_total = qurey_datas_t1_2[0].get('amount')
                    # 总支付手续费
                    repay_amount_total = qurey_datas_t1_2[0].get('repay_amount')
                _result = {
                    # 总金额
                    'actual_amount_total': self.format_money(actual_amount_total),
                    # 总手续费
                    'repay_amount_total': self.format_money(repay_amount_total),
                }
                return self.xtjson.json_result(data=_result)


# 金额扣除列表
class reduceMoneyListView(CmsTableViewBase):
    add_url_rules = [['/reduceMoney', 'reduceMoneyListView']]
    per_page = 30
    MCLS = reduceMoneyTable
    title = '金额扣除记录'
    permission = CMS_PERMISSION_ALL.reduceMoneyListManage

    def get_filter_dict(self):
        fff = {'create_time': self.get_req_time('create_time')}

        merchant_name = request.args.get('merchant_name')
        if merchant_name and merchant_name.strip():
            mdata = MerchantTable.find_one({'merchant_name': merchant_name.strip()}) or {}
            fff['merchant_id'] = mdata.get('merchant_id')

        user_name = request.args.get('user_name')
        if user_name and user_name.strip():
            udata = CmsUserTable.find_one({'account': user_name.strip()}) or {}
            fff['operate_user_uuid'] = udata.get('uuid')

        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas') or []
        datas = []
        for dd in all_datas:
            udata = CmsUserTable.find_one({'uuid': dd.get('operate_user_uuid')})
            dd['user_name'] = udata.get('account')
            merchant_data = MerchantTable.find_one({'merchant_id': dd.get('merchant_id')})
            dd['merchant_id'] = merchant_data.get('merchant_id') or ''
            dd['merchant_name'] = merchant_data.get('merchant_name') or ''
            datas.append(dd)

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.reduceMoneyTotal):
            if self.action == 'getTotalData':
                _fff = self.get_filter_dict()
                qurey_datas_t1_1 = self.MCLS.collection().aggregate([
                    {"$match": _fff},
                    {"$group": {"_id": None, "amount": {"$sum": '$amount'}}},
                ])
                # 总支付笔数
                qurey_datas_t1_2 = list(qurey_datas_t1_1)
                kc_amount_total = 0
                if qurey_datas_t1_2:
                    # 总扣除金额
                    kc_amount_total = qurey_datas_t1_2[0].get('amount')
                _result = {
                    # 总扣除金额
                    'kc_amount_total': self.format_money(kc_amount_total),
                }
                return self.xtjson.json_result(data=_result)


# 提现申请
class WithdrawListView(CmsTableViewBase):
    add_url_rules = [['/withdrawList', 'withdrawList']]
    per_page = 30
    MCLS = WithdrawTable
    title = '提现申请'
    permission = CMS_PERMISSION_ALL.withdrawManage

    def exportData(self, datas, log_uuid, export_folder, filename):
        ''' 导出数据 '''
        export_data = ExportDataModel.find_one({'uuid': log_uuid})
        if not export_data:
            return
        try:
            if not os.path.exists(export_folder):
                os.makedirs(export_folder)
            crr_count = 0

            wb = Workbook()
            wa = wb.active
            row = 1
            header = ['申请时间', '收款银行', '收款银行卡', '持卡人姓名', '结算金额', '结算状态']
            for h in range(len(header)):
                wa.cell(row=row, column=h + 1, value=header[h])

            for data in datas:
                row += 1
                bankcard_data = MerchantBankCardTable.find_one({
                    'uuid': data.get('bankcard_uuid'),
                    '$or': [
                        {'delete_flag': {'$exists': False}},
                        {'delete_flag': {'$eq': False}},
                    ],
                }) or {}
                bank_data = BankTable.find_one({'uuid': bankcard_data.get('bank_uid')}) or {}
                wa.cell(row=row, column=1, value=self.format_time_func(data.get('create_time')))
                wa.cell(row=row, column=2, value=bank_data.get('shortName') or '')
                wa.cell(row=row, column=3, value=data.get('bankcard_account') or '')
                wa.cell(row=row, column=4, value=data.get('payee_username') or '')
                wa.cell(row=row, column=5, value=data.get('amount') or '')
                wa.cell(row=row, column=6, value=WITHDRAW_STATUS.name_dict.get(data.get('statu')))
                crr_count += 1
                if crr_count % 100 == 0:
                    export_data['out_count'] = crr_count
                    ExportDataModel.save(export_data)

            file_path = os.path.join(export_folder, filename)
            wb.save(file_path)
            export_data['out_count'] = crr_count
            export_data['statu'] = EXPORT_STATU.successed
            ExportDataModel.save(export_data)
            return True
        except Exception as e:
            export_data['note'] = str(e)
            export_data['statu'] = EXPORT_STATU.failed
            ExportDataModel.save(export_data)
            return

    def get_filter_dict(self):
        fff = {'create_time': self.get_req_time('create_time')}

        merchant_name = request.args.get('merchant_name')
        if merchant_name and merchant_name.strip():
            merchant_data = MerchantTable.find_one({'merchant_name': merchant_name.strip()}) or {}
            fff['merchant_uuid'] = merchant_data.get('uuid') or ''
        merchant_id = request.args.get('merchant_id')
        if merchant_id and merchant_id.strip():
            merchant_data = MerchantTable.find_one({'merchant_id': merchant_id.strip()}) or {}
            fff['merchant_uuid'] = merchant_data.get('uuid') or ''

        bankcard_account = request.args.get('bankcard_account')
        if bankcard_account and bankcard_account.strip():
            bankcard_data = MerchantBankCardTable.find_one({
                'account': bankcard_account.strip(),
                '$or': [
                    {'delete_flag': {'$exists': False}},
                    {'delete_flag': {'$eq': False}},
                ],
            }) or {}
            fff['bankcard_uuid'] = bankcard_data.get('uuid') or ''

        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        for da in all_datas:
            merchant_data = MerchantTable.find_one({'uuid': da.get('merchant_uuid')})
            da['merchant_id'] = merchant_data.get('merchant_id')
            da['merchant_name'] = merchant_data.get('merchant_name')
            adminuser = CmsUserTable.find_one({'uuid': da.get('admin_uuid')})
            da['admin_user'] = adminuser.get('account')
            datas.append(da)
        self.context['all_datas'] = datas

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.withdrawExport):
            if self.action == 'export_order':
                filter_dict = self.get_filter_dict()
                datas = WithdrawTable.find_many(filter_dict, sort=[['order_time', 1]])
                absolute_folter = os.path.join(current_app.root_path, self.project_static_folder)
                FOLDER_name = self.current_admin_dict.get('uuid')
                export_folder = os.path.join(absolute_folter, ASSETS_FOLDER, EXPORT_FOLDER, FOLDER_name)
                filename = generate_unique_number() + '.xlsx'
                _out_data_dict = {
                    'filename': filename,
                    'statu': EXPORT_STATU.ongoing,
                    'path': os.path.join(export_folder, filename).replace(absolute_folter, ''),
                    'total': len(datas),
                    'out_count': 0,
                    'note': '订单数据-' + datetime.datetime.now().strftime('%Y%m%d%H%M%S'),
                    'admin_uuid': self.current_admin_dict.get('uuid'),
                }
                uuid = ExportDataModel.insert_one(_out_data_dict)
                threading.Thread(target=self.exportData, args=(datas, uuid, export_folder, filename)).start()
                self.add_SystemLog(f'导出订单数据！', method='POST')
                return self.xtjson.json_result(message='数据导出中，请稍后到"导出文件"中查看数据！')
        if self.check_permission(CMS_PERMISSION_ALL.withdrawTotal):
            if self.action == 'getTotalData':
                filter_dict = self.get_filter_dict()
                fields = self.MCLS.fields()
                statu, res = self.search_func(fields)
                if statu:
                    filter_dict.update(res[0])
                _data = MgrTotalCls.sys_withdraw_total_func(filter_dict)

                self.add_SystemLog(f'统计数据！', method='POST')
                return self.xtjson.json_result(data=_data)

    def post_data_other_way(self):
        # 通过申请
        if self.check_permission(CMS_PERMISSION_ALL.withdrawSuccess):
            if self.action == 'withdrawSuccess':
                merchant_data = MerchantTable.find_one({'uuid': self.data_dict.get('merchant_uuid')})
                if not merchant_data:
                    return self.xtjson.json_params_error('数据异常！')

                if self.data_dict.get('statu') != WITHDRAW_STATUS.review:
                    return self.xtjson.json_params_error('已处理！请勿重复操作！')

                _data = {
                    'statu': WITHDRAW_STATUS.success,
                    'admin_uuid': self.current_admin_dict.get('uuid'),
                    'dealwith_time': datetime.datetime.now(),
                }
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': _data})
                self.add_SystemLog(f'通过提现申请，数据UUID:{self.data_uuid}')
                return self.xtjson.json_result()
        # 拒绝申请
        if self.check_permission(CMS_PERMISSION_ALL.withdrawReject):
            if self.action == 'withdrawReject':
                merchant_data = MerchantTable.find_one({'uuid': self.data_dict.get('merchant_uuid')})
                if not merchant_data:
                    return self.xtjson.json_params_error('数据异常！')

                if self.data_dict.get('statu') != WITHDRAW_STATUS.review:
                    return self.xtjson.json_params_error('已处理！请勿重复操作！')

                amount = self.data_dict.get('amount') or 0
                repay_amount = self.data_dict.get('repay_amount') or 0
                _aa = amount + repay_amount

                withdraw_data = {
                    'statu': WITHDRAW_STATUS.reject,
                    'admin_uuid': self.current_admin_dict.get('uuid'),
                    'data_uuid': self.data_uuid
                }
                _mbs_data = {
                    'order_id': self.data_dict.get('order_id'),
                    'merchant_uuid': self.data_dict.get('merchant_uuid'),
                    'amount': amount,
                    'repay_amount': repay_amount,
                    'withdraw_data': withdraw_data,
                    'note': '',
                    'bill_type': BILL_STATEMEN_TYPES.GOBACK_SETTLEMENT,
                    'wallet_type_uuid': self.data_dict.get('wallet_type_uuid'),
                    'funds_amount': _aa,
                }
                mch_consume_fund_changes(self.data_dict.get('merchant_id'), {'data': json.dumps(_mbs_data)})

                _statu = False
                for i in range(6):
                    if MerFundflowTable.find_one({
                        'bill_type': BILL_STATEMEN_TYPES.GOBACK_SETTLEMENT,
                        'order_id': self.data_dict.get('order_id'),
                        'merchant_uuid': self.data_dict.get('merchant_uuid'),
                    }):
                        _statu = True
                        break
                    time.sleep(1)
                if not _statu:
                    return self.xtjson.json_params_error('拒绝结算申请失败！')

                self.add_SystemLog(f'拒绝结算申请，数据uuid:{self.data_uuid}')
                return self.xtjson.json_result()
        # 更新备注
        if self.check_permission(CMS_PERMISSION_ALL.withdrawUpdateNote):
            if self.action == 'updateNote':
                note = self.request_data.get('note') or ''
                self.MCLS.update_one({'_id': self.data_dict['_id']}, {'$set': {
                    'note': note.strip()
                }})
                self.add_SystemLog(f'提现申请，更新备注，数据uuid:{self.data_uuid}')
                return self.xtjson.json_result()


