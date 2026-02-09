import datetime, json, shortuuid
from flask import request

from common_utils.mongodb.mongo_model import dbModel
from models.mer_table import MerchantTable
from .cms_base import CmsTableViewBase, CmsFormViewBase
from constants import (
    CMS_PERMISSION_ALL, REQUEST_METHOD, COUNTRYS, ThreepartyApiTypes,
    EncryptTypes, PAY_STATUS, CallbackState, GLOBAL_PROJECT_CONFIG, WALLET_TYPES
)
from models.third_party_table import (
    ChannelApiLogTable,
    ThreePartyTable, ThreePartyPaymentConfigTable, ThreePartyAPiTable,
    ThreePartyAPiConfigTable, ThreePartyBankTable, walletCountryPayoutBankTable, mchPayoutBankTable
)
from modules.proj_mod.third_party import PayModuleCls
from models.pay_table import TunnelTable, BankTable
from modules.site_mod.google_verify import GooleVerifyCls
from models.mer_table import WalletTypesTable, MchWalletTable
from modules.view_helpres.view_func import collection_generate_unique_order_id, payout_generate_unique_order_id
from modules.view_helpres.api_func import create_order_func
from models.pay_table import CollectionOrderTable, paymentOrderProcessTable
from site_exts import mcr
from models.pay_table import TunnelRateTable


