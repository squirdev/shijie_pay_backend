import os, random, datetime, threading, json, string, shortuuid
from openpyxl import Workbook
from flask import render_template, current_app, request, abort
from .view_base import FormViewBase, TableViewBase
from common_utils.utils_funcs import getDayDateSilce, generate_unique_number
from models.mer_table import (
    MerchantTable, MerchantBankCardTable, WithdrawTable, MerFundflowTable, merExportDataModel, MerClassifyTunnelTable,
    WalletTypesTable, MchWalletTable, MerchantSubTable, MerchantRoleTable
)
from models.pay_table import BankTable, TunnelTable, CollectionOrderTable
from constants import (
    WITHDRAW_STATUS, BILL_STATEMEN_TYPES, CallbackState, ASSETS_FOLDER, EXPORT_FOLDER, EXPORT_STATU, PAY_STATUS, COUNTRYS, MCH_PERMISSION_ALL, ROlE_ALL
)
from modules.site_mod.google_verify import GooleVerifyCls
from models.payout_table import payoutOrderTable, payountConfigTable
from modules.view_helpres.total_func import MchTotalCls, MerchantForm
from models.third_party_table import ThreePartyTable
from modules.view_helpres.view_func import mch_consume_fund_changes, system_generate_unique_order_id
from models.site_table import TelegramSendMessageTable
from modules.view_helpres.view_utils import get_ip



class mchTotalDataView(FormViewBase):
    add_url_rules = [['/mchTotalData', 'merchant_index']]
    title = '商户数据统计'

    def post_other_way(self):
        if self.action == 'homeTotalData':
            ffb = {
                'merchant_id': self.current_user_dict.get('merchant_id')
            }
            # 代收-今日订单数量
            time_start, time_end = getDayDateSilce()
            fff2 = {
                'order_time': {'$gte':time_start, '$lte': time_end},
                'merchant_id': self.current_user_dict.get('merchant_id')
            }
            payment_order_count = CollectionOrderTable.count(fff2) or 0

            fff2['pay_statu'] = PAY_STATUS.ispay
            fff2.update(ffb)
            # 代收成功率
            payment_success_count = CollectionOrderTable.count(fff2)
            if payment_order_count == 0:
                success_rate = 0
            else:
                success_rate = round(payment_success_count / payment_order_count * 100, 2)

            # 今日代收订单金额
            qurey_datas_t3_1 = CollectionOrderTable.collection().aggregate([
                {"$match": fff2},
                {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}}},
            ])
            qurey_datas_t3_2 = list(qurey_datas_t3_1)
            payment_order_amount = 0
            if qurey_datas_t3_2:
                payment_order_amount = qurey_datas_t3_2[0].get('order_amount')

            # 代付-今日订单数量
            time_start, time_end = getDayDateSilce()
            fff3 = {
                'order_time': {'$gte':time_start, '$lte': time_end},
                'merchant_id': self.current_user_dict.get('merchant_id'),
            }
            payout_order_count = payoutOrderTable.count(fff3)
            fff3.update(ffb)

            # 今日代付金额
            fff3['pay_statu'] = PAY_STATUS.ispay
            qurey_datas_t3_1 = payoutOrderTable.collection().aggregate([
                {"$match": fff3},
                {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}}},
            ])
            qurey_datas_t3_2 = list(qurey_datas_t3_1)
            day_df_actual_amount = 0
            if qurey_datas_t3_2:
                day_df_actual_amount = qurey_datas_t3_2[0].get('order_amount')

            # 获取今天的日期
            today = datetime.datetime.today()
            # 初始化结果列表
            date_dates = []
            # 获取今天和过去7天的日期范围
            for i in range(7):
                # 获取今天之前的日期
                day = today - datetime.timedelta(days=i)

                # 每天的起始时间和结束时间
                start_time = day.replace(hour=0, minute=0, second=0, microsecond=0)
                end_time = day.replace(hour=23, minute=59, second=59, microsecond=999999)

                # 将结果添加到列表中
                date_dates.append({
                    "date": day.date(),
                    "start_time": start_time,
                    "end_time": end_time
                })

            zt_datas = {}
            for dt in date_dates:
                date = dt.get('date')
                start_time = dt.get('start_time')
                end_time = dt.get('end_time')
                fff2 = {
                    'order_time': {'$gte': start_time, '$lte': end_time},
                    'merchant_id': self.current_user_dict.get('merchant_id'),
                }
                fff2.update(ffb)
                _count1 = CollectionOrderTable.count(fff2)
                fff2 = {'order_time': {'$gte': start_time, '$lte': end_time}}
                fff2.update(ffb)
                _count2 = payoutOrderTable.count(fff2)
                zt_datas[str(date)] = {'payment_order_count': _count1, 'payout_order_count': _count2}

            balance = 0
            if self.current_mch_account:
                wwdatas = MchWalletTable.find_many({'mch_uuid': self.current_user_dict.get('uuid')}) or []
            else:
                wwdatas = MchWalletTable.find_many({'mch_uuid': self.current_user_dict.get('merchant_uuid')}) or []

            wallet_datas = []
            for wdata in wwdatas:
                wallet_data = WalletTypesTable.find_one({'uuid': wdata.get('wallet_type_uuid')}) or {}
                wallet_datas.append({
                    'name': wallet_data.get('name'),
                    'balance_amount': wdata.get('balance_amount'),
                    'freeze_amount': wdata.get('freeze_amount'),
                })
                balance += wallet_data.get('balance_amount') or 0

            _data = {
                # 普通钱包余额
                "balance_amount": balance,
                "wallet_datas": wallet_datas,

                # 今日代收订单量
                "payment_order_count": payment_order_count,
                # 进入代收订单金额
                "payment_order_amount": payment_order_amount,
                # 代付-今日订单数量
                "payout_order_count": payout_order_count,
                # 代付-今日代付金额
                "day_df_actual_amount": day_df_actual_amount,
                "success_rate": success_rate,
            }
            result = {
                # 今日数据统计
                'dayTotalData': _data,
                # 代收成功率
                'payment_success_rate': success_rate,
                # 近一周统计数据
                'zt_datas': zt_datas,
            }
            return self.xtjson.json_result(data=result)
        if self.action == 'getChannelData':
            date = self.request_data.get('date')
            if not date:
                start_time, end_time = getDayDateSilce()
            else:
                start_time, end_time = self.by_silce(date)
            order_time = {'$gte': start_time, '$lte': end_time}
            tunnel_datas = TunnelTable.find_many({
                'country': self.current_user_dict.get('country'),
            })
            datas = []
            for tunnel_data in tunnel_datas:
                order_count = CollectionOrderTable.count({
                    'tunnel_uuid': tunnel_data.get('uuid'),
                    'merchant_id': self.current_user_dict.get('merchant_id'),
                    'order_time': order_time,
                })
                pay_success_count = CollectionOrderTable.count({
                    'tunnel_uuid': tunnel_data.get('uuid'),
                    'merchant_id': self.current_user_dict.get('merchant_id'),
                    'pay_statu': PAY_STATUS.ispay,
                    'order_time': order_time,
                    'callback_statu': CallbackState.SUCCESS,
                })
                if not order_count:
                    success_rate = 0
                else:
                    success_rate = round((pay_success_count / order_count * 100), 4)
                datas.append({
                    'tunnel_name': tunnel_data.get('tunnel_name'),
                    'code': tunnel_data.get('code'),
                    'order_count': order_count,
                    'pay_success_count': pay_success_count,
                    'success_rate': success_rate,
                })
            return self.xtjson.json_result(data=datas)


