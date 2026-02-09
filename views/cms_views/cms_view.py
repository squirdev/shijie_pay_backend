import os, shortuuid, datetime
from .cms_base import CmsFormViewBase, CmsTableViewBase
from constants import COUNTRYS, EncryptTypes, CMS_PERMISSION_ALL, ROlE_ALL, PAY_STATUS, MCH_PERMISSION_ALL
from common_utils import xtjson
from models.pay_table import TunnelTable, CollectionOrderTable
from models.cms_user import CmsUserTable, RoleTable
from modules.proj_mod.third_party import PayModuleCls
from flask import request
from models.site_table import SiteConfigTable
from models.mer_table import MerchantTable, WalletTypesTable
from common_utils.utils_funcs import getDayDateSilce
from models.payout_table import payoutOrderTable
from modules.site_mod.google_verify import GooleVerifyCls
from models.third_party_table import ThreePartyTable



class CmsIndexView(CmsFormViewBase):
    add_url_rules = [['/', 'cms_index']]
    title = '四方支付'

    def view_get(self):
        return self.xtjson.json_params_error()


# 数据统计
class TotalDataView(CmsFormViewBase):
    add_url_rules = [['/totalData', 'TotalDataView']]

    def post_other_way(self):
        if self.action == 'indexTotalData':
            # 商户总余额
            qurey_datas_t1_1 = MerchantTable.collection().aggregate([
                {"$match": {}},
                {"$group": {"_id": None, "balance_amount": {"$sum": '$balance_amount'}, "native_balance_amount": {"$sum": '$native_balance_amount'}}},
            ])
            qurey_datas_t1_2 = list(qurey_datas_t1_1)
            balance_amount = 0
            native_balance_amount = 0
            if qurey_datas_t1_2:
                balance_amount = qurey_datas_t1_2[0].get('balance_amount')
                native_balance_amount = qurey_datas_t1_2[0].get('native_balance_amount')

            # 今日订单数量
            time_start, time_end = getDayDateSilce()
            fff2 = {'order_time': {'$gte':time_start, '$lte': time_end}}
            payment_order_count = CollectionOrderTable.count(fff2)

            fff2['pay_statu'] = PAY_STATUS.ispay
            pay_success_count = CollectionOrderTable.count(fff2)

            qurey_datas_t2_1 = CollectionOrderTable.collection().aggregate([
                {"$match": fff2},
                {"$group": {"_id": None, "actual_amount": {"$sum": '$actual_amount'}}},
            ])
            qurey_datas_t2_2 = list(qurey_datas_t2_1)
            # 今日代收金额
            payment_order_amount = 0
            if qurey_datas_t2_2:
                payment_order_amount = qurey_datas_t2_2[0].get('actual_amount')

            # 今日代付金额
            fff2['pay_statu'] = PAY_STATUS.ispay

            payout_order_count = payoutOrderTable.count(fff2)
            qurey_datas_t3_1 = payoutOrderTable.collection().aggregate([
                {"$match": fff2},
                {"$group": {"_id": None, "order_amount": {"$sum": '$order_amount'}}},
            ])
            qurey_datas_t3_2 = list(qurey_datas_t3_1)
            payout_order_amount = 0
            if qurey_datas_t3_2:
                payout_order_amount = qurey_datas_t3_2[0].get('order_amount')

            payment_success_rate = 0
            if payment_order_count:
                payment_success_rate = round((pay_success_count / payment_order_count * 100), 2)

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
                fff2 = {'order_time': {'$gte': start_time, '$lte': end_time}}
                _count1 = CollectionOrderTable.count(fff2)
                fff2 = {'order_time': {'$gte': start_time, '$lte': end_time}}
                _count2 = payoutOrderTable.count(fff2)
                zt_datas[str(date)] = {'payment_order_count': _count1, 'payout_order_count': _count2}

            result_data = {
                # 商户普通钱包总余额
                'balance_amount': balance_amount,
                # 商户原生钱包总余额
                'native_balance_amount': native_balance_amount,
                # 今日代收订单量
                'payment_order_count': payment_order_count,
                # 今日代收金额
                'payment_order_amount': payment_order_amount,
                # 代付订单量
                'payout_order_count': payout_order_count,
                # 今日代付金额
                'payout_order_amount': payout_order_amount,

                # 今日代收成功率
                'payment_success_rate': payment_success_rate,
                # 近七天数据
                'zt_datas': zt_datas,
            }
            return self.xtjson.json_result(data=result_data)