# 三方列表
class ThreePartyListView(CmsTableViewBase):
    add_url_rules = [['/channel/threeParty', 'ThreePartyListView']]
    title = '三方列表'
    per_page = 30
    sort = [['create_time', -1]]
    MCLS = ThreePartyTable
    permission = CMS_PERMISSION_ALL.threePartyManage

    def get_success_rate(self, data):
        uuid = data.get("uuid")
        cache_key = f'tjsflist_3fz__{uuid}'

        cached = mcr.get(cache_key)
        if cached:
            return cached

        end_time = datetime.datetime.now()
        start_time = end_time - datetime.timedelta(minutes=5)

        pipeline = [
            {
                "$match": {
                    "order_time": {"$gte": start_time, "$lte": end_time},
                    "three_party_uuid": uuid
                }
            },
            {
                "$group": {
                    "_id": None,
                    "total": {"$sum": 1},
                    "success": {
                        "$sum": {
                            "$cond": [
                                {
                                    "$and": [
                                        {"$eq": ["$pay_statu", PAY_STATUS.ispay]},
                                        {"$eq": ["$callback_statu", CallbackState.SUCCESS]}
                                    ]
                                },
                                1,
                                0
                            ]
                        }
                    }
                }
            }
        ]
        result = list(CollectionOrderTable.collection().aggregate(pipeline))
        if not result or result[0]["total"] == 0:
            rate = "0.00%"
        else:
            rate = round(result[0]["success"] / result[0]["total"] * 100, 2)
            rate = f"{rate:.2f}%"
        mcr.setex(cache_key, 10, rate)
        return rate

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        for data in all_datas:
            del_keys = ['_id', 'mch_secretkey', 'mch_password', 'docking_info']
            for k in del_keys:
                if k in data:
                    data.pop(k)

            data['success_rate'] = self.get_success_rate(data)
            datas.append(data)
        self.context['all_datas'] = datas

    def get_filter_dict(self):
        return {}

    def post_other_way(self):
        if self.check_password(CMS_PERMISSION_ALL.threePartyAdd):
            if self.action == 'add_threeParty':
                name = self.request_data.get('name')
                note = self.request_data.get('note') or ''
                country = self.request_data.get('country') or ''
                mch_id = self.request_data.get('mch_id') or ''
                mch_secretkey = self.request_data.get('mch_secretkey') or ''
                mch_secretkey2 = self.request_data.get('mch_secretkey2') or ''
                mch_login_url = self.request_data.get('mch_login_url') or ''
                mch_account = self.request_data.get('mch_account') or ''
                mch_password = self.request_data.get('mch_password') or ''
                callback_ip = self.request_data.get('callback_ip') or ''
                module_code = self.request_data.get('module_code') or ''
                payout_statu = self.request_data.get('payout_statu') or False
                payment_statu = self.request_data.get('payment_statu') or False

                if not name or not country or not mch_id or not mch_secretkey or not module_code:
                    return self.xtjson.json_params_error('缺少数据！')
                if country not in COUNTRYS.COUNTRY_DICT:
                    return self.xtjson.json_params_error()

                _dd = {
                    'name': name,
                    'note': note,
                    'country': country,
                    'mch_id': mch_id,
                    'mch_secretkey': mch_secretkey,
                    'mch_secretkey2': mch_secretkey2,
                    'mch_login_url': mch_login_url,
                    'mch_account': mch_account,
                    'mch_password': mch_password,
                    'callback_ip': callback_ip,
                    'module_code': module_code,
                    'balance': 0,
                    'payout_statu': True if payout_statu else False,
                    'payment_statu': True if payment_statu else False,
                }
                three_party_uuid = self.MCLS.insert_one(_dd)

                _dd1 = BankTable.find_many({
                    'country': country,
                })
                for bank in _dd1:
                    _data = {
                        'three_party_uuid': three_party_uuid,
                        'bank_uuid': bank.get('uuid'),
                        'bank_code': bank.get('code'),
                        'three_party_bank_code': '',
                        'statu': False,
                    }
                    if not ThreePartyBankTable.find_one(_data):
                        ThreePartyBankTable.insert_one(_data)

                self.add_SystemLog(f'三方数据添加成功！三方名称：{name.strip()}')
                return self.xtjson.json_result()
        if self.check_password(CMS_PERMISSION_ALL.threePartyUpdateBalance):
            if self.action == 'batchUpdateBalance':
                log_text = '批量更新余额！'
                threeparty_uuids = self.request_data.get('three_party_uuids') or []
                for three_party_uuid in threeparty_uuids:
                    three_party_data = self.MCLS.find_one({'uuid': three_party_uuid}) or {}
                    if not three_party_data:
                        continue
                    pay_channel_cls = PayModuleCls.module_cls.get(three_party_data.get('module_code'))
                    if not pay_channel_cls:
                        _text = '处理失败！无处理方式'
                        self.add_SystemLog(_text)
                        continue

                    _channel_d = {
                        "mch_id": three_party_data.get("mch_id", ""),
                        "secret_key": three_party_data.get("mch_secretkey", ""),
                        "secret_key2": three_party_data.get("mch_secretkey2", ""),
                        "country": three_party_data.get("country", ""),
                        "mch_account": three_party_data.get("mch_account", ""),
                    }
                    _res = pay_channel_cls(_channel_d, {}).get_balance()
                    if not _res.get('status'):
                        _errmsg = _res.get("message") or '余额更新失败！'
                        self.add_SystemLog(_errmsg)
                        continue

                    # 添加通道日志
                    log_dict = _res.get('log_dict') or {}
                    log_dict.update({"three_party_uuid": self.data_uuid, })
                    log_dict.update({"api_type": ThreepartyApiTypes.get_balance})
                    ChannelApiLogTable.insert_one(log_dict)

                    log_text += f'三方名称：{three_party_data.get("name")}，当前余额：{_res.get("balance")}\n'
                    self.MCLS.update_one({'_id': three_party_data['_id']}, {'$set': {
                        'balance_amount': _res.get('balance')
                    }})

                self.add_SystemLog(log_text)
                return self.xtjson.json_result()
        if self.check_password(CMS_PERMISSION_ALL.threePartyPzBhxx):
            if self.action == 'batch_update_set_rejection_information':
                select_uuids = self.request_data.get('select_uuids') or []
                if not select_uuids:
                    return self.xtjson.json_params_error('请选择数据！')
                set_rejection_information = self.request_data.get('set_rejection_information') or ''
                if not set_rejection_information:
                    return self.xtjson.json_params_error('请输入驳回信息！')
                for data_uuid in select_uuids:
                    data_dict = self.MCLS.find_one({'uuid': data_uuid}) or {}
                    self.MCLS.update_one({'_id': data_dict.get('_id')}, {'$set': {
                        'set_rejection_information': set_rejection_information.strip(),
                    }})
                    self.add_SystemLog(f'批量更新三方配置驳回信息！三方名称：{data_dict.get("name")}，最新内容：{set_rejection_information.strip()}')
                return self.xtjson.json_result()

    def post_data_other_way(self):
        # 修改三方信息
        if self.check_password(CMS_PERMISSION_ALL.threePartyEdit):
            if self.action == 'edit_threeParty':
                name = self.request_data.get('name')
                note = self.request_data.get('note') or ''
                country = self.request_data.get('country') or ''
                mch_id = self.request_data.get('mch_id') or ''
                mch_secretkey = self.request_data.get('mch_secretkey') or ''
                mch_secretkey2 = self.request_data.get('mch_secretkey2') or ''
                mch_login_url = self.request_data.get('mch_login_url') or ''
                mch_account = self.request_data.get('mch_account') or ''
                mch_password = self.request_data.get('mch_password') or ''
                callback_ip = self.request_data.get('callback_ip') or ''
                module_code = self.request_data.get('module_code') or ''
                payout_statu = self.request_data.get('payout_statu') or False
                payment_statu = self.request_data.get('payment_statu') or False

                if not name or not country or not mch_id or not module_code:
                    return self.xtjson.json_params_error('缺少数据！')

                if self.data_dict.get('payout_statu') != payout_statu:
                    if not payout_statu:
                        text = '关闭'
                    else:
                        text = '开启'
                    self.add_SystemLog(f'更三方代付状态：{text}，三方名称：{self.data_dict.get("name")}，三方uuid:{self.data_uuid}')
                is_bd_payment_statu = False
                if self.data_dict.get('payment_statu') != payment_statu:
                    if not payout_statu:
                        text = '关闭'
                    else:
                        text = '开启'
                    self.add_SystemLog(f'更三方代收状态：{text}，三方名称：{self.data_dict.get("name")}，三方uuid:{self.data_uuid}')
                    is_bd_payment_statu = True

                _dd = {
                    'name': name,
                    'note': note,
                    'country': country,
                    'mch_id': mch_id,
                    'mch_login_url': mch_login_url,
                    'mch_account': mch_account,
                    'mch_password': mch_password,
                    'module_code': module_code,
                    'callback_ip': callback_ip,
                    'payout_statu': True if payout_statu else False,
                    'payment_statu': True if payment_statu else False,
                    'update_time': datetime.datetime.now(),
                }
                if mch_secretkey and mch_secretkey.strip():
                    _dd['mch_secretkey'] = mch_secretkey.strip()
                if mch_secretkey2 and mch_secretkey2.strip():
                    _dd['mch_secretkey2'] = mch_secretkey2.strip()
                self.MCLS.update_one({'_id': self.data_dict['_id']}, {'$set': _dd})

                if is_bd_payment_statu:
                    for tdata in TunnelTable.find_many({}):
                        cdd1 = {}
                        ccttls = []
                        datas = ThreePartyPaymentConfigTable.find_many({
                            'tunnel_uuid': tdata.get('tunnel_uuid'),
                            'statu': True,
                        })
                        for data in datas:
                            three_party_uuid = data.get('three_party_uuid')
                            sf_data = ThreePartyTable.find_one({'uuid': three_party_uuid}) or {}
                            if not sf_data.get('payment_statu'):
                                continue
                            cdd1[data['three_party_uuid']] = data.get('weight') or 0
                            ccttls.append(data)
                        if cdd1 and sum(cdd1.values()) != 10:
                            pj_number = round(10 / len(cdd1), 3)
                            for data in ccttls:
                                ThreePartyPaymentConfigTable.update_one({'_id': data['_id']}, {'$set': {'weight': pj_number}})
                return self.xtjson.json_result()
        # 更新三方余额
        if self.check_password(CMS_PERMISSION_ALL.threePartyUpdateBalance):
            if self.action == 'updateBalanceAmount':
                self.add_SystemLog('更新三方余额成功！')
                return self.xtjson.json_result()
        # 删除三方
        if self.check_password(CMS_PERMISSION_ALL.threePartyDel):
            if self.action == 'del':
                ThreePartyAPiTable.delete_many({'three_party_uuid': self.data_uuid})
                ThreePartyPaymentConfigTable.delete_many({'three_party_uuid': self.data_uuid})
                ThreePartyBankTable.delete_many({'three_party_uuid': self.data_uuid})
                self.MCLS.delete_one({'_id': self.data_dict['_id']})
                self.add_SystemLog(f'删除三方数据，名称：{self.data_dict["name"]}')
                return self.xtjson.json_result()
        # 更新三方代收通道配置
        if self.check_password(CMS_PERMISSION_ALL.threePartyPaymentTdPz):
            # 获取三方代收通道数据
            if self.action == 'getCountryTunnelDatas':
                tunnel_datas = TunnelTable.find_many({'country': self.data_dict['country']})
                if not tunnel_datas:
                    return self.xtjson.json_result(data={"data_uuid": self.data_uuid, "countryTunnelDatas": []})
                countryTunnelDatas = []
                for data in tunnel_datas:
                    _lld = {
                        'tunnel_name': data.get('tunnel_name'),
                        'tunnel_uuid': data.get('uuid'),
                        'code': data.get('code'),
                    }
                    _td = ThreePartyPaymentConfigTable.find_one({'three_party_uuid': self.data_uuid, 'tunnel_uuid': data.get('uuid')}) or {}
                    if _td:
                        _lld.update({
                            'rate': _td.get('rate') or 0,
                            'statu': True if _td.get('statu') else False,
                            'mapping_param': _td.get('mapping_param') or '',
                            'wallet_type_uuid': _td.get('wallet_type_uuid') or '',
                            'daily_limit_count': _td.get('daily_limit_count') or 0,
                            'amount_min': _td.get('amount_min') or 0,
                            'amount_max': _td.get('amount_max') or 0,
                        })
                    else:
                        _lld.update({
                            'rate': 0,
                            'statu': False,
                            'mapping_param':'',
                            'wallet_type_uuid': '',
                            'daily_limit_count': 0,
                            'amount_min': 0,
                            'amount_max': 0,
                        })
                    countryTunnelDatas.append(_lld)
                _results = {
                    "data_uuid": self.data_uuid,
                    "countryTunnelDatas": countryTunnelDatas,
                }
                return self.xtjson.json_result(data=_results)
            # 更新三方代收通道配置
            if self.action == 'updateCountryTunnelDatas':
                countryTunnelDatas = self.request_data.get('countryTunnelDatas')
                if not countryTunnelDatas:
                    return self.xtjson.json_params_error('操作错误！')
                for data in countryTunnelDatas:
                    rate = data.get('rate') or 0
                    try:
                        rate = float(rate)
                    except:
                        return self.xtjson.json_params_error('费率错误！')
                    wallet_type_uuid = data.get('wallet_type_uuid') or ''
                    daily_limit_count = data.get('daily_limit_count') or 0
                    amount_min = data.get('amount_min') or 0
                    amount_max = data.get('amount_max') or 0
                    try:
                        daily_limit_count = int(daily_limit_count)
                        amount_min = float(amount_min)
                        amount_max = float(amount_max)
                    except:
                        return self.xtjson.json_params_error('金额设置错误！')
                    ddll = {
                        'rate': rate,
                        'statu': True if data.get('statu') else False,
                        'mapping_param': data.get('mapping_param') or '',

                        'wallet_type_uuid': wallet_type_uuid,
                        'daily_limit_count': daily_limit_count,
                        'amount_min': amount_min,
                        'amount_max': amount_max,
                    }
                    _ddlc = ThreePartyPaymentConfigTable.find_one({'three_party_uuid': self.data_uuid, 'tunnel_uuid': data.get('tunnel_uuid')})
                    if _ddlc:
                        ThreePartyPaymentConfigTable.update_one({'three_party_uuid': self.data_uuid, 'tunnel_uuid': data.get('tunnel_uuid')}, {'$set': ddll})
                    else:
                        ddll.update({
                            'three_party_uuid': self.data_uuid, 'tunnel_uuid': data.get('tunnel_uuid')
                        })
                        ThreePartyPaymentConfigTable.insert_one(ddll)

                    cdd1 = {}
                    datas = ThreePartyPaymentConfigTable.find_many({
                        'tunnel_uuid': data.get('tunnel_uuid'),
                        'statu': True,
                    })
                    for data in datas:
                        cdd1[data['three_party_uuid']] = data.get('weight') or 0
                    if cdd1 and sum(cdd1.values()) != 10:
                        pj_number = round(10 / len(cdd1), 3)
                        for data in datas:
                            ThreePartyPaymentConfigTable.update_one({'_id': data['_id']}, {'$set': {'weight': pj_number}})

                self.add_SystemLog(f'更新三方收款通道全局配置成功！三方名称：{self.data_dict["name"]}')
                return self.xtjson.json_result()
        # 更新代收回调配置数据
        if self.check_password(CMS_PERMISSION_ALL.threePartyDfCallbacksPz):
            # 获取代收回调配置数据
            if self.action == 'getPaymentCallbacksConfig':
                payment_callbacks_config = self.data_dict.get('payment_callbacks_config') or ''
                if not payment_callbacks_config:
                    payment_callbacks_config = {
                        "request_method": "",
                        "encrypt_type": "",
                        "fields_col": [],
                    }
                else:
                    payment_callbacks_config = json.loads(payment_callbacks_config)
                return self.xtjson.json_result(data=payment_callbacks_config)
            # 更新代收回调配置数据
            if self.action == 'updatePaymentCallbacksConfig':
                data_uuid = self.request_data.get('data_uuid')
                payment_callbacks_config = self.request_data.get('payment_callbacks_config') or {}
                request_method = payment_callbacks_config.get('request_method')
                encrypt_type = payment_callbacks_config.get('encrypt_type')
                if request_method not in REQUEST_METHOD.name_all:
                    return self.xtjson.json_params_error('request_method:参数错误！')
                if encrypt_type not in EncryptTypes.name_all:
                    return self.xtjson.json_params_error('encrypt_type:参数错误！')
                fields_col = payment_callbacks_config.get('fields_col') or []
                for fl in fields_col:
                    is_encrypt = fl.get('is_encrypt')
                    if not is_encrypt:
                        fl['is_encrypt'] = False
                    sys_fields = fl.get('sys_fields')
                    api_field = fl.get('api_field')
                    field_type = fl.get('field_type')
                    if fl.get('api_field') and not field_type:
                        return self.xtjson.json_params_error('参数类型未设置！')
                    if len(sys_fields) > 100 or len(api_field) > 100:
                        return self.xtjson.json_params_error('固定参数有数据错误项！')
                self.MCLS.update_one({'uuid': data_uuid}, {'$set': {
                    'payment_callbacks_config': json.dumps(payment_callbacks_config),
                }})
                return self.xtjson.json_result(data=payment_callbacks_config)
        # 更新代付回调配置数据
        if self.check_password(CMS_PERMISSION_ALL.threePartyDfCallbacksPz):
            # 获取代付回调配置数据
            if self.action == 'getPayoutCallbacksConfig':
                payout_callbacks_config = self.data_dict.get('payout_callbacks_config') or ''
                if not payout_callbacks_config:
                    payout_callbacks_config = {
                        "request_method": "",
                        "encrypt_type": "",
                        "fields_col": [],
                    }
                else:
                    payout_callbacks_config = json.loads(payout_callbacks_config)
                return self.xtjson.json_result(data=payout_callbacks_config)
            # 更新代付回调配置数据
            if self.action == 'updatePayoutCallbacksConfig':
                data_uuid = self.request_data.get('data_uuid')
                payout_callbacks_config = self.request_data.get('payout_callbacks_config') or {}
                request_method = payout_callbacks_config.get('request_method')
                encrypt_type = payout_callbacks_config.get('encrypt_type')
                if request_method not in REQUEST_METHOD.name_all:
                    return self.xtjson.json_params_error('request_method:参数错误！')
                if encrypt_type not in EncryptTypes.name_all:
                    return self.xtjson.json_params_error('encrypt_type:参数错误！')
                fields_col = payout_callbacks_config.get('fields_col') or []
                for fl in fields_col:
                    is_encrypt = fl.get('is_encrypt')
                    if not is_encrypt:
                        fl['is_encrypt'] = False
                    sys_fields = fl.get('sys_fields')
                    api_field = fl.get('api_field')
                    field_type = fl.get('field_type')
                    if fl.get('api_field') and not field_type:
                        return self.xtjson.json_params_error('参数类型未设置！'+sys_fields)
                    if len(sys_fields) > 100 or len(api_field) > 100:
                        return self.xtjson.json_params_error('固定参数有数据错误项！')
                self.MCLS.update_one({'uuid': data_uuid}, {'$set': {
                    'payout_callbacks_config': json.dumps(payout_callbacks_config),
                }})
                return self.xtjson.json_result(data=payout_callbacks_config)
        # 更新三方余额
        if self.check_password(CMS_PERMISSION_ALL.threePartyUpdateBalance):
            if self.action == 'getBalance':
                pay_channel_cls = PayModuleCls.module_cls.get(self.data_dict.get('module_code'))
                if not pay_channel_cls:
                    _text = '处理失败！无处理方式'
                    self.add_SystemLog(_text)
                    return self.xtjson.json_params_error(_text)

                _channel_d = {
                    "mch_id": self.data_dict.get("mch_id", ""),
                    "secret_key": self.data_dict.get("mch_secretkey", ""),
                    "secret_key2": self.data_dict.get("mch_secretkey2", ""),
                    "country": self.data_dict.get("country", ""),
                    "mch_account": self.data_dict.get("mch_account", ""),
                }
                _res = pay_channel_cls(_channel_d, {}).get_balance()

                # 添加通道日志
                log_dict = _res.get('log_dict') or {}
                log_dict.update({"three_party_uuid": self.data_uuid,})
                log_dict.update({"api_type": ThreepartyApiTypes.get_balance})
                ChannelApiLogTable.insert_one(log_dict)

                if not _res.get('status'):
                    _errmsg = _res.get("message") or _res.get('msg') or '余额更新失败！'
                    self.add_SystemLog(_errmsg)
                    return self.xtjson.json_params_error(_errmsg)

                self.MCLS.update_one({'_id': self.data_dict['_id']}, {'$set': {
                    'balance_amount': _res.get('balance')
                }})
                self.add_SystemLog(f'更新三方余额成功！三方名称：{self.data_dict["name"]}，最新余额：{_res.get("balance")}，数据uuid:{self.data_uuid}')
                return self.xtjson.json_result()
        # 更新三方银行配置
        if self.check_password(CMS_PERMISSION_ALL.threePartyPayountYThPz):
            # 三方银行配置
            if self.action == 'getBankDatas':
                datas = ThreePartyBankTable.find_many({'three_party_uuid': self.data_uuid})
                _dds = []
                for d in datas:
                    bank_Data = BankTable.find_one({'uuid':d.get('bank_uuid')}) or ''
                    _dds.append({
                        "uuid": d.get('uuid'),
                        "name":bank_Data.get('name'),
                        "bank_code":bank_Data.get('code'),
                        "statu":d.get('statu') or False,
                        "three_party_bank_code":d.get('three_party_bank_code') or '',
                        "amount_max":d.get('amount_max') or '',
                        "amount_min":d.get('amount_min') or '',
                    })
                return self.xtjson.json_result(data=_dds)
            # 更新三方银行配置
            if self.action == 'updateThreePartyBankcode':
                bank_datas = self.request_data.get('bank_datas') or []
                if not bank_datas:
                    return self.xtjson.json_params_error('不可缺少数据！')
                for data in bank_datas:
                    try:
                        amount_min = int(data.get('amount_min') or '')
                        amount_max = int(data.get('amount_max') or '')
                    except:
                        amount_min, amount_max = '', ''
                    ThreePartyBankTable.update_one({'uuid': data['uuid']}, {'$set': {
                        "statu": data.get('statu') or False,
                        "amount_min": amount_min,
                        "amount_max": amount_max,
                        "three_party_bank_code": data.get('three_party_bank_code') or '',
                    }})
                self.add_SystemLog('更新三方银行配置！')
                return self.xtjson.json_result()
        # 查看密钥数据
        if self.check_password(CMS_PERMISSION_ALL.threePartyCatMy):
            # 查看密钥数据
            if self.action == 'getSecretkeyData':
                google_code = self.request_data.get('google_code')
                if not google_code:
                    return self.xtjson.json_params_error('缺少数据！')

                google_key = self.current_admin_dict.get('google_key')
                if not google_key:
                    google_key = self.current_admin_dict.get('uuid')

                googleObj = GooleVerifyCls(
                    pwd=google_key,
                    s_label=self.project_other_config.get('GOOGLR_LABLE_MGR'),
                    account=self.data_dict.get('account')
                )
                if not googleObj.check_goole_code(google_code):
                    return self.xtjson.json_params_error('Google码错误！')
                _data = {
                    'mch_secretkey': self.data_dict.get('mch_secretkey'),
                    'mch_password': self.data_dict.get('mch_password'),
                }
                self.add_SystemLog(f'查看三方密钥数据，三方名称:{self.data_dict.get("name")}，数据id:{self.data_uuid}')
                return self.xtjson.json_result(data=_data)
        # 查看对接信息
        if self.check_permission(CMS_PERMISSION_ALL.threePartyDjxx):
            # 更新对接信息
            if self.action == 'edit_docking_info':
                docking_info = self.request_data.get('docking_info') or ''
                self.MCLS.update_one({'_id': self.data_dict['_id']}, {'$set': {'docking_info': docking_info}})
                self.add_SystemLog(f'编辑对接信息！三方id:{self.data_uuid}')
                return self.xtjson.json_result()
            # 查看对接信息
            if self.action == 'cat_docking_info':
                docking_info = self.data_dict.get('docking_info') or ''
                self.add_SystemLog(f'查看对接信息！三方id:{self.data_uuid}')
                return self.xtjson.json_result(data={'docking_info': docking_info})
        # 三方代收下单测试
        if self.check_permission(CMS_PERMISSION_ALL.threePartyPaymentDsXdTest):
            # 获取三方代收测试数据
            if self.action == 'get_payment_test_data':
                order_id = collection_generate_unique_order_id()
                mch_datas = []
                for data in MerchantTable.find_many({'statu': True, 'is_test_account': True, 'country': self.data_dict.get('country')}):
                    mch_datas.append({
                        'mch_uuid': data.get('uuid'),
                        'merchant_id': data.get('merchant_id'),
                        'merchant_name': data.get('merchant_name'),
                    })
                countryTunnelDatas = []
                tunnel_datas = TunnelTable.find_many({'country': self.data_dict['country']}) or []
                for data in tunnel_datas:
                    _td = ThreePartyPaymentConfigTable.find_one({
                        'three_party_uuid': self.data_uuid, 'tunnel_uuid': data.get('uuid'), 'statu': True
                    }) or {}
                    _lld = {}
                    _dd111 = ThreePartyPaymentConfigTable.find_one({
                        'three_party_uuid': self.data_uuid, 'tunnel_uuid': data.get('uuid')
                    })
                    if _td and _dd111:
                        _lld = {
                            'tunnel_name': data.get('tunnel_name'),
                            'tunnel_uuid': data.get('uuid'),
                        }
                    if _lld:
                        countryTunnelDatas.append(_lld)
                _result = {
                    'order_id': order_id,
                    'mch_datas': mch_datas,
                    'countryTunnelDatas': countryTunnelDatas,
                }
                return self.xtjson.json_result(data={'data': _result})
            # 三方代收下单测试
            if self.action == 'payment_test_order':
                merchant_id = self.request_data.get('merchant_id')
                amount = self.request_data.get('amount') or 0
                order_id = self.request_data.get('order_id') or ''
                tunnel_uuid = self.request_data.get('tunnel_uuid') or ''
                mch_data = MerchantTable.find_one({'merchant_id': merchant_id}) or {}
                if not mch_data:
                    return self.xtjson.json_params_error('商户id错误！')
                try:
                    amount = float(amount)
                except:
                    return self.xtjson.json_params_error('订单金额错误！')
                if not order_id:
                    return self.xtjson.json_params_error('缺少订单号！')
                if not tunnel_uuid:
                    return self.xtjson.json_params_error('缺少通道！')
                if not mch_data.get('is_test_account'):
                    return self.xtjson.json_params_error('商户错误！')
                tunnel_data = TunnelTable.find_one({'uuid': tunnel_uuid}) or {}
                if not tunnel_data:
                    return self.xtjson.json_params_error('通道错误！')
                payment_channel_data = ThreePartyPaymentConfigTable.find_one({
                    'three_party_uuid': self.data_uuid,
                    'tunnel_uuid': tunnel_uuid,
                })
                sf_chananel_config = ThreePartyPaymentConfigTable.find_one({
                    'tunnel_uuid': tunnel_data['uuid'],
                    'three_party_uuid': payment_channel_data.get('three_party_uuid'),
                }) or {}
                payment_channel_data['sf_chananel_config'] = sf_chananel_config
                _order_data = {
                    'merchant_id': merchant_id,
                    'merchant_order_id': shortuuid.uuid(),
                    'order_id': order_id,
                    'order_amount': amount,
                    'repay_amount': 0,
                    'actual_amount': 0,
                    'pay_statu': PAY_STATUS.notpay,
                    'force_ispay': False,

                    'callback_type': '',
                    'callback_statu': CallbackState.NOT_CALLEDBACK,
                    'callback_url': 'https://shijiepay.cc/testApi2',
                    'back_url': 'https://shijiepay.cc/testApi2',
                    'tunnel_uuid': tunnel_data.get('uuid'),
                    'channel_callback_statu': False,

                    'is_lose': False,
                    'lose_dealwith_statu': False,
                    'wallet_type_uuid': payment_channel_data.get('wallet_type_uuid'),
                    'payment_channel_uuid': payment_channel_data.get('uuid'),
                    'country': payment_channel_data.get('country') or '',
                }
                sf_data = ThreePartyTable.find_one({'uuid': payment_channel_data.get('three_party_uuid')})
                _state, _res = create_order_func(payment_channel_data, _order_data, tunnel_data, sf_data=sf_data, is_test=True)
                if not _state:
                    return self.xtjson.json_params_error(f'{_res}')

                _order_data['order_time'] = datetime.datetime.now()
                _order_data['three_party_uuid'] = payment_channel_data.get('three_party_uuid')

                payUrl = _res.get('payUrl')
                channel_order_id = _res.get('channel_order_id')
                _order_data['pay_url'] = payUrl
                _order_data['channel_order_id'] = channel_order_id
                CollectionOrderTable.insert_one(_order_data)
                paymentOrderProcessTable.insert_one({
                    'order_id': order_id,
                    'text': '订单创建成功！'
                })
                _result = {'payUrl': payUrl, 'systemOrderId': order_id, 'channel_order_id': channel_order_id}
                return self.xtjson.json_result(data=_result)
        # 三方代付下单测试
        if self.check_permission(CMS_PERMISSION_ALL.threePartyPaymentDfXdTest):
            if self.action == 'get_payout_test_data':
                order_id = payout_generate_unique_order_id()
                mch_datas = []
                for data in MerchantTable.find_many({'statu': True, 'is_test_account': True}):
                    mch_datas.append({
                        'mch_uuid': data.get('uuid'),
                        'merchant_id': data.get('merchant_id'),
                        'merchant_name': data.get('merchant_name'),
                    })
                _result = {
                    'order_id': order_id,
                    'mch_datas': mch_datas,
                }
                return self.xtjson.json_result(data={'data': _result})
            if self.action == 'payout_test_order':
                merchant_id = self.request_data.get('merchant_id')
                amount = self.request_data.get('amount') or 0
                order_id = self.request_data.get('order_id') or ''
                bank_code = self.request_data.get('bank_code') or ''
                bank_account = self.request_data.get('bank_account') or ''
                bank_username = self.request_data.get('bank_username') or ''
                if not merchant_id or not amount or not order_id or not bank_code or not bank_account or not bank_username:
                    return self.xtjson.json_params_error('缺少数据！')
                # print([
                #     merchant_id,
                #     amount,
                #     order_id,
                #     bank_code,
                #     bank_account,
                #     bank_username,
                # ])
                # return self.xtjson.json_result(data={'order_id': order_id, 'channel_order_id': '87856458568655'})
                # wt_data = WalletTypesTable.find_one({
                #     'country': self.data_dict.get('country'),
                # }) or {}
                # api_domain = GLOBAL_PROJECT_CONFIG.get('API_MAIN_DOMAIN') or ''
                # ouuid = shortuuid.uuid()
                # order_id = payout_generate_unique_order_id()
                # _order_data = {
                #     'uuid': ouuid,
                #     'merchant_id': merchant_id,
                #     'merchant_order_id': shortuuid.uuid(),
                #     'order_id': order_id,
                #     'order_amount': amount,
                #     'actual_amount': 0,
                #     'repay_amount': 0,
                #     'order_time': datetime.datetime.now(),
                #     'pay_statu': PAY_STATUS.notpay,
                #     'callback_statu': CallbackState.NOT_CALLEDBACK,
                #     'callback_url': f'/testApi2',
                #     'bank_memo': '',
                #     'payee_bank_code': bank_code or '',
                #     'payee_account': bank_account or '',
                #     'payee_owner': bank_username or '',
                #
                #     'country': self.data_dict.get('country'),
                #     'three_party_create_order': False,
                #
                #     'wallet_type': '',
                #     'is_test_order': True if merchant_data.get('is_test') else False,
                #
                #     'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_progress,
                #     'sf_create_error_msg': '',
                #     'wallet_type_uuid': wt_data.get('uuid'),
                # }
                # if merchant_data.get('telegram_group_id') and payout_verification_amount and payout_verification_amount <= amount:
                #     _order_data['manual_verification_type'] = ManualVerificationTypes.Unverified
                #
                # if not merchant_data.get('is_test'):
                #     _order_data.update({
                #         'three_party_uuid': sf_data.get('uuid'),
                #     })
                #
                # payoutOrderTable.insert_one(_order_data)
                # payoutOrderProcessTable.insert_one({
                #     'order_id': order_id, 'text': f'创建订单！代付三方：{sf_data.get("name")}'
                # })
                # payout_deduct(order_uuid=ouuid, merchant_data=merchant_data)
                return self.xtjson.json_params_error('创建订单失败！')

        # 复制并新增
        if self.check_password(CMS_PERMISSION_ALL.threePartyAdd):
            if self.action == 'copyNewThreeParty':
                new_name = self.request_data.get('new_name') or ''
                if not new_name or not new_name.strip():
                    return self.xtjson.json_params_error('缺少新建三方名称')
                _dd = {
                    'name': new_name.strip(),
                    'note': '',
                    'country': self.data_dict.get('country'),
                    'mch_id': '',
                    'mch_secretkey': '',
                    'mch_login_url': '',
                    'mch_account': '',
                    'mch_password': '',
                    'callback_ip': '',
                    'module_code': self.data_dict.get('module_code'),
                    'balance': 0,
                    'payout_statu': False,
                    'payment_statu': False,

                    'payout_amount_min': self.data_dict.get('payout_amount_min') or 0,
                    'payout_amount_max': self.data_dict.get('payout_amount_max') or 0,
                    'payout_ck_amount_min': self.data_dict.get('payout_ck_amount_min') or 0,
                    'payout_ck_amount_max': self.data_dict.get('payout_ck_amount_max') or 0,
                    'payout_daily_limit_count': self.data_dict.get('payout_daily_limit_count') or 0,
                    'min_limit_balance_amount': self.data_dict.get('min_limit_balance_amount') or 0,
                    'max_limit_balance_amount': self.data_dict.get('max_limit_balance_amount') or 0,
                    'max_consecutive_failures': self.data_dict.get('max_consecutive_failures') or 0,
                }
                _c_three_party_uuid = self.MCLS.insert_one(_dd)
                _datas1 = ThreePartyPaymentConfigTable.find_many({'three_party_uuid': self.data_uuid}) or []
                for data in _datas1:
                    _dl = {
                        'three_party_uuid': _c_three_party_uuid,
                        'tunnel_uuid': data.get('tunnel_uuid'),
                        'rate': data.get('rate') or 0,
                        'statu': True if data.get('statu') else False,
                        'mapping_param': data.get('mapping_param'),
                    }
                    ThreePartyPaymentConfigTable.insert_one(_dl)
                _datas2 = ThreePartyBankTable.find_many({'three_party_uuid': self.data_uuid}) or []
                for data in _datas2:
                    _data = {
                        'three_party_uuid': _c_three_party_uuid,
                        'bank_uuid': data.get('bank_uuid'),
                        'bank_code': data.get('bank_code'),
                        'three_party_bank_code': data.get('three_party_bank_code') or '',
                        'statu': True if data.get('statu') else False,

                        'wallet_type_uuid': data.get('wallet_type_uuid') or '',
                        'daily_limit_count': data.get('daily_limit_count') or 0,
                        'amount_min': data.get('amount_min') or 0,
                        'amount_max': data.get('amount_max') or 0,
                    }
                    if not ThreePartyBankTable.find_one(_data):
                        ThreePartyBankTable.insert_one(_data)

                self.add_SystemLog(f'复制并新建三方！复制的三方名称：{self.data_dict.get("name")}，新建的三方名称：{new_name.strip()}')
                return self.xtjson.json_result()
        # 配置驳回信息
        if self.check_password(CMS_PERMISSION_ALL.threePartyPzBhxx):
            if self.action == 'update_set_rejection_information':
                set_rejection_information = self.request_data.get('set_rejection_information') or ''
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': {
                    'set_rejection_information': set_rejection_information.strip(),
                }})
                self.add_SystemLog(f'更新三方配置驳回信息！三方名称：{self.data_dict.get("name")}，最新内容：{set_rejection_information.strip()}')
                return self.xtjson.json_result()
        # 接单配置
        if self.check_permission(CMS_PERMISSION_ALL.threePartyDfjdpz):
            if self.action == 'threePartyDfjdpz':
                payout_amount_min = self.request_data.get('payout_amount_min') or 0
                payout_amount_max = self.request_data.get('payout_amount_max') or 0
                payout_ck_amount_min = self.request_data.get('payout_ck_amount_min') or 0
                payout_ck_amount_max = self.request_data.get('payout_ck_amount_max') or 0
                payout_daily_limit_count = self.request_data.get('payout_daily_limit_count') or 0

                max_consecutive_failures = self.request_data.get('max_consecutive_failures') or 0
                min_limit_balance_amount = self.request_data.get('min_limit_balance_amount') or 0
                max_limit_balance_amount = self.request_data.get('max_limit_balance_amount') or 0

                payment_amount_min = self.request_data.get('payment_amount_min') or 0
                payment_amount_max = self.request_data.get('payment_amount_max') or 0

                sf_not_callback_close = self.request_data.get('sf_not_callback_close') or False

                try:
                    payout_amount_min = float(payout_amount_min)
                    payout_amount_max = float(payout_amount_max)
                    payout_ck_amount_min = float(payout_ck_amount_min)
                    payout_ck_amount_max = float(payout_ck_amount_max)
                    payout_daily_limit_count = int(payout_daily_limit_count)
                except:
                    return self.xtjson.json_params_error('金额数据输入错误！')

                try:
                    max_consecutive_failures = int(max_consecutive_failures)
                except:
                    return self.xtjson.json_params_error('数据错误！')
                try:
                    min_limit_balance_amount = int(min_limit_balance_amount)
                    max_limit_balance_amount = int(max_limit_balance_amount)
                    if min_limit_balance_amount > max_limit_balance_amount:
                        return self.xtjson.json_params_error('提醒金额错误！')
                except:
                    return self.xtjson.json_params_error('数据错误！')
                try:
                    payment_amount_min = int(payment_amount_min)
                    payment_amount_max = int(payment_amount_max)
                    if payment_amount_min > payment_amount_max:
                        return self.xtjson.json_params_error('提醒金额错误！')
                except:
                    return self.xtjson.json_params_error('数据错误！')

                _update_data = {
                    'payout_daily_limit_count': payout_daily_limit_count,
                    'payout_amount_min': payout_amount_min,
                    'payout_amount_max': payout_amount_max,
                    'payout_ck_amount_min': payout_ck_amount_min,
                    'payout_ck_amount_max': payout_ck_amount_max,
                    'max_consecutive_failures': max_consecutive_failures,
                    'min_limit_balance_amount': min_limit_balance_amount,
                    'max_limit_balance_amount': max_limit_balance_amount,
                    'payment_amount_min': payment_amount_min,
                    'payment_amount_max': payment_amount_max,
                    'sf_not_callback_close': True if sf_not_callback_close else False,
                }
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': _update_data})
                self.add_SystemLog(f'更新接单配置！更新内容：{_update_data}')
                return self.xtjson.json_result()
        #代付失败自动转发
        if self.action == 'update_payout_zdzf_statu':
            if self.data_dict.get('payout_zdzf_statu'):
                self.data_from['payout_zdzf_statu'] = False
                text = '关闭'
            else:
                self.data_from['payout_zdzf_statu'] = True
                text = '开启'
            self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': self.data_from})
            self.add_SystemLog(f'更新接受转发状态：{text}，三方名称：{self.data_dict.get("name")}，三方uuid:{self.data_uuid}')
            return self.xtjson.json_result()
        #请求三方下单
        if self.action == 'update_payout_qqsfxd_statu':
            if self.data_dict.get('payout_qqsfxd_statu'):
                self.data_from['payout_qqsfxd_statu'] = False
                text = '关闭'
            else:
                self.data_from['payout_qqsfxd_statu'] = True
                text = '开启'
            self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': self.data_from})
            self.add_SystemLog(f'更新请求三方下单状态：{text}，三方名称：{self.data_dict.get("name")}，三方uuid:{self.data_uuid}')
            return self.xtjson.json_result()
        #只能接收接单区间的订单
        if self.action == 'update_payout_znjdqjdd_statu':
            if self.data_dict.get('payout_znjdqjdd_statu'):
                self.data_from['payout_znjdqjdd_statu'] = False
                text = '关闭'
            else:
                self.data_from['payout_znjdqjdd_statu'] = True
                text = '开启'
            self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': self.data_from})
            self.add_SystemLog(f'更新区间接单状态：{text}，三方名称：{self.data_dict.get("name")}，三方uuid:{self.data_uuid}')
            return self.xtjson.json_result()