# 获取信息
class getMchConstInfoView(FormViewBase):
    add_url_rules = [['/mchConst', 'getMchConstInfoView']]

    def post_other_way(self):
        action = self.request_data.get('action')
        if action == 'getPermissions':
            return self.xtjson.json_result(data=MCH_PERMISSION_ALL.PER)
        if action == 'getRoles':
            role_datas = MerchantRoleTable.find_many({'merchant_uuid': self.mch_uuid}) or []
            _dds = []
            for data in role_datas:
                _dds.append({
                    'name': data.get('name'),
                    'role_code': data.get('role_code'),
                })
            return self.xtjson.json_result(data=_dds)
        return self.xtjson.json_params_error()


# 商户信息
class MerchantUserView(FormViewBase):
    add_url_rules = [['/mchUser', 'merchant_user']]
    title = '商户信息'
    MCLS = MerchantTable

    def post_other_way(self):
        if self.action == 'resetPassword':
            password = self.request_data.get('password')
            verify_code = self.request_data.get('verify_code')

            if not password or not password.strip():
                return self.xtjson.json_params_error('请输入新密码！')

            if not verify_code or not verify_code.strip():
                return self.xtjson.json_params_error('请输入GOOGLE验证码！')

            if len(password.strip()) < 6:
                return self.xtjson.json_params_error('登录密码应为6~18位之间！')

            if len(password.strip()) > 18:
                return self.xtjson.json_params_error('登录密码应为6~18位之间！')

            if not password.strip().isalnum():
                return self.xtjson.json_params_error('密码应是字母和数字组成！')

            google_key = self.current_user_dict.get('google_key')
            if not google_key:
                google_key = self.current_user_dict.get('uuid')
            googleObj = GooleVerifyCls(
                pwd=google_key, s_label=self.project_other_config.get('GOOGLR_LABLE_MCH'),
                account=self.current_user_dict.get('account')
            )
            if not googleObj.check_goole_code(verify_code):
                return self.xtjson.json_params_error('GOOGLE验证码输入错误!')

            if self.current_mch_account:
                self.MCLS.update_one({'uuid': self.current_user_dict.get('uuid')}, {'$set': {
                    'password': self.MCLS.encry_password(password.strip()),
                }})
            else:
                MerchantSubTable.update_one({'uuid': self.current_user_dict.get('uuid')}, {'$set': {
                    'password': self.MCLS.encry_password(password.strip()),
                }})
            self.add_log('修改账户密码成功！')
            return self.xtjson.json_result()
        if self.action == 'getMchInfo':
            role_data = MerchantRoleTable.find_one({'role_code': self.current_user_dict.get('role_code') or ''})
            if not role_data:
                role_data = {}
            _data = {
                "country": COUNTRYS.COUNTRY_DICT.get(self.current_user_dict.get("country")),
                "account": self.current_user_dict.get('account'),
                "permissions": role_data.get('permissions') or [],
            }
            if self.current_mch_account:
                _data.update({
                    "merchant_name": self.current_user_dict.get('merchant_name'),
                    "merchant_id": self.current_user_dict.get('merchant_id'),
                    "payment_rate": self.current_user_dict.get('payment_rate'),
                    "issued_money_rate": self.current_user_dict.get('issued_money_rate'),
                    "recharge_money_rate": self.current_user_dict.get('recharge_money_rate'),
                    "role_code": ROlE_ALL.MCH_SUPER_ADMIN,
                })
            else:
                _data.update({
                    "merchant_name": self.mch_dict.get('merchant_name'),
                    "merchant_id": self.mch_dict.get('merchant_id'),
                    "payment_rate": self.mch_dict.get('payment_rate'),
                    "issued_money_rate": self.mch_dict.get('issued_money_rate'),
                    "recharge_money_rate": self.mch_dict.get('recharge_money_rate'),
                    "role_code": role_data.get('role_code') or '',
                })

            if self.current_mch_account:
                mch_uuid = self.current_user_dict.get('uuid')
                merchant_classify_uuid = self.current_user_dict.get('merchant_classify_uuid')
            else:
                mch_uuid = self.current_user_dict.get('merchant_uuid')
                merchant_classify_uuid = self.mch_dict.get('merchant_classify_uuid')

            balance = 0
            wwdatas = MchWalletTable.find_many({'mch_uuid': mch_uuid}) or []
            wallet_datas = []
            for wdata in wwdatas:
                wallet_data = WalletTypesTable.find_one({'uuid': wdata.get('wallet_type_uuid')}) or {}
                wallet_datas.append({
                    'name': wallet_data.get('name'),
                    'balance_amount': wdata.get('balance_amount'),
                    'freeze_amount': wdata.get('freeze_amount'),
                })
                balance += wallet_data.get('balance_amount') or 0
            _data['balance_amount'] = balance
            _data['wallet_datas'] = wallet_datas

            tunnel_datas = []
            mch_classify_datas = MerClassifyTunnelTable.find_many({
                'classify_uuid': merchant_classify_uuid,
            })
            for data in mch_classify_datas:
                tunnel_data = TunnelTable.find_one({'uuid': data.get('tunnel_uuid')}) or {}
                tunnel_datas.append({
                    "name": tunnel_data.get('tunnel_name') or '',
                    "rate": data.get('rate') or 0,
                })
            _data['tunnel_datas'] = tunnel_datas
            return self.xtjson.json_result(data=_data)
        if self.action == 'get_secret_key':
            verify_code = self.request_data.get('google_key')
            google_key = self.current_user_dict.get('google_key')
            if not google_key:
                google_key = self.current_user_dict.get('uuid')
            googleObj = GooleVerifyCls(
                pwd=google_key, s_label=self.project_other_config.get('GOOGLR_LABLE_MCH'),
                account=self.current_user_dict.get('account')
            )
            if not googleObj.check_goole_code(verify_code):
                return self.xtjson.json_params_error('GOOGLE验证码输入错误!')

            if self.mch_dict.get('is_locking'):
                return self.xtjson.json_params_error('密钥已锁定！请先进行解锁操作！')

            if self.current_mch_account:
                secret_key = self.current_user_dict.get('secret_key')
            else:
                secret_key = self.mch_dict.get('secret_key')

            _text = '🚫🚫【商户端查看商户秘钥】🚫🚫\n'
            _text += f'商户id: {self.mch_dict.get("merchant_id")}\n'
            _text += f'商户账户: {self.mch_dict.get("account")}\n'
            _text += f'操作人: {self.current_user_dict.get("account")}\n'
            _text += f'操作IP: {get_ip()}\n'
            _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
            TelegramSendMessageTable.insert_one({
                'sned_state': False,
                'text': _text,
                'send_monitor_group': True,
            })
            MerchantTable.update_one({'_id': self.mch_dict.get('_id')}, {'$set': {
                'is_locking': True,
                'is_unlock': False,
            }})
            self.add_log('获取商户秘钥', self.current_user_dict.get('uuid'))
            return self.xtjson.json_result(data={'secret_key': secret_key})