# 获取信息
class getConstInfoView(CmsFormViewBase):
    add_url_rules = [['/getConst/<string:ctype>', 'getConstInfoView']]

    def post_other_way(self):
        ctype = self.kwargs.get('ctype')
        if ctype == 'country_datas':
            return xtjson.json_result(data=COUNTRYS.COUNTRY_DICT)

        if ctype == 'getCountryTunnelDatas':
            country = self.request_data.get('country')
            if not country or country not in COUNTRYS.COUNTRY_DICT:
                return xtjson.json_method_error()
            datas = TunnelTable.find_many({'country': country})
            return self.xtjson.json_result(data=datas)
        if ctype == 'getEncryptTypes':
            _data = []
            for k in EncryptTypes.name_all:
                _data.append({
                    "name": EncryptTypes.name_dict.get(k),
                    "code": k,
                })
            return self.xtjson.json_result(data=_data)
        if ctype == 'getPermissions':
            return self.xtjson.json_result(data=CMS_PERMISSION_ALL.PER)
        if ctype == 'getMchPermissions':
            return self.xtjson.json_result(data=MCH_PERMISSION_ALL.PER)
        if ctype == 'getUserInfo':

            role_data = RoleTable.find_one({'role_code': self.current_admin_dict.get('role_code') or ''})
            if not role_data:
                role_data = {}
            _user_Data = {
                "uuid": self.current_admin_dict.get('uuid') or '',
                "portrait": self.current_admin_dict.get('portrait') or '',
                "username": self.current_admin_dict.get('username') or '',
                "account": self.current_admin_dict.get('account') or '',
                "name": self.current_admin_dict.get('name') or '',
                "email": self.current_admin_dict.get('email') or '',
                "current_login_time": self.current_admin_dict.get('current_login_time') or '',
                "current_login_ip": self.current_admin_dict.get('current_login_ip') or '',
                "last_login_time": self.current_admin_dict.get('last_login_time') or '',
                "last_login_ip": self.current_admin_dict.get('last_login_ip') or '',
                "note": self.current_admin_dict.get('note') or '',
                "role_code": role_data.get('role_code') or '',
                "permissions": role_data.get('permissions') or [],
            }
            if self.current_admin_dict.get('role_code') == ROlE_ALL.SUPER_ADMIN:
                _user_Data['superadmin'] = True

            _data = SiteConfigTable.find_one({'project_name': self.project_name}) or {}
            _user_Data['api_domain'] = _data.get('api_domain') or ''
            return self.xtjson.json_result(data=_user_Data)
        if ctype == 'getPayModules':
            datas = []
            for k in PayModuleCls.module_arr:
                datas.append({
                    'code': k,
                    'name': PayModuleCls.module_name.get(k),
                    'country': PayModuleCls.module_countrys.get(k),
                })
            return self.xtjson.json_result(data=datas)
        if ctype == 'upload':
            action = self.request_data.get('action')
            if action == 'uploadImage':
                fileobj = request.files.get('file')
                fname, fext = os.path.splitext(fileobj.filename)
                relatively_path = f'/assets/upload/img/'
                import_folder = self.project_static_folder + relatively_path
                if not os.path.exists(import_folder):
                    os.makedirs(import_folder)

                new_filename = shortuuid.uuid()
                fileobj.save(import_folder + new_filename + fext)
                filePath = f'/assets/upload/img/' + new_filename + fext
                self.add_SystemLog('上传Logo！')
                return self.xtjson.json_result(data={'filePath': filePath, 'logoNmae': new_filename + fext})
        if ctype == 'getWalletTypes':
            datas = []
            for data in WalletTypesTable.find_many({}):
                datas.append({
                    'uuid': data['uuid'],
                    'name': data['name'],
                    'country': data['country'],
                })
            self.add_SystemLog(f'获取所有钱包数据！')
            return self.xtjson.json_result(data=datas)
        if ctype == 'getThreePartyDatas':
            getThreePartyDatas = []
            for _cc in ThreePartyTable.find_many({}):
                getThreePartyDatas.append({
                    'uuid': _cc.get('uuid'),
                    'name': _cc.get('name'),
                })
            return self.xtjson.json_result(data={'getThreePartyDatas': getThreePartyDatas})
        return xtjson.json_params_error()


# 当前用户信息
class userInfoDataView(CmsTableViewBase):
    add_url_rules = [['/userInfo/data', 'userInfoDataView']]
    MCLS = CmsUserTable

    def post_other_way(self):
        if self.action == 'updateUserPwd':
            password = self.request_data.get('password')
            google_code = self.request_data.get('google_code')
            if not google_code or not password:
                return self.xtjson.json_params_error('缺少数据！')
            google_key = self.current_admin_dict.get('google_key')
            if not google_key:
                google_key = self.current_admin_dict.get('uuid')
            googleObj = GooleVerifyCls(
                pwd=google_key, s_label=self.project_other_config.get('GOOGLR_LABLE_MGR'),
                account=self.current_admin_dict.get('account')
            )
            if not googleObj.check_goole_code(google_code):
                return self.xtjson.json_params_error('Google码错误！')
            self.MCLS.update_one({'_id': self.current_admin_dict['_id']}, {'$set':{
                "password": self.MCLS.encry_password(password.strip()),
            }})
            self.add_SystemLog(f'修改管理端当前用户密码，用户账户:{self.current_admin_dict.get("account")}，用户uuid：{self.current_admin_dict.get("uuid")}')
            return self.xtjson.json_result()
        if self.action == 'updateUserInfo':
            username = self.request_data.get('username') or ''
            telephone = self.request_data.get('telephone') or ''
            email = self.request_data.get('email') or ''
            introduce = self.request_data.get('introduce') or ''
            if not username:
                return self.xtjson.json_params_error('请输入用户姓名！')
            _data = {
                'username': username,
                'telephone': telephone,
                'email': email,
                'introduce': introduce,
            }
            self.MCLS.update_one({'_id': self.current_admin_dict['_id']}, {'$set':_data})
            self.add_SystemLog('修改管理端当前用户信息，用户账户:{self.current_admin_dict.get("account")}，用户uuid：{self.current_admin_dict.get("uuid")}')
            return self.xtjson.json_result()