# 通道API日志
class ChannelApiLogView(CmsTableViewBase):
    title = '通道API日志'
    MCLS = ChannelApiLogTable
    add_url_rules = [['/channel/apiLog', 'channelApiLog']]
    per_page = 50
    sort = [['create_time', -1]]
    permission = CMS_PERMISSION_ALL.channelApiManage

    def get_filter_dict(self):
        fff = {}
        fff.update({
            'create_time': self.get_req_time('create_time')
        })

        three_party_name = request.args.get('three_party_name')
        if three_party_name and three_party_name.strip():
            _dd = ThreePartyTable.find_one({'name': three_party_name.strip()})
            fff['three_party_uuid'] = _dd.get('uuid')

        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas') or []
        _datas = []
        for data in all_datas:
            three_party_uuid = data.get('three_party_uuid') or ''
            three_party_data = ThreePartyTable.find_one({'uuid': three_party_uuid})
            data['three_party_name'] = three_party_data.get('name')
            _datas.append(data)
        self.context['all_datas'] = _datas


# 商户钱包配置
class walletManageView(CmsTableViewBase):
    title = '商户钱包配置'
    MCLS = walletCountryPayoutBankTable
    add_url_rules = [['/walletManage', 'walletManageView']]
    per_page = 50
    sort = [['create_time', -1]]
    permission = CMS_PERMISSION_ALL.walletManage

    def get_filter_dict(self):
        fff = {}
        wallet_uuid = request.args.get('wallet_uuid')
        if wallet_uuid and wallet_uuid.split():
            fff['wallet_type_uuid'] = wallet_uuid
        bank_name = request.args.get('bank_name')
        if bank_name and bank_name.split():
            bank_data = BankTable.find_one({'name': bank_name.strip()}) or {}
            fff['bank_uuid'] = bank_data.get('uuid')
        bank_code = request.args.get('bank_code')
        if bank_code and bank_code.split():
            fff['bank_code'] = {
                "$regex": f"^{bank_code}",
                "$options": "i"
            }
        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas') or []
        for data in all_datas:
            bank_uuid = data.get('bank_uuid') or ''
            bank_data = BankTable.find_one({'uuid': bank_uuid}) or {}
            data['bank_name'] = bank_data.get('name')
            wallet_type_data = WalletTypesTable.find_one({'uuid': data.get('wallet_type_uuid')}) or {}
            data['wallet_name'] = wallet_type_data.get('name')

        self.context['all_datas'] = all_datas

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.walletPlXgfl):
            if self.action == 'batch_edit_rate':
                data_uuids = self.request_data.get('data_uuids') or []
                rate = self.request_data.get('rate') or 0
                try:
                    rate = round(float(rate), 4)
                except:
                    return self.xtjson.json_params_error('费率错误！')
                for data_uuid in data_uuids:
                    self.MCLS.update_one({'uuid': data_uuid}, {'$set': {'rate': rate, 'update_time': datetime.datetime.now()}})
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.walletXgqjfy):
            if self.action == 'batch_edit_interval_amount':
                data_uuids = self.request_data.get('data_uuids') or []
                interval_datas = self.request_data.get('interval_datas') or []
                for data_uuid in data_uuids:
                    for data in interval_datas:
                        start_amount = data.get('start_amount') or 0
                        end_amount = data.get('end_amount') or 0
                        amount = data.get('amount') or 0
                        try:
                            start_amount = int(start_amount)
                        except:
                            continue
                        try:
                            end_amount = int(end_amount)
                        except:
                            continue
                        try:
                            amount = int(amount)
                        except:
                            continue
                    self.MCLS.update_one({'uuid': data_uuid}, {'$set': {
                        'interval_datas': interval_datas
                    }})
                self.add_SystemLog(f'批量修改代付费用金额区间!')
                return self.xtjson.json_result()

    def post_data_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.walletEdit):
            if self.action == 'edit_data':
                rate = self.request_data.get('rate') or 0
                single_fee_amount = self.request_data.get('single_fee_amount') or 0
                try:
                    rate = round(float(rate), 4)
                except:
                    return self.xtjson.json_params_error('费率错误！')
                try:
                    single_fee_amount = round(float(single_fee_amount), 4)
                except:
                    return self.xtjson.json_params_error('单笔费用错误！')

                self.data_from['rate'] = rate
                self.data_from['update_time'] = datetime.datetime.now()
                self.data_from['single_fee_amount'] = single_fee_amount
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': self.data_from})
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.walletXgqjfy):
            if self.action == 'edit_interval_amount':
                interval_datas = self.request_data.get('interval_datas') or []
                for data in interval_datas:
                    start_amount = data.get('start_amount') or 0
                    end_amount = data.get('end_amount') or 0
                    amount = data.get('amount') or 0
                    try:
                        start_amount = int(start_amount)
                    except:
                        continue
                    try:
                        end_amount = int(end_amount)
                    except:
                        continue
                    try:
                        amount = int(amount)
                    except:
                        continue
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {
                    'interval_datas': interval_datas
                }})
                self.add_SystemLog(f'修改代付费用金额区间，数据uuid:{self.data_uuid}')
                return self.xtjson.json_result()