# 账户管理
class subMerchantListView(TableViewBase):
    add_url_rules = [['/subMerchantList', 'subMerchantList']]
    title = '商户子账户'
    MCLS = MerchantSubTable
    per_page = 30
    permission = MCH_PERMISSION_ALL.subMerchantList

    def get_filter_dict(self):
        fff = {}
        fff.update({
            'merchant_uuid': self.mch_uuid,
        })
        return fff

    def post_other_way(self):
        if self.action == 'addAccount':
            account_name = self.request_data.get('account_name') or ''
            account = self.request_data.get('account') or ''
            password = self.request_data.get('password') or ''
            note = self.request_data.get('note') or ''
            role_code = self.request_data.get('role_code') or ''
            if not account or not password or not account_name or not role_code:
                return self.xtjson.json_params_error('缺少数据！')
            _data = self.MCLS.find_one({
                # 'merchant_uuid': self.mch_uuid,
                'account': account.strip(),
            })
            if _data:
                return self.xtjson.json_params_error('该账户已存在！')

            _statu, _res = self.check_password(password.strip())
            if not _statu:
                return self.xtjson.json_params_error(_res)

            _form_data = {
                'account': account.strip(),
                'account_name': account_name.strip(),
                'password': self.MCLS.encry_password(password.strip()),
                'merchant_uuid': self.mch_uuid,
                'note': note.strip(),
                'sub_account': True,
                'role_code': role_code.strip(),
            }
            self.MCLS.insert_one(_form_data)
            self.add_log(f'添加商户子账户！商户id: {_data.get("merchant_id")}，新增子账户：{account}', self.current_user_dict.get('uuid'))
            return self.xtjson.json_result()

    def post_data_other_way(self):
        if self.data_dict.get('merchant_uuid') != self.mch_uuid:
            return self.xtjson.json_params_error()
        if self.check_permission(MCH_PERMISSION_ALL.mchSubEdit):
            if self.action == 'editAccount':
                account_name = self.request_data.get('account_name') or ''
                account = self.request_data.get('account') or ''
                note = self.request_data.get('note') or ''
                role_code = self.request_data.get('role_code') or ''
                if not account or not account_name or not role_code.strip():
                    return self.xtjson.json_params_error('缺少数据！')
                _data = self.MCLS.find_one({
                    # 'merchant_uuid': self.mch_uuid,
                    'account': account.strip(),
                })
                if _data.get('uuid') != self.data_uuid:
                    return self.xtjson.json_params_error('该账户已存在！')
                _form_data = {
                    'account': account.strip(),
                    'account_name': account_name.strip(),
                    'merchant_uuid': self.mch_uuid,
                    'note': note.strip(),
                    'role_code': role_code.strip(),
                }
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': _form_data})
                self.add_log(f'编辑商户子账户！商户id: {_data.get("merchant_id")}，子账户：{account}，内容：{json.dumps(_form_data)}', self.current_user_dict.get('uuid'))
                return self.xtjson.json_result()
        if self.check_permission(MCH_PERMISSION_ALL.mchSubDel):
            if self.action == 'deleteAccount':
                self.MCLS.delete_one({'_id': self.data_dict.get('_id')})
                self.add_log(f'删除商户子账户！商户uuid: {self.data_dict.get("merchant_uuid")}，新增子账户：{self.data_dict.get("account")}', self.current_user_dict.get('uuid'))
                return self.xtjson.json_result()
        if self.check_permission(MCH_PERMISSION_ALL.mchSubUpdateStatu):
            if self.action == 'updateStatu':
                if self.data_dict.get('statu'):
                    self.data_from['statu'] = False
                else:
                    self.data_from['statu'] = True
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': self.data_from})
                self.add_log(f'{ "开启" if self.data_from["statu"] else "关闭" }商户子账户！商户uuid: {self.data_dict.get("merchant_uuid")}，新增子账户：{self.data_dict.get("account")}', self.current_user_dict.get('uuid'))
                return self.xtjson.json_result()
        if self.check_permission(MCH_PERMISSION_ALL.mchSubUpdatePasswd):
            if self.action == 'updatePwd':
                google_code = self.request_data.get('google_key')
                password = self.request_data.get('password')
                if not google_code or not password:
                    return self.xtjson.json_params_error('缺少数据！')

                statu, _res = self.check_password(password.strip())
                if not statu:
                    return self.xtjson.json_params_error(_res)

                google_key = self.current_user_dict.get('google_key')
                if not google_key:
                    google_key = self.current_user_dict.get('uuid')
                s_label = current_app.config.get('PROJ_OTHER_CONFIG').get('GOOGLR_LABLE_MCH')
                googleObj = GooleVerifyCls(
                    pwd=google_key, s_label=s_label,
                    account=self.current_user_dict.get('account')
                )
                if not googleObj.check_goole_code(google_code):
                    return self.xtjson.json_params_error('Google码错误！')
                self.MCLS.update_one({'_id': self.data_dict['_id']}, {'$set': {
                    "password": self.MCLS.encry_password(password.strip()),
                }})
                self.add_log(f'修改商户密码，商户id:{self.data_dict.get("merchant_id")}', self.current_user_dict.get('uuid'))
                return self.xtjson.json_result()
        if self.check_permission(MCH_PERMISSION_ALL.CatMchSubGoogleCode):
            if self.action == 'getGoogleQrcode':
                pwd = self.data_dict.get('google_key')
                if not pwd:
                    pwd = self.data_dict.get('uuid')
                s_label = current_app.config.get('PROJ_OTHER_CONFIG').get('GOOGLR_LABLE_MCH')
                google_cls = GooleVerifyCls(pwd=pwd, account=self.data_dict.get('account'), s_label=s_label)
                generate_qrcode = google_cls.secret_generate_qrcode()
                self.add_log(f'查看子账户google码，子账户:{self.data_dict.get("account")}')
                return self.xtjson.json_result(data={'generate_qrcode': generate_qrcode})
        if self.check_permission(MCH_PERMISSION_ALL.UpdateMchSubGoogleCode):
            if self.action == 'updateGooglePwd':
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {'google_key': shortuuid.uuid()}})
                self.add_log(f'更新子账户google码，子账户:{self.data_dict.get("account")}')
                return self.xtjson.json_result()