# 商户代付银行
class mchPayoutBankView(CmsTableViewBase):
    title = '商户代付银行'
    MCLS = mchPayoutBankTable
    add_url_rules = [['/mchPayoutBank', 'mchPayoutBankView']]
    per_page = 50
    sort = [['create_time', -1]]
    permission = CMS_PERMISSION_ALL.mchPayoutBankManage

    def get_filter_dict(self):
        fff = {}
        merchant_name = request.args.get('merchant_name')
        if merchant_name and merchant_name.strip():
            mch_data = MerchantTable.find_one({'merchant_name': merchant_name})
            fff.update({
                'merchant_uuid': mch_data.get('uuid'),
            })

        wallet_type_uuid = request.args.get('wallet_type_uuid')
        if wallet_type_uuid and wallet_type_uuid.strip():
            fff.update({
                'wallet_type_uuid': wallet_type_uuid,
            })

        bank_code = request.args.get('bank_code')
        if bank_code and bank_code.split():
            fff['bank_code'] = {
                "$regex": f"^{bank_code}",
                "$options": "i"
            }
        return fff

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas') or []
        for data in all_datas:
            merchant_uuid = data.get('merchant_uuid') or ''
            mch_data = MerchantTable.find_one({'uuid': merchant_uuid}) or {}
            if not mch_data:
                self.MCLS.delete_one({'_id': data.get('_id')})
                del data
                continue
            data['merchant_name'] = mch_data.get('merchant_name')
            bank_uuid = data.get('bank_uuid') or ''
            bank_data = BankTable.find_one({'uuid': bank_uuid}) or {}
            data['bank_name'] = bank_data.get('name')
            data['country_name'] = COUNTRYS.COUNTRY_DICT.get(data['country']).get('country_name')
            data['country'] = COUNTRYS.COUNTRY_DICT.get(data['country']).get('name')

            wallet_type_data = WalletTypesTable.find_one({'uuid': data.get('wallet_type_uuid')}) or {}
            data['wallet_name'] = wallet_type_data.get('name')

        self.context['all_datas'] = all_datas

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.mchPayoutBankStatu):
            if self.action == 'batch_statu_open':
                data_uuids = self.request_data.get('data_uuids') or []
                for data_uuid in data_uuids:
                    self.MCLS.update_one({'uuid': data_uuid}, {'$set': {'statu': True, 'update_time': datetime.datetime.now()}})
                return self.xtjson.json_result()
            if self.action == 'batch_statu_close':
                data_uuids = self.request_data.get('data_uuids') or []
                for data_uuid in data_uuids:
                    self.MCLS.update_one({'uuid': data_uuid}, {'$set': {'statu': False, 'update_time': datetime.datetime.now()}})
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.mchPayoutBankPlXgfl):
            if self.action == 'batch_edit_rate':
                data_uuids = self.request_data.get('data_uuids') or []
                rate = self.request_data.get('rate') or 0
                try:
                    rate = round(float(rate), 4)
                except:
                    return self.xtjson.json_params_error('费率错误！')
                for data_uuid in data_uuids:
                    self.MCLS.update_one({'uuid': data_uuid}, {'$set': {'rate': rate, 'update_time': datetime.datetime.now()}})
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.mchPayoutBankFyqjpz):
            if self.action == 'batch_edit_single_fee_amount':
                data_uuids = self.request_data.get('data_uuids') or []
                single_fee_amount = self.request_data.get('single_fee_amount') or 0
                try:
                    single_fee_amount = round(float(single_fee_amount), 4)
                except:
                    return self.xtjson.json_params_error('费率错误！')
                for data_uuid in data_uuids:
                    self.MCLS.update_one({'uuid': data_uuid}, {'$set': {'single_fee_amount': single_fee_amount, 'update_time': datetime.datetime.now()}})
                return self.xtjson.json_result()
            if self.action == 'batch_edit_interval_amount':
                data_uuids = self.request_data.get('data_uuids') or []
                interval_datas = self.request_data.get('interval_datas') or []
                for data_uuid in data_uuids:
                    for data in interval_datas:
                        start_amount = data.get('start_amount') or 0
                        end_amount = data.get('end_amount') or 0
                        amount = data.get('amount') or 0
                        try:
                            start_amount = int(start_amount)
                        except:
                            continue
                        try:
                            end_amount = int(end_amount)
                        except:
                            continue
                        try:
                            amount = int(amount)
                        except:
                            continue
                    self.MCLS.update_one({'uuid': data_uuid}, {'$set': {
                        'interval_datas': interval_datas
                    }})
                self.add_SystemLog(f'批量修改代付费用金额区间!')
                return self.xtjson.json_result()

    def post_data_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.mchPayoutBankDeit):
            if self.action == 'edit_data':
                rate = self.request_data.get('rate') or 0
                single_fee_amount = self.request_data.get('single_fee_amount') or 0
                try:
                    rate = round(float(rate), 4)
                except:
                    return self.xtjson.json_params_error('费率错误！')
                try:
                    single_fee_amount = round(float(single_fee_amount), 4)
                except:
                    return self.xtjson.json_params_error('单笔费用错误！')

                self.data_from['rate'] = rate
                self.data_from['single_fee_amount'] = single_fee_amount
                self.data_from['update_time'] = datetime.datetime.now()
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': self.data_from})
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.mchPayoutBankFyqjpz):
            if self.action == 'edit_interval_amount':
                interval_datas = self.request_data.get('interval_datas') or []
                for data in interval_datas:
                    start_amount = data.get('start_amount') or 0
                    end_amount = data.get('end_amount') or 0
                    amount = data.get('amount') or 0
                    try:
                        start_amount = int(start_amount)
                    except:
                        continue
                    try:
                        end_amount = int(end_amount)
                    except:
                        continue
                    try:
                        amount = int(amount)
                    except:
                        continue
                self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {
                    'interval_datas': interval_datas
                }})
                self.add_SystemLog(f'修改代付费用金额区间，数据uuid:{self.data_uuid}')
                return self.xtjson.json_result()