# 账户角色
class MchRoleListView(TableViewBase):
    add_url_rules = [['/mchRole', 'MchRoleListView']]
    title = '账户角色'
    per_page = 30
    sort = [['create_time', -1]]
    MCLS = MerchantRoleTable
    permission = MCH_PERMISSION_ALL.mchRole

    def get_filter_dict(self):
        fff = {}
        fff.update({
            'merchant_uuid': self.mch_uuid,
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
        name = self.request_data.get('name')
        note = self.request_data.get('note')
        if not name:
            return self.xtjson.json_params_error('缺少数据！')
        _data = {
            'name': name.strip(),
            'note': note.strip(),
            'permissions': [],
            'role_code':self.get_role_code(),
            'merchant_uuid': self.mch_uuid,
        }
        _uuid = self.MCLS.insert_one(_data)
        self.add_log(f'添加角色信息！角色UUID：{_uuid},名称:{name}')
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
        self.add_log(f'编辑角色信息！角色UUID：{self.data_dict.get("uuid")},角色名称:{name}')
        return self.xtjson.json_result()

    def post_other_way(self):
        if self.check_permission(MCH_PERMISSION_ALL.mchRoleAdd):
            if self.action == 'add_role_data':
                return self.add_role_data()

    def post_data_other_way(self):
        if self.check_permission(MCH_PERMISSION_ALL.mchRoleEdit):
            if self.action == 'edit_role_data':
                return self.edit_role_data()
        if self.check_permission(MCH_PERMISSION_ALL.mchRoleDel):
            if self.action == 'del':
                if MerchantSubTable.count({'role_code': self.data_dict.get('role_code')}):
                    return self.xtjson.json_params_error('有用户绑定该角色！不可删除！')
                self.MCLS.delete_one({'_id': self.data_dict.get('_id')})
                self.add_log(f'删除角色，角色名称：{self.data_dict.get("name")}，角色UUID：{self.data_uuid}',)
                return self.xtjson.json_result()
        if self.check_permission(MCH_PERMISSION_ALL.mchRoleUpdatePermissions):
            if self.action == 'updatePermissions':
                per = self.request_data.get('perCode') or []
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {'permissions': per}})
                self.add_log(f'修改角色权限，角色UUID:{self.data_dict.get("uuid")}')
                return self.xtjson.json_result()


# 商户银行卡
class MerchantBankCardView(TableViewBase):
    add_url_rules = [['/merchantBankCard', 'merchantBankCard']]
    title = '商户银行卡'
    MCLS = MerchantBankCardTable
    per_page = 30

    def get_repay_amount(self, amount):
        payout_data = payountConfigTable.find_one({}) or {}
        fisbursed_amount_interval = payout_data.get('fisbursed_amount_interval') or []
        repay_amount22 = 0
        for fisbursed_amount in fisbursed_amount_interval:
            amount_min = fisbursed_amount.get('amount_min') or 0
            amount_max = fisbursed_amount.get('amount_max') or 0
            repay_amount_1 = fisbursed_amount.get('amount') or 0
            if not amount_min or not amount_max or not repay_amount_1:
                continue
            repay_amount22 =  repay_amount_1
            break
        issued_money_rate = self.mch_dict.get('issued_money_rate') or 0
        repay_amount = round(issued_money_rate * amount, 2)
        return repay_amount + repay_amount22

    def get_filter_dict(self):
        fff = {
            'merchant_uuid': self.mch_uuid,
            '$or': [
                {'delete_flag': {'$exists': False}},
                {'delete_flag': {'$eq': False}},
            ],
        }
        return fff

    def dealwith_main_context(self):
        datas = []
        all_datas = self.context.get('all_datas') or []
        for da in all_datas:
            _dd = BankTable.find_one({'uuid': da.get('bank_uid')})
            da['bank_code'] = _dd.get('code')
            da['bank_name'] = _dd.get('name')
            datas.append(da)
        self.context['all_datas'] = datas

    def post_other_way(self):
        if self.action == 'add_bankcard':
            bank_uid = self.request_data.get('bank_uid')
            account = self.request_data.get('account')
            account_username = self.request_data.get('account_username')
            note = self.request_data.get('note') or ''
            if not bank_uid or not account or not account_username or not bank_uid.strip() or not account.strip() or not account_username.strip():
                return self.xtjson.json_params_error('缺少数据！')

            bank_data = BankTable.find_one({'uuid': bank_uid})
            if not bank_data:
                return self.xtjson.json_params_error('银行不存在！')

            self.data_from.update({
                'bank_uid': bank_uid,
                'account': account,
                'account_username': account_username,
                'note': note,
                'merchant_uuid': self.mch_uuid,
            })
            self.MCLS.insert_one(self.data_from)
            self.add_log(f'添加商户银行卡成功，银行卡号：{account}', self.current_user_dict.get('uuid'))

            _text = '🚫🚫【商户端添加银行卡】🚫🚫\n'
            _text += f'商户id: {self.mch_dict.get("merchant_id")}\n'
            _text += f'商户账户: {self.mch_dict.get("account")}\n'
            _text += f'银行卡号: {account}\n'
            _text += f'操作人: {self.current_user_dict.get("account")}\n'
            _text += f'操作IP: {get_ip()}\n'
            _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
            TelegramSendMessageTable.insert_one({
                'sned_state': False,
                'text': _text,
                'send_monitor_group': True,
            })

            return self.xtjson.json_result()
        if self.action == 'withdrawal':
            bankcard_uuid = self.request_data.get('bankcard_uuid')
            amount = self.request_data.get('amount')
            wallet_type_uuid = self.request_data.get('wallet_type_uuid')
            if not bankcard_uuid or not amount or not wallet_type_uuid:
                return self.xtjson.json_params_error('缺少数据！')
            try:
                amount = int(amount)
            except:
                self.add_log('提交结算申请,金额输入错误！', self.current_user_dict.get('uuid'))
                return self.xtjson.json_params_error('金额输入错误！')
            if amount <= 0:
                self.add_log('提交结算申请，金额输入错误！', self.current_user_dict.get('uuid'))
                return self.xtjson.json_params_error('金额输入错误！')

            bancardk_data = MerchantBankCardTable.find_one({
                'uuid': bankcard_uuid,
            }) or {}
            if not bancardk_data or bancardk_data.get('delete_flag'):
                self.add_log('提交结算申请，银行卡不存在！', self.current_user_dict.get('uuid'))
                return self.xtjson.json_params_error('银行卡不存在！')

            bank_data = BankTable.find_one({'uuid': bancardk_data.get('bank_uid')}) or {}
            if not bank_data:
                self.add_log('提交结算申请，银行不存在！', self.current_user_dict.get('uuid'))
                return self.xtjson.json_params_error()

            repay_amount = self.get_repay_amount(amount)
            actual_amount = amount + repay_amount

            wallet_type_data = MchWalletTable.find_one({'wallet_type_uuid': wallet_type_uuid, 'mch_uuid':self.mch_uuid}) or {}
            if not wallet_type_data:
                return self.xtjson.json_params_error('数据错误！')
            if wallet_type_data.get('balance_amount') < actual_amount:
                self.add_log('提交结算申请：结算超额！', self.current_user_dict.get('uuid'))
                return self.xtjson.json_params_error('结算超额！')

            order_id = system_generate_unique_order_id()
            withdraw_data = {
                'order_id': order_id,
                'merchant_uuid': self.mch_uuid,
                'amount': amount,
                'repay_amount': repay_amount,
                'actual_amount': actual_amount,
                'wallet_type_uuid': wallet_type_uuid,
                'statu': WITHDRAW_STATUS.review,
                'bankcard_uuid': bankcard_uuid,
                'payee_bank': bank_data.get('code'),
                'payee_bankcard': bancardk_data.get('account'),
                'payee_username': bancardk_data.get('account_username'),
            }
            _mbs_data = {
                'order_id': order_id,
                'merchant_uuid': self.mch_uuid,
                'amount': amount,
                'note': '',
                'repay_amount': repay_amount,
                'bill_type': BILL_STATEMEN_TYPES.SETTLEMENT,
                'wallet_type_uuid': wallet_type_uuid,
                'withdraw_data': withdraw_data,
                'funds_amount': actual_amount,
            }
            mch_consume_fund_changes(self.current_user_dict.get('merchant_id'), {'data': json.dumps(_mbs_data)})
            self.add_log(f'提交结算申请！金额：{amount}', self.current_user_dict.get('uuid'))
            return self.xtjson.json_result()

    def post_data_other_way(self):
        if self.action == 'edit_bankcard':
            bank_uid = self.request_data.get('bank_uid')
            account = self.request_data.get('account')
            account_username = self.request_data.get('account_username')
            note = self.request_data.get('note') or ''
            if not bank_uid or not account or not account_username or not bank_uid.strip() or not account.strip() or not account_username.strip():
                return self.xtjson.json_params_error('缺少数据！')
            
            bank_data = BankTable.find_one({'uuid': bank_uid})
            if not bank_data:
                return self.xtjson.json_params_error('银行不存在！')

            _text = '🚫🚫【商户端修改银行卡信息】🚫🚫\n'
            _text += f'商户id: {self.mch_dict.get("merchant_id")}\n'
            _text += f'商户账户: {self.mch_dict.get("account")}\n'
            _text += f'旧银行卡号: {self.data_dict.get("account")}\n'
            _text += f'新银行卡号: {account}\n'
            _text += f'操作人: {self.current_user_dict.get("account")}\n'
            _text += f'操作IP: {get_ip()}\n'
            _text += f'操作时间: {datetime.datetime.now().strftime("%m-%d %H:%M:%S")}'
            TelegramSendMessageTable.insert_one({
                'sned_state': False,
                'text': _text,
                'send_monitor_group': True,
            })

            self.data_from['bank_uid'] = bank_uid
            self.data_from['account'] = account
            self.data_from['note'] = note
            self.data_from['account_username'] = account_username
            self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': self.data_from})
            self.add_log(f'修改商户银行卡成功，银行卡号：{account}，修改内容：{self.data_from}', self.current_user_dict.get('uuid'))
            return self.xtjson.json_result()
        if self.action == 'del':
            self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {'delete_flag': True}})
            self.add_log(f'删除商户银行卡：{self.data_dict.get("account")}', self.current_user_dict.get('uuid'))
            return self.xtjson.json_result()


# 代收订单
class MerchantOrderListView(TableViewBase):
    add_url_rules = [['/payOrder', 'MerchantOrderListView']]
    title = '代收订单'
    MCLS = CollectionOrderTable
    per_page = 30
    permission = MCH_PERMISSION_ALL.paymentOrder

    def exportData(self, datas, log_uuid, export_folder, filename):
        ''' 导出数据 '''
        export_data = merExportDataModel.find_one({'uuid': log_uuid})
        if not export_data:
            return
        try:
            if not os.path.exists(export_folder):
                os.makedirs(export_folder)
            crr_count = 0

            wb = Workbook()
            wa = wb.active
            row = 1
            header = ['订单号', '商户名称', '商户订单号', '通道类型', '手续费', '订单金额', '支付状态', '回调状态', '订单时间', '回调时间']
            for h in range(len(header)):
                wa.cell(row=row, column=h+1, value=header[h])
            tunel_datas = {}
            for data in datas:
                row += 1

                tunnel_data = tunel_datas.get(data.get('tunnel_uuid'))
                if not tunnel_data:
                    tunnel_data = TunnelTable.find_one({'uuid': data.get('tunnel_uuid')})

                wa.cell(row=row, column=1, value=str(data.get('order_id') or ''))
                wa.cell(row=row, column=2, value=str(self.mch_dict.get('merchant_name') or ''))
                wa.cell(row=row, column=3, value=str(data.get('merchant_order_id') or ''))
                wa.cell(row=row, column=4, value=tunnel_data.get('tunnel_name'))
                wa.cell(row=row, column=5, value=str(data.get('repay_amount') or '0'))
                wa.cell(row=row, column=6, value=str(data.get('order_amount') or '0'))
                pay_statu = ''
                if data.get('pay_statu') == PAY_STATUS.ispay:
                    pay_statu = '已支付'
                if data.get('pay_statu') == PAY_STATUS.pay_failed:
                    pay_statu = '支付失败'
                if data.get('pay_statu') == PAY_STATUS.notpay:
                    pay_statu = '未支付'
                wa.cell(row=row, column=7, value=pay_statu)
                callback_statu_text = ''
                if data.get('callback_statu') == CallbackState.SUCCESS:
                    callback_statu_text = '已回调'
                if data.get('callback_statu') == CallbackState.NOT_CALLEDBACK:
                    callback_statu_text = '未回调'
                if data.get('callback_statu') == CallbackState.FAILED:
                    callback_statu_text = '回调失败'
                wa.cell(row=row, column=8, value=callback_statu_text)
                wa.cell(row=row, column=9, value=data.get('order_time').strftime('%Y-%m-%d %H:%M:%S'))
                callback_time = ''
                if data.get('callback_time'):
                    callback_time = data.get('callback_time').strftime('%Y-%m-%d %H:%M:%S')
                wa.cell(row=row, column=10, value=callback_time)

                crr_count += 1
                if crr_count % 100 == 0:
                    export_data['out_count'] = crr_count
                    merExportDataModel.save(export_data)

            file_path = os.path.join(export_folder, filename)
            wb.save(file_path)
            export_data['out_count'] = crr_count
            export_data['statu'] = EXPORT_STATU.successed
            merExportDataModel.save(export_data)
            return True
        except Exception as e:
            export_data['note'] = str(e)
            export_data['statu'] = EXPORT_STATU.failed
            merExportDataModel.save(export_data)
            return

    def get_filter_dict(self):
        merchant_id = self.mch_dict.get('merchant_id')
        fff = {
            'merchant_id': merchant_id,
            'order_time': self.get_req_time('order_time'),
        }
        callback_time = request.args.get('callback_time')
        if callback_time and callback_time.strip():
            fff.pop('order_time')
            start_time, end_time = self.by_silce(callback_time)
            fff.update({'callback_time': {'$gte': start_time, '$lte': end_time}})
        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        sf_datas = {}
        tunel_datas = {}
        for da in all_datas:

            sf_data = sf_datas.get(da.get('three_party_uuid'))
            if not sf_data:
                sf_data = ThreePartyTable.find_one({'uuid': da.get('three_party_uuid')})
                sf_data[da.get('three_party_uuid')] = sf_data
            da['sf_name'] = sf_data.get('name')

            tunnel_data = tunel_datas.get(da.get('tunnel_uuid'))
            if not tunnel_data:
                tunnel_data = TunnelTable.find_one({'uuid': da.get('tunnel_uuid')})
                tunnel_data[da.get('tunnel_uuid')] = tunnel_data
            da['tunnel_name'] = tunnel_data.get('tunnel_name')  or ''

            da['merchant_name'] = self.mch_dict.get('merchant_name')  or ''
            datas.append(da)
        self.context['all_datas'] = datas

    def post_other_way(self):
        if self.action == 'getTotalData':
            filter_dict = self.get_filter_dict()
            fields = self.MCLS.fields()
            statu, res = self.search_func(fields)
            if not statu:
                return res
            self.add_log(f'代收数据统计!', self.current_user_dict.get('uuid'))
            filter_dict.update(res[0])
            data = MchTotalCls.mb_collection_total_func(filter_dict)
            return self.xtjson.json_result(data=data)
        if self.action == 'export_order':
            filter_dict = self.get_filter_dict()
            fields = self.MCLS.fields()
            statu, res = self.search_func(fields)
            if not statu:
                return res
            filter_dict.update(res[0])
            if filter_dict.get('callback_time'):
                sort = [['callback_time', 1]]
            else:
                sort = [['order_time', 1]]
            datas = CollectionOrderTable.find_many(filter_dict, sort=sort, limit=30000)
            absolute_folter = os.path.join(current_app.root_path, self.project_static_folder)
            export_folder = os.path.join(absolute_folter, ASSETS_FOLDER, EXPORT_FOLDER)
            filename = generate_unique_number() + '.xlsx'
            _out_data_dict = {
                'filename': filename,
                'statu': EXPORT_STATU.ongoing,
                'path': os.path.join(export_folder, filename).replace(absolute_folter, ''),
                'total': len(datas),
                'out_count': 0,
                'note': '代收订单-' + datetime.datetime.now().strftime('%Y%m%d%H%M%S'),
                'merchant_uuid': self.mch_uuid,
            }
            uuid = merExportDataModel.insert_one(_out_data_dict)
            threading.Thread(target=self.exportData, args=(datas, uuid, export_folder, filename)).start()
            self.add_log(f'导出代收订单数据!', self.current_user_dict.get('uuid'))
            return self.xtjson.json_result(message='数据导出中，请稍后到"文件下载"中查看数据！')