# 商户钱包类型
class WalletTypesView(CmsTableViewBase):
    title = '商户钱包类型'
    MCLS = WalletTypesTable
    add_url_rules = [['/walletTypes', 'WalletTypesView']]
    per_page = 50
    sort = [['create_time', -1]]
    permission = CMS_PERMISSION_ALL.WalletTypes

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.WalletTypesAdd):
            if self.action == 'add_wallet':
                name = self.request_data.get('name') or ''
                country = self.request_data.get('country') or ''
                note = self.request_data.get('note') or ''
                code = self.request_data.get('code') or ''
                if not name:
                    return self.xtjson.json_params_error('请输入钱包名称！')
                if not country:
                    return self.xtjson.json_params_error('请选择国家！')
                if not code:
                    return self.xtjson.json_params_error('请输入编码！')
                _cc = self.MCLS.find_one({'code': code.strip(), 'country': country})
                if _cc:
                    return self.xtjson.json_params_error('编码重复！')
                data = {
                    'name': name,
                    'country': country,
                    'code': code,
                    'note': note,
                }
                wallet_type_uuid = self.MCLS.insert_one(data)
                mch_datas = MerchantTable.find_many({
                    'country': country,
                })
                # 商户绑定钱包
                for mch_data in mch_datas:
                    _cc = MchWalletTable.find_one({'mch_uuid': mch_data['uuid'], 'wallet_type_uuid': wallet_type_uuid})
                    if _cc:
                        continue
                    MchWalletTable.insert_one({
                        'mch_uuid': mch_data['uuid'],
                        'wallet_type_uuid': wallet_type_uuid,
                        'balance_amount': 0,
                        'freeze_amount': 0,
                    })
                # 添加商户钱包银行配置
                bank_datas = BankTable.find_many({'country': country})
                for data in bank_datas:
                    if walletCountryPayoutBankTable.find_one({
                        'wallet_type_uuid': wallet_type_uuid,
                        'country': country,
                        'bank_code': data.get('code'),
                        'bank_uuid': data.get('uuid'),
                    }):
                        continue
                    walletCountryPayoutBankTable.insert_one({
                        'wallet_type_uuid': wallet_type_uuid,
                        'country': country,
                        'rate': 0,
                        'bank_code': data.get('code'),
                        'bank_uuid': data.get('uuid'),
                        'single_fee_amount': 0,
                        'update_time': datetime.datetime.now(),
                    })

                self.add_SystemLog(f'添加钱包类型！名称：{name}')
                return self.xtjson.json_result()

    def post_data_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.WalletTypesEdit):
            if self.action == 'edit_wallet':
                name = self.request_data.get('name') or ''
                country = self.request_data.get('country') or ''
                note = self.request_data.get('note') or ''
                code = self.request_data.get('code') or ''
                if not name:
                    return self.xtjson.json_params_error('请输入钱包名称！')
                if not country:
                    return self.xtjson.json_params_error('请选择国家！')
                if not code:
                    return self.xtjson.json_params_error('请输入编码！')
                _cc = self.MCLS.find_one({'code': code.strip(), 'country': country})
                if _cc and _cc.get('uuid') != self.data_uuid:
                    return self.xtjson.json_params_error('编码重复！')
                data = {
                    'name': name,
                    'country': country,
                    'code': code,
                    'note': note,
                }
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': data})
                self.add_SystemLog(f'修改商户钱包类型！钱包uuid:{self.data_uuid}，钱包名称：{name}')
                return self.xtjson.json_result()