# 代付订单
class merPayoutListView(TableViewBase):
    add_url_rules = [['/merPayout', 'merPayoutListView']]
    title = '代付订单'
    MCLS = payoutOrderTable
    per_page = 30
    permission = MCH_PERMISSION_ALL.payoutOrder

    def exportData(self, datas, log_uuid, export_folder, filename):
        ''' 导出数据 '''
        export_data = merExportDataModel.find_one({'uuid': log_uuid})
        if not export_data:
            return
        try:
            if not os.path.exists(export_folder):
                os.makedirs(export_folder)
            crr_count = 0

            wb = Workbook()
            wa = wb.active
            row = 1
            header = ['订单号', '商户名称', '商户订单号', '银行',  '银行卡号',  '收款人', '手续费', '订单金额', '支付状态', '回调状态', '订单时间', '回调时间']
            for h in range(len(header)):
                wa.cell(row=row, column=h+1, value=header[h])
            mdaict = {}
            for data in datas:
                row += 1
                _md = mdaict.get(data.get('merchant_id'))
                if not _md:
                    _md = MerchantTable.find_one({'merchant_id': data.get('merchant_id')})
                    mdaict[data.get('merchant_id')] = _md

                wa.cell(row=row, column=1, value=str(data.get('order_id') or ''))
                wa.cell(row=row, column=2, value=str(_md.get('merchant_name') or ''))
                wa.cell(row=row, column=3, value=str(data.get('merchant_order_id') or ''))
                wa.cell(row=row, column=4, value=data.get('payee_bank_code'))
                wa.cell(row=row, column=5, value=data.get('payee_account'))
                wa.cell(row=row, column=6, value=data.get('payee_owner'))
                wa.cell(row=row, column=7, value=str(data.get('repay_amount') or '0'))
                wa.cell(row=row, column=8, value=str(data.get('order_amount') or '0'))
                statu_text = '未支付'
                if data.get('pay_statu') == PAY_STATUS.ispay:
                    statu_text = '已支付'
                if data.get('pay_statu') == PAY_STATUS.pay_reject:
                    statu_text = '驳回支付'
                wa.cell(row=row, column=9, value=statu_text)
                wa.cell(row=row, column=10, value='已通知' if data.get('callback_statu') else '未通知')
                wa.cell(row=row, column=11, value=data.get('order_time').strftime('%Y-%m-%d %H:%M:%S'))
                callback_time = ''
                if data.get('callback_time'):
                    callback_time = data.get('callback_time').strftime('%Y-%m-%d %H:%M:%S')
                wa.cell(row=row, column=12, value=callback_time)

                crr_count += 1
                if crr_count % 100 == 0:
                    export_data['out_count'] = crr_count
                    merExportDataModel.save(export_data)

            file_path = os.path.join(export_folder, filename)
            wb.save(file_path)
            export_data['out_count'] = crr_count
            export_data['statu'] = EXPORT_STATU.successed
            merExportDataModel.save(export_data)
            return True
        except Exception as e:
            export_data['note'] = str(e)
            export_data['statu'] = EXPORT_STATU.failed
            merExportDataModel.save(export_data)
            return

    def get_filter_dict(self):
        merchant_id = self.mch_dict.get('merchant_id')
        fff = {'merchant_id': merchant_id}
        callback_time = request.args.get('callback_time')
        order_time = request.args.get('order_time')
        if callback_time and callback_time.strip():
            start_time, end_time = self.by_silce(callback_time)
            fff.update({'callback_time': {'$gte': start_time, '$lte': end_time}})
            self.search_dict['callback_time'] = callback_time
        else:
            if order_time and order_time.strip():
                start_time, end_time = self.by_silce(order_time)
            else:
                start_time, end_time = getDayDateSilce()
                order_time = start_time.strftime('%Y-%m-%d %H:%M:%S') + '|' + end_time.strftime('%Y-%m-%d %H:%M:%S')
            self.search_dict['order_time'] = order_time
            fff.update({'order_time': {'$gte': start_time, '$lte': end_time}})
        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        for da in all_datas:
            for data in all_datas:
                if '_id' in data:
                    data['_id'] = str(data['_id'])
                for k,v in data.items():
                    if isinstance(v, datetime.datetime):
                        data[k] = v.strftime('%Y-%m-%d %H:%M:%S')
            kk = [
                'order_id', 'merchant_id', 'merchant_order_id', 'payee_bank_code', 'payee_account', 'payee_owner', 'uuid', 'create_time', 'repay_amount',
                'order_amount', 'actual_amount', 'order_time', 'pay_statu', 'callback_statu', 'callback_time', 'pay_time',
                '', '', '', '', '', '', '', '', '', '', '', '', '', ''
            ]
            _da = {}
            for k in kk:
                _da[k] = da.get(k) or ''
            merchant_data = MerchantTable.find_one({'merchant_id': da.get('merchant_id')}) or {}
            _da['merchant_name'] = merchant_data.get('merchant_name')
            _da['callback_statu_text'] = CallbackState.name_dict.get(da.get('callback_statu'))
            datas.append(_da)
        self.context['all_datas'] = datas

    def post_other_way(self):
        if self.action == 'getTotalData':
            merchant_id = self.mch_dict.get('merchant_id')
            filter_dict = {'merchant_id': merchant_id}
            fields = self.MCLS.fields()
            statu, res = self.search_func(fields)
            if not statu:
                return res
            filter_dict.update(res[0])
            filter_dict.update(self.get_filter_dict())
            self.add_log(f'代付数据统计!', self.current_user_dict.get('uuid'))
            result_data = MchTotalCls.mb_payBehalf_totak_func(filter_dict)
            return self.xtjson.json_result(data=result_data)
        if self.action == 'export_order':
            filter_dict = self.get_filter_dict()
            fields = self.MCLS.fields()
            statu, res = self.search_func(fields)
            if not statu:
                return res
            filter_dict.update(res[0])
            datas = payoutOrderTable.find_many(filter_dict, limit=30000)
            absolute_folter = os.path.join(current_app.root_path, self.project_static_folder)
            export_folder = os.path.join(absolute_folter, ASSETS_FOLDER, EXPORT_FOLDER)
            filename = generate_unique_number() + '.xlsx'
            _out_data_dict = {
                'filename': filename,
                'statu': EXPORT_STATU.ongoing,
                'path': os.path.join(export_folder, filename).replace(absolute_folter, ''),
                'total': len(datas),
                'out_count': 0,
                'note': '代付订单-' + datetime.datetime.now().strftime('%Y%m%d%H%M%S'),
                'merchant_uuid': self.mch_uuid,
            }
            uuid = merExportDataModel.insert_one(_out_data_dict)
            threading.Thread(target=self.exportData, args=(datas, uuid, export_folder, filename)).start()
            self.add_log(f'导出代付订单数据!', self.current_user_dict.get('uuid'))
            return self.xtjson.json_result(message='数据导出中，请稍后到"文件下载"中查看数据！')