# 通道费率管理
class TunnelRateView(CmsTableViewBase):
    title = '通道费率管理'
    MCLS = TunnelRateTable
    add_url_rules = [['/tunnelRate', 'TunnelRateView']]
    per_page = 50
    sort = [['create_time', -1]]
    permission = CMS_PERMISSION_ALL.tunnelRateManage

    def update_result_data(self):
        tunnel_datas = []
        for tunnel in TunnelTable.find_many({}):
            tunnel_datas.append({
                'uuid': tunnel['uuid'],
                'name': tunnel['tunnel_name'],
                'country': tunnel['country'],
            })
        return {'tunnel_datas': tunnel_datas}

    def dealwith_main_context(self):
        all_datas = self.context.get('all_datas')
        datas = []
        for data in all_datas:
            TunnelTable.find_one({'uuid': data['uuid']})
            datas.append(data)
        self.context['all_datas'] = datas

    def post_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.tunnelRateAdd):
            if self.action == 'add':
                name = self.request_data.get('name')
                tunnel_uuid = self.request_data.get('tunnel_uuid')
                country = self.request_data.get('country')
                rate = self.request_data.get('rate')
                if not tunnel_uuid or not country or not rate or not name:
                    return self.xtjson.json_params_error('缺少数据！')
                try:
                    rate = float(rate)
                except:
                    rate = 0
                self.MCLS.insert_one({
                    'name': name,
                    'tunnel_uuid': tunnel_uuid,
                    'country': country,
                    'rate': rate,
                })
                self.add_SystemLog(f'添加通道费率数据，名称：{name.strip()}')
                return self.xtjson.json_result()

    def post_data_other_way(self):
        if self.check_permission(CMS_PERMISSION_ALL.tunnelRateEdit):
            if self.action == 'edit':
                name = self.request_data.get('name')
                tunnel_uuid = self.request_data.get('tunnel_uuid')
                country = self.request_data.get('country')
                rate = self.request_data.get('rate')
                if not tunnel_uuid or not country or not rate or not name:
                    return self.xtjson.json_params_error('缺少数据！')
                try:
                    rate = float(rate)
                except:
                    rate = 0
                ddl = {
                    'name': name,
                    'tunnel_uuid': tunnel_uuid,
                    'country': country,
                    'rate': rate,
                }
                self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': ddl})
                self.add_SystemLog(f'修改通道费率信息，最新：{ddl}')
                return self.xtjson.json_result()
        if self.check_permission(CMS_PERMISSION_ALL.tunnelRateDel):
            if self.action == 'del':
                self.MCLS.delete_one({'_id': self.data_dict.get('_id')})
                self.add_SystemLog(f'删除通道费率信息！名称：{self.data_dict.get("name").strip()}')
                return self.xtjson.json_result()



###################################################