# 资金流水
class MerFundflowView(TableViewBase):
    add_url_rules = [['/merFundflow', 'MerFundflowView']]
    title = '资金流水'
    MCLS = MerFundflowTable
    per_page = 30
    permission = MCH_PERMISSION_ALL.merFundflow

    def exportData(self, datas, log_uuid, export_folder, filename):
        ''' 导出数据 '''
        export_data = merExportDataModel.find_one({'uuid': log_uuid})
        if not export_data:
            return
        try:
            if not os.path.exists(export_folder):
                os.makedirs(export_folder)
            crr_count = 0

            wb = Workbook()
            wa = wb.active
            row = 1

            header = ['商户名称', '账单类型', '订单号', '商户订单号', '交易金额', '手续费', '当前余额', '备注', '时间']
            for h in range(len(header)):
                wa.cell(row=row, column=h+1, value=header[h])
            mdaict = {}
            for data in datas:
                row += 1

                wa.cell(row=row, column=1, value=str(self.mch_dict.get('merchant_name') or ''))
                wa.cell(row=row, column=2, value=BILL_STATEMEN_TYPES.name_dict.get(data.get('bill_type')) )
                wa.cell(row=row, column=3, value=str(data.get('order_id') or ''))
                wa.cell(row=row, column=4, value=str(data.get('merchant_order_id') or ''))
                wa.cell(row=row, column=5, value=str(round(data.get('amount') or 0, 2)))
                wa.cell(row=row, column=6, value=str(round(data.get('repay_amount') or 0, 2)))
                wa.cell(row=row, column=7, value=str(round(data.get('balance_amount') or 0, 2)))
                wa.cell(row=row, column=8, value=str(self.format_time_func(data.get('create_time'))))

                crr_count += 1
                if crr_count % 100 == 0:
                    export_data['out_count'] = crr_count
                    merExportDataModel.save(export_data)

            file_path = os.path.join(export_folder, filename)
            wb.save(file_path)
            export_data['out_count'] = crr_count
            export_data['statu'] = EXPORT_STATU.successed
            merExportDataModel.save(export_data)
            return True
        except Exception as e:
            export_data['note'] = str(e)
            export_data['statu'] = EXPORT_STATU.failed
            merExportDataModel.save(export_data)
            return

    def get_filter_dict(self):
        fff = {
            'merchant_uuid': self.mch_uuid,
            'create_time': self.get_req_time('create_time'),
        }
        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        for da in all_datas:
            da['merchant_name'] = self.mch_dict.get('merchant_name')
            datas.append(da)
        self.context['all_datas'] = datas

    def post_other_way(self):
        if self.action == 'export_order':
            filter_dict = self.get_filter_dict()
            fields = self.MCLS.fields()
            statu, res = self.search_func(fields)
            if not statu:
                return res
            filter_dict.update(res[0])
            datas = self.MCLS.find_many(filter_dict, limit=30000) or []
            absolute_folter = os.path.join(current_app.root_path, self.project_static_folder)
            export_folder = os.path.join(absolute_folter, ASSETS_FOLDER, EXPORT_FOLDER)
            filename = generate_unique_number() + '.xlsx'
            _out_data_dict = {
                'filename': filename,
                'statu': EXPORT_STATU.ongoing,
                'path': os.path.join(export_folder, filename).replace(absolute_folter, ''),
                'total': len(datas) or 0,
                'out_count': 0,
                'note': '商户资金流水',
                'merchant_uuid': self.mch_dict.get('uuid'),
            }
            uuid = merExportDataModel.insert_one(_out_data_dict)
            threading.Thread(target=self.exportData, args=(datas, uuid, export_folder, filename)).start()
            self.add_log(f'导出商户资金流水!', self.current_user_dict.get('uuid'))
            return self.xtjson.json_result(message='数据导出中，请稍后到"文件下载"中查看数据！')


# 数据下载
class FileDownload(FormViewBase):
    title = '文件下载'
    MCLS = merExportDataModel
    add_url_rules = [['/fileDownload', 'fileDownload']]
    per_page = 20
    sort = [['create_time', -1]]
    permission = MCH_PERMISSION_ALL.merExportData

    def format_datetime(self, data):
        if isinstance(data, datetime.datetime):
            return data.strftime('%Y-%m-%d %H:%M:%S')
        return data

    def view_get(self):
        self.context['title'] = self.title
        self.context['format_datetime'] = self.format_datetime
        page = request.args.get('page', 1, int)
        skip = (page - 1) * self.per_page
        self.context['title'] = self.title
        filter_dict, context_res = {}, {}
        fields = self.MCLS.fields()
        self.context['FIELDS'] = fields
        statu, res = self.search_func(fields)
        if not statu:
            return self.xtjson.json_params_error(res)
        filter_dict.update(res[0])
        context_res.update(res[1])
        self.context.update(self.get_context())
        filter_dict.update(self.get_filter_dict())

        filter_dict['create_time'] = self.get_req_time('create_time')

        filter_dict['merchant_uuid'] = self.mch_uuid
        total = self.MCLS.count(filter_dict)
        all_datas = self.MCLS.find_many(filter_dict, limit=self.per_page, skip=skip, sort=self.sort)
        for data in all_datas:
            if '_id' in data:
                data['_id'] = str(data['_id'])
            for k,v in data.items():
                if isinstance(v, datetime.datetime):
                    data[k] = v.strftime('%Y-%m-%d %H:%M:%S')
        _result = {
            'total': total,
            'list': all_datas
        }
        return self.xtjson.json_result(data=_result)

    def post_data_other_way(self):
        if self.check_permission(MCH_PERMISSION_ALL.merExportDataDel):
            if self.action == 'del':
                try:
                    filePath = current_app.static_folder + '/' + current_app.config.get('PROJECT_NAME') + self.data_dict.get('path')
                    os.remove(filePath)
                except:
                    pass
                self.MCLS.delete_one({'uuid': self.data_uuid})
                self.add_log(f'删除导出文件!', self.current_user_dict.get('uuid'))
                return self.xtjson.json_result(message='数据删除成功！')