# 三方接口API列表
class ThreePartyAPiListView(CmsTableViewBase):
    add_url_rules = [['/threeParty/apis', 'ThreePartyAPiListView']]
    title = '三方API列表'
    per_page = 30
    sort = [['create_time', -1]]
    MCLS = ThreePartyAPiTable
    permission = CMS_PERMISSION_ALL.threePartyManage

    def post_other_way(self):
        if self.action == 'add_api':
            name = self.request_data.get('name') or ''
            three_party_uuid = self.request_data.get('three_party_uuid') or ''
            note = self.request_data.get('note') or ''
            api_type = self.request_data.get('api_type') or ''
            if not name or not name or not three_party_uuid or not api_type:
                return self.xtjson.json_params_error('缺少数据！')
            three_party_data = ThreePartyTable.find_one({'uuid': three_party_uuid})
            if not three_party_data:
                return self.xtjson.json_params_error('三方数据不存在！')
            self.data_from = {
                "name": name,
                "note": note,
                "api_type": api_type,
                "three_party_uuid": three_party_uuid,
                "statu": False,
                'country': three_party_data.get('country'),
            }
            data_uuid = self.MCLS.insert_one(self.data_from)
            ThreePartyAPiConfigTable.insert_one({
                'three_party_api_uuid': data_uuid,
            })
            self.add_SystemLog(f'三方API添加成功！名称：{name}，数据UUID：{data_uuid}')
            return self.xtjson.json_result()

    def post_data_other_way(self):
        if self.action == 'edit_api':
            name = self.request_data.get('name') or ''
            three_party_uuid = self.request_data.get('three_party_uuid') or ''
            note = self.request_data.get('note') or ''
            if not name or not name or not three_party_uuid:
                return self.xtjson.json_params_error('缺少数据！')
            three_party_data = ThreePartyTable.find_one({'uuid': three_party_uuid})
            if not three_party_data:
                return self.xtjson.json_params_error('三方数据不存在！')
            self.data_from = {
                "name": name,
                "note": note,
                "three_party_uuid": three_party_uuid,
                'country': three_party_data.get('country'),
            }
            data_uuid = self.MCLS.update_one({'_id': self.data_dict.get('_id')}, {'$set': self.data_from})
            self.add_SystemLog(f'三方API修改成功！名称：{name}，数据UUID：{data_uuid}')
            return self.xtjson.json_result()
        if self.action == 'del':
            self.MCLS.delete_one({'uuid': self.data_uuid})
            self.add_SystemLog(f'三方API接口删除成功！名称：{self.data_dict.get("name")}，数据uuid: {self.data_uuid}')
            return self.xtjson.json_result()
        if self.action == 'updateStatu':
            if self.data_dict.get('statu'):
                statu = False
                _text = '关闭三方API接口状态成功！名称：{self.data_dict.get("name")}，数据uuid: {self.data_uuid'
            else:
                statu = True
                _text = '开启三方API接口状态成功！名称：{self.data_dict.get("name")}，数据uuid: {self.data_uuid'
            self.MCLS.update_one({'uuid': self.data_uuid}, {'$set': {'statu': statu}})
            self.add_SystemLog(_text)
            return self.xtjson.json_result()


# 三方API配置(待开发)
class ThreePartyApiConfigView(CmsFormViewBase):
    add_url_rules = [['/threeParty/apis/<string:dataUid>', 'ThreePartyApiConfigView']]
    title = '三方API配置'
    per_page = 30
    MCLS = ThreePartyAPiConfigTable
    permission = CMS_PERMISSION_ALL.threePartyApiConfig

    def post_other_way(self):
        dataUid = self.kwargs.get('dataUid') or ''
        data = self.MCLS.find_one({'three_party_api_uuid': dataUid}) or {}
        if not data:
            return self.xtjson.json_params_error()
        if self.action == 'getApiConfig':
            _result = {
                "uuid": data.get('uuid'),
                "api_url": data.get('api_url') or '',
                "request_method": data.get('request_method') or '',
                "is_null_value_encrypt": data.get('is_null_value_encrypt') or False,
                "encrypt_type": data.get('encrypt_type') or '',
                "fields_col": data.get('fields_col') or [],
                "header_col": data.get('header_col') or [],
                "add_fields": data.get('add_fields') or [],
                "return_data": data.get('return_data') or {},
            }
            return self.xtjson.json_result(data=_result)

    def post_data_other_way(self):
        dataUid = self.kwargs.get('dataUid') or ''
        api_Data = ThreePartyAPiTable.find_one({'uuid': dataUid}) or {}
        three_party_data = ThreePartyTable.find_one({'uuid': api_Data.get('three_party_uuid')})
        if not api_Data or not three_party_data:
            return self.xtjson.json_params_error('操作错误！')

        if self.action == 'updateApiConfig':
            api_url = str(self.request_data.get('api_url') or '').replace(' ','')
            request_method = self.request_data.get('request_method') or ''
            encrypt_type = self.request_data.get('encrypt_type') or ''
            is_null_value_encrypt = self.request_data.get('is_null_value_encrypt') or False
            fields_col = self.request_data.get('fields_col') or []
            header_col = self.request_data.get('header_col') or []
            add_fields = self.request_data.get('add_fields') or []
            return_data = self.request_data.get('return_data') or {}

            # 编辑代收API配置处理
            if api_Data.get('api_type') == ThreepartyApiTypes.payment:
                if not api_url or not request_method:
                    return self.xtjson.json_params_error()
                if request_method not in REQUEST_METHOD.name_all or not encrypt_type:
                    return self.xtjson.json_params_error('request_method:数据错误！')
                if not fields_col:
                    return self.xtjson.json_params_error('未设置固定参数！')
                _fields_col = []
                for fl in fields_col:
                    is_encrypt = fl.get('is_encrypt')
                    if not is_encrypt:
                        fl['is_encrypt'] = False
                    sys_fields = fl.get('sys_fields')
                    api_field = fl.get('api_field')
                    field_type = fl.get('field_type') or ''
                    value = fl.get('value') or ''
                    if field_type and not api_field:
                        fl['api_field'] = field_type
                    if len(value) > 100 or len(sys_fields) > 100 or len(api_field) > 100:
                        return self.xtjson.json_params_error('固定参数有数据错误项！')

                for af in add_fields:
                    is_encrypt = af.get('is_encrypt')
                    if not is_encrypt:
                        af['is_encrypt'] = False
                    keyl = af.get('key')
                    field_type = af.get('field_type') or 'string'
                    value = af.get('value') or ''
                    if not keyl or not value:
                        return self.xtjson.json_params_error('动态添加参数有未设置项！')
                    if len(keyl) > 100 or len(field_type) > 100 or len(value) > 100:
                        return self.xtjson.json_params_error('添加参数有数据错误项！')
                for hl in header_col:
                    keyl = hl.get('key')
                    value = hl.get('value') or ''
                    field_type = hl.get('field_type') or 'string'
                    if not keyl or not value:
                        return self.xtjson.json_params_error('header参数有未设置项！')
                    if len(keyl) > 100 or len(value) > 10 or len(field_type) > 100:
                        return self.xtjson.json_params_error('header参数有数据错误项！')

                # 获取状态字段json路径，状态成功值，状态失败值，备注信息字段json路径，支付地址字段josn路径
                for k in ['get_statu_field', 'success_value', 'fail_value', 'msg_field', 'pay_url']:
                    _v = return_data.get(k) or ''
                    if not _v or not _v.strip():
                        return self.xtjson.json_params_error('处理响应信息部分有未设置项')
                ThreePartyAPiConfigTable.update_one({'uuid': self.data_uuid}, {'$set': {
                    'api_url': api_url,
                    'encrypt_type': encrypt_type,
                    'request_method': request_method,
                    'fields_col': fields_col,
                    'is_null_value_encrypt': is_null_value_encrypt or False,
                    'header_col': header_col,
                    'add_fields': add_fields,
                    'return_data': return_data
                }})
                self.add_SystemLog('修改API配置信息成功！')
                return self.xtjson.json_result()
            # 编辑获取余额API配置处理
            if api_Data.get('api_type') == ThreepartyApiTypes.get_balance:
                if not api_url or not request_method:
                    return self.xtjson.json_params_error()
                if request_method not in REQUEST_METHOD.name_all or not encrypt_type:
                    return self.xtjson.json_params_error('request_method:数据错误！')
                if not fields_col:
                    return self.xtjson.json_params_error('未设置固定参数！')
                for fl in fields_col:
                    is_encrypt = fl.get('is_encrypt')
                    if not is_encrypt:
                        fl['is_encrypt'] = False
                    sys_fields = fl.get('sys_fields')
                    api_field = fl.get('api_field')
                    field_type = fl.get('field_type') or ''
                    value = fl.get('value') or ''
                    if fl.get('api_field') or not fl.get('api_field'):
                        return self.xtjson.json_params_error('固定参数有未设置项！')
                    if len(value) > 100 or len(sys_fields) > 100 or len(api_field) > 100:
                        return self.xtjson.json_params_error('固定参数有数据错误项！')
                for af in add_fields:
                    is_encrypt = af.get('is_encrypt')
                    if not is_encrypt:
                        af['is_encrypt'] = False
                    keyl = af.get('key')
                    field_type = af.get('field_type')
                    value = af.get('value') or ''
                    if not field_type:
                        af['field_type'] = 'string'

                    if keyl and not value:
                        return self.xtjson.json_params_error('添加参数有未设置项！')
                    if not keyl and value:
                        return self.xtjson.json_params_error('header参数有未设置项！')
                    if len(keyl) > 100 or len(field_type) > 100 or len(value) > 100:
                        return self.xtjson.json_params_error('添加参数有数据错误项！')
                for hl in header_col:
                    keyl = hl.get('key')
                    value = hl.get('value') or ''
                    if not hl.get('keyl') or not hl.get('field_type'):
                        return self.xtjson.json_params_error('header参数有未设置项！')
                    if len(keyl) > 100 or len(value) > 100:
                        return self.xtjson.json_params_error('header参数有数据错误项！')

                # 获取状态字段json路径，状态成功值，状态失败值，备注信息字段json路径，余额字段josn路径
                for k in ['get_statu_field', 'success_value', 'fail_value', 'msg_field', 'balance_amount_field']:
                    _v = return_data.get(k) or ''
                    if not _v or not _v.strip():
                        return self.xtjson.json_params_error('处理响应信息部分有未设置项')
                ThreePartyAPiConfigTable.update_one({'uuid': self.data_uuid}, {'$set': {
                    'api_url': api_url,
                    'encrypt_type': encrypt_type,
                    'request_method': request_method,
                    'fields_col': fields_col,
                    'is_null_value_encrypt': is_null_value_encrypt or False,
                    'header_col': header_col, 'add_fields': add_fields,
                    'return_data': return_data
                }})
                self.add_SystemLog('修改API配置信息成功！')
                return self.xtjson.json_result()
            # 编辑代付API配置处理
            if api_Data.get('api_type') == ThreepartyApiTypes.payout:
                if not api_url or not request_method:
                    return self.xtjson.json_params_error()
                if request_method not in REQUEST_METHOD.name_all or not encrypt_type:
                    return self.xtjson.json_params_error('request_method:数据错误！')
                if not fields_col:
                    return self.xtjson.json_params_error('未设置固定参数！')
                for fl in fields_col:
                    is_encrypt = fl.get('is_encrypt')
                    if not is_encrypt:
                        fl['is_encrypt'] = False
                    sys_fields = fl.get('sys_fields')
                    api_field = fl.get('api_field')
                    field_type = fl.get('field_type') or ''
                    value = fl.get('value') or ''
                    if fl.get('api_field') and not field_type:
                        return self.xtjson.json_params_error('固定参数有未设置项！')
                    if len(value) > 100 or len(sys_fields) > 100 or len(api_field) > 100:
                        return self.xtjson.json_params_error('固定参数有数据错误项！')
                for af in add_fields:
                    is_encrypt = af.get('is_encrypt')
                    if not is_encrypt:
                        af['is_encrypt'] = False
                    keyl = af.get('key')
                    field_type = af.get('field_type')
                    value = af.get('value') or ''
                    if not field_type:
                        af['field_type'] = 'string'

                    if keyl and not value:
                        return self.xtjson.json_params_error('添加参数有未设置项！')
                    if not keyl and value:
                        return self.xtjson.json_params_error('header参数有未设置项！')
                    if len(keyl) > 100 or len(field_type) > 100 or len(value) > 100:
                        return self.xtjson.json_params_error('添加参数有数据错误项！')
                for hl in header_col:
                    keyl = hl.get('key')
                    value = hl.get('value') or ''
                    if not keyl and not value:
                        continue
                    if hl.get('keyl') and not hl.get('field_type'):
                        return self.xtjson.json_params_error('header参数有未设置项！')
                    if not hl.get('keyl') and hl.get('field_type'):
                        return self.xtjson.json_params_error('header参数有未设置项！')
                    if len(keyl) > 100 or len(value) > 100:
                        return self.xtjson.json_params_error('header参数有数据错误项！')

                # 获取状态字段json路径，状态成功值，状态失败值，备注信息字段json路径
                for k in ['get_statu_field', 'success_value', 'fail_value', 'msg_field']:
                    _v = return_data.get(k) or ''
                    if not _v or not _v.strip():
                        return self.xtjson.json_params_error('处理响应信息部分有未设置项')
                ThreePartyAPiConfigTable.update_one({'uuid': self.data_uuid}, {'$set': {
                    'api_url': api_url,
                    'encrypt_type': encrypt_type,
                    'request_method': request_method,
                    'fields_col': fields_col,
                    'is_null_value_encrypt': is_null_value_encrypt or False,
                    'header_col': header_col, 'add_fields': add_fields,
                    'return_data': return_data
                }})
                self.add_SystemLog('修改API配置信息成功！')
                return self.xtjson.json_result()
            # 编辑代付查询API配置处理
            if api_Data.get('api_type') == ThreepartyApiTypes.payment_check_order:
                if not api_url or not request_method:
                    return self.xtjson.json_params_error()
                if request_method not in REQUEST_METHOD.name_all or not encrypt_type:
                    return self.xtjson.json_params_error('request_method:数据错误！')
                if not fields_col:
                    return self.xtjson.json_params_error('未设置固定参数！')
                for fl in fields_col:
                    is_encrypt = fl.get('is_encrypt')
                    if not is_encrypt:
                        fl['is_encrypt'] = False
                    sys_fields = fl.get('sys_fields')
                    api_field = fl.get('api_field')
                    field_type = fl.get('field_type') or ''
                    value = fl.get('value') or ''
                    if fl.get('api_field') or not field_type:
                        return self.xtjson.json_params_error('固定参数有未设置项！')
                    if len(value) > 100 or len(sys_fields) > 100 or len(api_field) > 100or len(field_type) > 100:
                        return self.xtjson.json_params_error('固定参数有数据错误项！')
                for af in add_fields:
                    is_encrypt = af.get('is_encrypt')
                    if not is_encrypt:
                        af['is_encrypt'] = False
                    keyl = af.get('key')
                    field_type = af.get('field_type')
                    value = af.get('value') or ''
                    if not field_type:
                        af['field_type'] = 'string'

                    if keyl and not value:
                        return self.xtjson.json_params_error('添加参数有未设置项！')
                    if not keyl and value:
                        return self.xtjson.json_params_error('header参数有未设置项！')
                    if len(keyl) > 100 or len(field_type) > 100 or len(value) > 100:
                        return self.xtjson.json_params_error('添加参数有数据错误项！')
                for hl in header_col:
                    keyl = hl.get('key')
                    value = hl.get('value') or ''
                    if not keyl and not value:
                        continue
                    if not hl.get('keyl') or not hl.get('field_type'):
                        return self.xtjson.json_params_error('header参数有未设置项！')
                    if len(keyl) > 100 or len(value) > 100:
                        return self.xtjson.json_params_error('header参数有数据错误项！')

                # 获取状态字段json路径，状态成功值，状态失败值，备注信息字段json路径
                for k in ['get_statu_field', 'success_value', 'fail_value', 'msg_field']:
                    _v = return_data.get(k) or ''
                    if not _v or not _v.strip():
                        return self.xtjson.json_params_error('处理响应信息部分有未设置项')
                ThreePartyAPiConfigTable.update_one({'uuid': self.data_uuid}, {'$set': {
                    'api_url': api_url,
                    'encrypt_type': encrypt_type,
                    'request_method': request_method,
                    'fields_col': fields_col,
                    'is_null_value_encrypt': is_null_value_encrypt or False,
                    'header_col': header_col, 'add_fields': add_fields,
                    'return_data': return_data
                }})
                self.add_SystemLog('修改API配置信息成功！')
                return self.xtjson.json_result()
            # 编辑代付查询API配置处理
            if api_Data.get('api_type') == ThreepartyApiTypes.payout_check_order:
                if not api_url or not request_method:
                    return self.xtjson.json_params_error()
                if request_method not in REQUEST_METHOD.name_all or not encrypt_type:
                    return self.xtjson.json_params_error('request_method:数据错误！')
                if not fields_col:
                    return self.xtjson.json_params_error('未设置固定参数！')
                for fl in fields_col:
                    is_encrypt = fl.get('is_encrypt')
                    if not is_encrypt:
                        fl['is_encrypt'] = False
                    sys_fields = fl.get('sys_fields')
                    api_field = fl.get('api_field')
                    field_type = fl.get('field_type') or ''
                    value = fl.get('value') or ''
                    if fl.get('api_field') or not field_type:
                        return self.xtjson.json_params_error('固定参数有未设置项！')
                    if len(value) > 100 or len(sys_fields) > 100 or len(api_field) > 100:
                        return self.xtjson.json_params_error('固定参数有数据错误项！')
                for af in add_fields:
                    is_encrypt = af.get('is_encrypt')
                    if not is_encrypt:
                        af['is_encrypt'] = False
                    keyl = af.get('key')
                    field_type = af.get('field_type')
                    value = af.get('value') or ''
                    if not field_type:
                        af['field_type'] = 'string'

                    if keyl and not value:
                        return self.xtjson.json_params_error('添加参数有未设置项！')
                    if not keyl and value:
                        return self.xtjson.json_params_error('header参数有未设置项！')
                    if len(keyl) > 100 or len(field_type) > 100 or len(value) > 100:
                        return self.xtjson.json_params_error('添加参数有数据错误项！')
                for hl in header_col:
                    keyl = hl.get('key')
                    value = hl.get('value') or ''
                    if not keyl and not value:
                        continue
                    if not hl.get('keyl') or not hl.get('field_type'):
                        return self.xtjson.json_params_error('header参数有未设置项！')
                    if len(keyl) > 100 or len(value) > 100:
                        return self.xtjson.json_params_error('header参数有数据错误项！')

                # 获取状态字段json路径，状态成功值，状态失败值，备注信息字段json路径
                for k in ['get_statu_field', 'success_value', 'fail_value', 'msg_field']:
                    _v = return_data.get(k) or ''
                    if not _v or not _v.strip():
                        return self.xtjson.json_params_error('处理响应信息部分有未设置项')
                ThreePartyAPiConfigTable.update_one({'uuid': self.data_uuid}, {'$set': {
                    'api_url': api_url,
                    'encrypt_type': encrypt_type,
                    'request_method': request_method,
                    'fields_col': fields_col,
                    'is_null_value_encrypt': is_null_value_encrypt or False,
                    'header_col': header_col, 'add_fields': add_fields,
                    'return_data': return_data
                }})
                self.add_SystemLog('修改API配置信息成功！')
                return self.xtjson.json_result()
        # if self.action == 'testAPi':
        #     if api_Data.get('api_type') == ThreepartyApiTypes.payment:
        #         _RES = three_party_payment(three_party_data, api_Data)
        #         return self.xtjson.json_result()
        #     return self.xtjson.json_params_error()