# 商户报表
class merFormTotalView(FormViewBase):
    add_url_rules = [['/merFormTotal', 'merFormTotal']]
    title = '商户报表'
    permission = MCH_PERMISSION_ALL.merFormTotal

    def post_other_way(self):
        if self.action == 'getFormTotalData':
            dataDate = self.request_data.get('date')
            if dataDate and dataDate.strip():
                date = datetime.datetime.strptime(dataDate, "%Y-%m-%d").date()
                start_time = datetime.datetime.combine(date, datetime.datetime.min.time())
                end_time = datetime.datetime.combine(date, datetime.datetime.max.time())
            else:
                start_time, end_time = getDayDateSilce()

            merchant_data = MerchantTable.find_one({'uuid': self.mch_dict.get('uuid')})
            mch_report_data = {
                'merchant_id': merchant_data.get('merchant_id') or '',
                'merchant_name': merchant_data.get('merchant_name') or '',
            }
            total_data, datas = MerchantForm.merchantForm_func([merchant_data], start_time, end_time)
            if not datas:
                mch_report_data = {}
            else:
                mch_report_data.update(datas[0])
            return self.xtjson.json_result(data=mch_report_data)

    def view_get(self):
        search_res = {}
        # dataDate = self.request_data.get('dataDate')
        # if dataDate and dataDate.strip():
        #     date = datetime.datetime.strptime(dataDate, "%Y-%m-%d").date()
        #     start_time = datetime.datetime.combine(date, datetime.datetime.min.time())
        #     end_time = datetime.datetime.combine(date, datetime.datetime.max.time())
        # else:
        #     start_time, end_time = getDayDateSilce()
        #
        # search_res['dataDate'] = dataDate
        self.context['BILL_STATEMEN_TYPES'] = BILL_STATEMEN_TYPES
        return self.xtjson.json_result()


# 结算申请
class WithdrawApplyView(TableViewBase):
    add_url_rules = [['/withdrawApply', 'withdrawApply']]
    title = '结算记录'
    MCLS = WithdrawTable
    per_page = 30
    permission = MCH_PERMISSION_ALL.Withdraw

    def get_filter_dict(self):
        fff = {
            'merchant_uuid': self.mch_uuid,
            'create_time': self.get_req_time('create_time'),
        }
        return fff
    
    def exportData(self, datas, uuid, export_folder, filename):
        header = [
            '商户ID', '商户名称', '申请时间', '收款银行', '收款银行卡', '持卡人姓名', '结算金额', '结算状态', '结算时间'
        ]
        mdaict = {}
        _datas = []
        for data in datas:
            _md = mdaict.get(data.get('merchant_uuid'))
            if not _md:
                _md = MerchantTable.find_one({'uuid': data.get('merchant_uuid')})
                mdaict[data.get('merchant_uuid')] = _md
            _data ={
                'merchant_id': _md.get('merchant_id'),
                'merchant_name': _md.get('merchant_name'),
                'data': data.get('create_time').strftime('%Y-%m-%d %H:%M:%S'),
                'payee_bank': data.get('payee_bank'),
                'payee_bankcard': data.get('payee_bankcard'),
                'payee_username': data.get('payee_username'),
                'amount': data.get('amount'),
                'statu': WITHDRAW_STATUS.name_dict.get(data.get('statu')),
                'dealwith_time': data.get('dealwith_time').strftime('%Y-%m-%d %H:%M:%S'),
            }
            _datas.append(_data)
        return self.export_data_func(_datas, uuid, export_folder, filename, header)

    def dealwith_main_context(self):
        datas = []
        all_datas = self.context.get('all_datas') or []
        for da in all_datas:
            _dd = MerchantBankCardTable.find_one({'uuid': da.get('bankcard_uuid')})
            da['bankcard_account'] = _dd.get('account') or ''
            bank_data = BankTable.find_one({'code': da.get('payee_bank')})
            da['bank_code'] = bank_data.get('code')
            datas.append(da)
        self.context['all_datas'] = all_datas

    def post_other_way(self):
        if self.check_permission(MCH_PERMISSION_ALL.WithdrawTotal):
            if self.action == 'get_total_info':
                filter_dict = self.get_filter_dict()
                fields = self.MCLS.fields()
                statu, res = self.search_func(fields)
                if statu:
                    filter_dict.update(res[0])

                # 下发成功总笔数
                fff1 = {}
                fff1.update(filter_dict)
                fff1['statu'] = WITHDRAW_STATUS.success

                # 下发总金额
                qurey_datas1 = self.MCLS.collection().aggregate([
                    {"$match": fff1},
                    {"$group": {"_id": None, "amount": {"$sum": '$amount'}}},
                ])
                amount_total = sum(item.get('amount') or 0 for item in qurey_datas1)
                number_count = self.MCLS.count(fff1)
                self.add_log(f'结算申请统计!', self.current_user_dict.get('uuid'))

                _data = {
                    'number_count': number_count,
                    'amount_total': self.format_money(amount_total),
                }
                return self.xtjson.json_result(data=_data)
        if self.check_permission(MCH_PERMISSION_ALL.WithdrawExport):
            if self.action == 'export_order':
                filter_dict = self.get_filter_dict()
                fields = self.MCLS.fields()
                statu, res = self.search_func(fields)
                if not statu:
                    return res
                filter_dict.update(res[0])
                datas = self.MCLS.find_many(filter_dict, limit=30000) or []
                absolute_folter = os.path.join(current_app.root_path, self.project_static_folder)
                export_folder = os.path.join(absolute_folter, ASSETS_FOLDER, EXPORT_FOLDER)
                filename = generate_unique_number() + '.xlsx'
                _out_data_dict = {
                    'filename': filename,
                    'statu': EXPORT_STATU.ongoing,
                    'path': os.path.join(export_folder, filename).replace(absolute_folter, ''),
                    'total': len(datas) or 0,
                    'out_count': 0,
                    'note': '结算记录',
                    'merchant_uuid': self.mch_uuid,
                }
                uuid = merExportDataModel.insert_one(_out_data_dict)
                threading.Thread(target=self.exportData, args=(datas, uuid, export_folder, filename)).start()
                self.add_log(f'导出商户资金流水!', self.current_user_dict.get('uuid'))
                return self.xtjson.json_result(message='数据导出中，请稍后到"文件下载"中查看数据！')


# 数据请求
class DataReqView(FormViewBase):
    add_url_rules = [['/dataRqe/<string:reqtype>', 'DataReqView']]
    title = '数据请求'

    def view_get(self, reqtype):
        if reqtype == 'getBankDatas':
            country = self.current_user_dict.get('country')
            bank_datas = BankTable.find_many({'country': country})
            for data in bank_datas:
                if '_id' in data:
                    data['_id'] = str(data['_id'])
            return self.xtjson.json_result(data=bank_datas)
        if reqtype == 'getMchWalletDatas':
            country = self.current_user_dict.get('country')
            datas = []
            wt_datas = WalletTypesTable.find_many({'country': country})
            for data in wt_datas:
                mw_data = MchWalletTable.find_one({'wallet_type_uuid': data['uuid'], 'mch_uuid': self.mch_uuid})
                datas.append({
                    'uuid': data['uuid'],
                    'name': data['name'],
                    'balance_amount': mw_data.get('balance_amount') or 0,
                    'freeze_amount': mw_data.get('freeze_amount') or 0,
                })
            return self.xtjson.json_result(data=datas)


