import json, datetime, random, shortuuid, hashlib
from flask import views, request, abort
from common_utils import xtjson
from common_utils.utils_funcs import get_ip, is_valid_url
from constants import REQUEST_METHOD, CallbackState, PAY_STATUS, COUNTRYS, SF_CREATE_ORDER_STATU, ManualVerificationTypes
from models.mer_table import MerchantTable, WalletTypesTable, MchWalletTable
from models.pay_table import CollectionOrderTable, BankTable, TunnelTable, paymentOrderProcessTable
from common_utils.lqredis import SiteRedis
from modules.view_helpres.api_func import pay_control_func, create_order_func, get_payment_weight_random_tunnel, payout_control_func
from modules.view_helpres.view_func import collection_generate_unique_order_id, payout_generate_unique_order_id, payout_deduct, get_eror_func, check_is_zfsf
from models.third_party_table import ThreePartyTable, mchPayoutBankTable, ThreePartyPaymentConfigTable
from modules.proj_mod.third_party import PayModuleCls
from models.payout_table import payoutOrderTable, payoutOrderProcessTable, payountConfigTable, BatchDistributionTable, cumulativeWithdrawalAmountTable
from models.api_table import TestDataTable
from models.site_table import TelegramSendMessageTable, AtomKeyTable, ApiRequestLogTable, AtomCountTable
from site_exts import mc



def generate_sign(data, MERCHANT_SECRET):
    # 过滤掉 sign 字段，以及值为 None 或空字符串的字段
    filtered_items = {
        k: v for k, v in data.items()
        if k != "sign" and v not in [None, ""]
    }
    # 按 key 排序
    sorted_items = sorted(filtered_items.items())
    # 拼接字符串
    sign_str = '&'.join([f"{k}={v}" for k, v in sorted_items])
    sign_str += f"&key={MERCHANT_SECRET}"
    sign_value = hashlib.md5(sign_str.encode("utf-8")).hexdigest()
    return sign_value



class ApiBaseCls(views.MethodView):
    add_url_rules = [[]]
    api_name = ''

    def add_api_log(self, text='', log_data={}, code=200):
        _data = {}
        _data.update(log_data)
        _data['response_code'] = code
        _data['response_text'] = text
        _data['api_name'] = self.api_name
        ApiRequestLogTable.insert_one(_data)

    def check_host(self, mchId):
        mch_data = MerchantTable.find_one({'merchant_id': mchId}) or {}
        if not mch_data:
            return False
        _host = str(request.host)
        account = _host.split('.')[0]
        if mch_data.get('use_independent_domain') and account != str(mch_data['account']).lower():
            return False
        return mch_data


def record_api_fail(api_name: str, limit: int = 5, ttl: int = 60):
    """
    记录接口失败次数，如果 1 分钟内达到 limit 次，就返回 False 表示停止。
    :param api_name: 接口名称，用于生成 redis key
    :param limit: 允许的失败次数
    :param ttl: 统计周期（秒）
    """
    key = f"api_fail:{api_name}"

    # 当前失败数（Redis 自增）
    fail_count = mc.incr(key)

    # 第一次失败时设置过期时间
    if fail_count == 1:
        mc.expire(key, ttl)

    # 超过次数则触发停止
    return fail_count < limit, fail_count



# 代收创建订单API
class paymentApi(ApiBaseCls):
    add_url_rules = [['/<string:country>/pay/create', 'pay_api']]
    api_name = '代收创建订单API'

    def get(self, country):
        return '请使用POST请求！'

    def post(self, country):
        if country not in COUNTRYS.COUNTRY_DICT:
            return xtjson.json_params_error()

        log_dict = {
            "request_method": REQUEST_METHOD.POST,
            "url_path": str(request.url),
            'ip': str(get_ip()),
        }
        try:
            request_data = request.get_json()
        except Exception as e:
            log_dict['response_code'] = 400
            log_dict['response_text'] = '数据解析失败!'
            ApiRequestLogTable.insert_one(log_dict)
            return xtjson.json_params_error('数据解析失败！')
        log_dict['request_data'] = json.dumps(request_data)

        mchId = request_data.get('mchId') or ''
        mchOrderId = request_data.get('mchOrderId') or ''
        amount = request_data.get('amount') or ''
        payMethod = request_data.get('payMethod') or ''
        notifyUrl = request_data.get('notifyUrl') or ''
        backUrl = request_data.get('backUrl') or ''
        bankCode = request_data.get('bankCode') or ''
        sign = request_data.get('sign') or ''
        bt = ['mchId', 'mchOrderId', 'amount', 'payMethod', 'notifyUrl', 'sign']
        for btt in bt:
            _v = str(request_data.get(btt) or '')
            if not _v or not _v.strip():
                _text = f'{btt}: 不可为空！'
                self.add_api_log(text=_text, log_data=log_dict, code=400)
                return xtjson.json_params_error(_text)

        mchId = str(mchId or '').strip()
        _state, msg = is_valid_url(notifyUrl)
        if not _state:
            _text = 'notifyUrl：参数错误！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        if backUrl:
            _state, msg = is_valid_url(backUrl.strip())
            if not _state:
                _text = 'backUrl：参数错误！'
                self.add_api_log(text=_text, log_data=log_dict, code=400)
                return xtjson.json_params_error(_text)

        if bankCode and bankCode.strip() and not bankCode.strip().isalpha():
            _text = 'bankCode: 数据错误！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        if bankCode and (not bankCode.isalpha() or not bankCode.isupper()):
            _text = 'BANK_CODE：银行代码错误！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        merchant_data = self.check_host(mchId)
        if not merchant_data:
            _text = '请求数据异常！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)
        if not merchant_data.get('statu'):
            _text = '商户已停止使用！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)
        if merchant_data.get('merchant_id') != str(mchId):
            _text = 'mchId：数据错误03！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        if merchant_data.get('country') != country:
            _text = '数据访问错误！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        mtext = generate_sign(request_data, merchant_data.get('secret_key'))
        if mtext != sign:
            _text = '验证失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        cf_ip = get_ip() or ''
        ip_whitelist = merchant_data.get('ip_whitelist') or ''
        if not ip_whitelist:
            self.add_api_log(log_data=log_dict, code=406, text='异常IP！')
            return xtjson.json_params_error('异常IP！', code=406)

        ip_check = False
        for pp in cf_ip.split(','):
            if pp in ip_whitelist:
                ip_check = True
                break
        if not ip_check:
            self.add_api_log(log_data=log_dict, code=406, text='异常IP！')
            return xtjson.json_params_error('异常IP！', code=406)

        # 检测商户代收开启状态
        if not merchant_data.get('collect_money_switch'):
            _text = '业务暂不可用！'
            self.add_api_log(text=_text, log_data=log_dict, code=421)
            return xtjson.json_params_error(_text)

        # 检测商户订单号是否重复
        if CollectionOrderTable.find_one({'merchant_order_id': mchOrderId.strip()}):
            _text = 'mchOrderId：不可重复！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        try:
            _ck = SiteRedis.get(str(mchId) + str(mchOrderId))
            if _ck:
                _text = 'mchOrderId：不可重复！'
                self.add_api_log(text=_text, log_data=log_dict, code=400)
                return xtjson.json_params_error(_text)
            else:
                SiteRedis.set(str(mchId) + str(mchOrderId), 1, expire=60)
        except:
            _text = 'mchOrderId：数据错误！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        tunnel_data = TunnelTable.find_one({'country': country, 'code': payMethod})
        if not tunnel_data:
            _text = 'payMethod: 参数错误！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        try:
            amount = float(amount)
        except:
            _text = 'amount: 数据错误！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        state, result = pay_control_func(tunnel_data, merchant_data, amount, bank_code=bankCode)
        if not state:
            self.add_api_log(text=str(result), log_data=log_dict, code=400)
            return xtjson.json_params_error(result)

        # 收款处理通道
        paymentChannel_datas = result.get('paymentChannel_datas') or []
        merClassify_t_data = result.get('merClassify_t_data') or {} # 三方分类通道数据

        # 选取收款通道
        payment_channel_data = get_payment_weight_random_tunnel(paymentChannel_datas)
        if not payment_channel_data:
            _text='无可用收款方式006！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        sf_data = payment_channel_data.get('sf_data') or {}
        max_consecutive_failures = sf_data.get('max_consecutive_failures') or 0
        if max_consecutive_failures:
            try:
                max_consecutive_failures = int(max_consecutive_failures)
                if max_consecutive_failures < 10:
                    max_consecutive_failures = 10
            except:
                max_consecutive_failures = 0

        log_dict['three_party_uuid'] = payment_channel_data.get('three_party_uuid')
        rate = merClassify_t_data.get('trt_rate') or 0
        repay_amount = round(amount * rate, 2)

        order_id = collection_generate_unique_order_id()
        if not order_id:
            _text = '订单创建失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        _order_data = {
            'merchant_id': mchId,
            'merchant_order_id': mchOrderId,
            'order_id': order_id,
            'order_amount': amount,
            'repay_amount': repay_amount,
            'actual_amount': 0,
            'pay_statu': PAY_STATUS.notpay,
            'force_ispay': False,
            'country': country,

            'callback_type': '',
            'callback_statu': CallbackState.NOT_CALLEDBACK,
            'callback_url': notifyUrl,
            'back_url': backUrl or '',
            'bank_code': bankCode or '',
            'tunnel_uuid': tunnel_data.get('uuid'),
            'channel_callback_statu': False,

            'is_lose': False,
            'lose_dealwith_statu': False,
            'wallet_type_uuid': payment_channel_data.get('wallet_type_uuid'),
            'three_party_uuid': payment_channel_data.get('three_party_uuid'),
            'payment_channel_uuid': payment_channel_data.get('uuid'),
        }
        _state, _res = create_order_func(payment_channel_data, _order_data, tunnel_data)
        if not _state:
            text = '【代收下单失败】\n\n'
            text += f"商户Id: {mchId}\n"
            text += f"系统单号: {order_id}\n"
            text += f"商户订单号: {mchOrderId}\n"
            text += f"订单金额: {amount}\n"
            text += f"订单时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
            text += f"下单三方: {sf_data.get('name')}!\n"
            text += f"原因: {_res}!"

            if max_consecutive_failures:
                _stat111, _fail_count = record_api_fail(sf_data.get('uuid'), max_consecutive_failures)
                text += f'\n当前连续失败次数: {_fail_count}'
                if not _stat111:
                    ThreePartyTable.update_one({'uuid': sf_data.get('uuid')}, {'$set': {
                        'payment_statu': False,
                    }})
                    text += f'\n备注：1分钟内连续失败次数超过设定次数{max_consecutive_failures}，停用三方代收功能！'

            _ddl = {
                'text': text,
                'sned_state': False,
                'send_monitor_group': True,
            }
            TelegramSendMessageTable.insert_one(_ddl)
            self.add_api_log(text=_res, log_data=log_dict, code=400)
            return xtjson.json_params_error(_res)

        _order_data['order_time'] = datetime.datetime.now()
        if not bankCode:
            _order_data['bank_code'] = _res.get('bank_code') or ''

        payUrl = _res.get('payUrl')
        channel_order_id = _res.get('channel_order_id')
        _order_data['pay_url'] = payUrl
        _order_data['channel_order_id'] = channel_order_id
        CollectionOrderTable.insert_one(_order_data)
        paymentOrderProcessTable.insert_one({
            'order_id': order_id,
            'text': '订单创建成功！'
        })
        _result = {'payUrl': payUrl, 'systemOrderId': order_id}
        self.add_api_log(text=json.dumps(_result), log_data=log_dict)
        return xtjson.json_result(data=_result)


# 代收订单回调
class PayCallbackApiView(ApiBaseCls):
    add_url_rules = [['/pay/callback/<string:channelUid>', 'pay_callback_api']]
    api_name = '代收订单回调API'

    def callback_func(self, request_data, channelUid, log_dict):
        log_dict['request_data'] = json.dumps(request_data)
        channel_data = ThreePartyPaymentConfigTable.find_one({'uuid': channelUid})
        if not channel_data:
            _text = '渠道错误！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        sf_data = ThreePartyTable.find_one({'uuid': channel_data.get("three_party_uuid")})
        if not sf_data:
            _text = '渠道数据错误！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        _ip = get_ip()
        if _ip not in sf_data.get('callback_ip'):
            _text = 'IP异常！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error('IP异常！')

        pay_channel_cls = PayModuleCls.module_cls.get(sf_data.get('module_code'))
        if not pay_channel_cls:
            _text = '处理失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        _channel_d = {
            "mch_id": sf_data.get("mch_id", ""),
            "secret_key": sf_data.get("mch_secretkey", ""),
            "secret_key2": sf_data.get("mch_secretkey2", ""),
            "public_key": sf_data.get("public_key", ""),
        }
        _state, _res = pay_channel_cls(_channel_d).payment_callback(request_data)
        if not _state:
            self.add_api_log(text=_res, log_data=log_dict, code=400)
            return xtjson.json_params_error(_res)
        
        order_id = _res.get('order_id')
        statu = _res.get('statu')
        __msg = _res.get('msg')
        amount = float(_res.get('amount')) or 0
        order_data = CollectionOrderTable.find_one({'order_id': order_id, 'payment_channel_uuid': channel_data.get('uuid')})
        if not order_data:
            _text = '订单不存在！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        if order_data.get('channel_callback_statu'):
            _text = '订单已回调！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        if order_data.get('pay_statu') == PAY_STATUS.ispay:
            _text = '订单已支付！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        crr_time = datetime.datetime.now()
        _update_data = {
            'channel_callback_statu': True,
            'channel_callback_amount': amount,
            'channel_callback_time': crr_time,
        }
        if statu:
            _update_data['pay_statu'] = PAY_STATUS.ispay
            _update_data['pay_time'] = crr_time
            _update_data['actual_amount'] = amount
            paymentOrderProcessTable.insert_one({
                'order_id': order_id,
                'text': '三方回调，支付成功！'
            })
            if amount != order_data.get('order_amount'):
                _update_data['is_lose'] = True
                _update_data['lose_reason'] = "回调支付金额与订单金额不一致"
                paymentOrderProcessTable.insert_one({
                    'order_id': order_id,
                    'text': '回调支付金额与订单金额不一致！'
                })
                text = '【代收订单进入掉单】\n\n'
                text += f"商户Id: {order_data.get('merchant_id')}\n"
                text += f"订单号: {order_data.get('order_id')}\n"
                text += f"商户订单号: {order_data.get('merchant_order_id')}\n"
                text += f"订单金额: {order_data.get('order_amount')}\n"
                text += f"订单时间: {order_data.get('order_time').strftime('%m-%d %H:%M:%S')}\n"
                text += f"原因: 回调支付金额与订单金额不一致!"
                _ddl = {
                    'text': text,
                    'sned_state': False,
                    'send_mch_group': True,
                }
                TelegramSendMessageTable.insert_one(_ddl)
            elif order_data.get('order_time') + datetime.timedelta(minutes=25) < crr_time:
                _update_data['is_lose'] = True
                _update_data['lose_reason'] = "超时订单"
                _update_data['timeout_callback'] = True
                paymentOrderProcessTable.insert_one({
                    'order_id': order_id,
                    'text': '超时订单,进入掉单！'
                })
                text = '【代收订单进入掉单】\n\n'
                text += f"商户Id: {order_data.get('merchant_id')}\n"
                text += f"订单号: {order_data.get('order_id')}\n"
                text += f"商户订单号: {order_data.get('merchant_order_id')}\n"
                text += f"订单金额: {order_data.get('order_amount')}\n"
                text += f"订单时间: {order_data.get('order_time').strftime('%m-%d %H:%M:%S')}\n"
                text += f"原因: 超时订单!"
                _ddl = {
                    'text': text,
                    'sned_state': False,
                    'send_monitor_group': True,
                }
                TelegramSendMessageTable.insert_one(_ddl)
        else:
            _update_data['pay_statu'] = PAY_STATUS.pay_failed
            _update_data['error_msg'] = __msg or ''
        CollectionOrderTable.update_one({'_id': order_data.get('_id')}, {'$set': _update_data})
        return_data = _res.get('return_data')
        self.add_api_log(text=str(return_data), log_data=log_dict)
        return return_data

    def get(self, channelUid):
        log_dict = {
            "request_method": REQUEST_METHOD.POST,
            "url_path": str(request.url),
            'ip': str(get_ip()),
        }
        try:
            request_data = request.args.to_dict()
        except Exception as e:
            _text = '数据解析失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return _text, 400
        # print('callback request_data:', request_data)
        # print('get ip:', get_ip())
        # print('='*30)
        return self.callback_func(request_data, channelUid, log_dict)

    def post(self, channelUid):
        data_error = True
        log_dict = {
            "request_method": REQUEST_METHOD.POST,
            "url_path": str(request.url),
            'ip': str(get_ip()),
        }
        request_data = {}
        try:
            if request.content_type.startswith('application/json'):
                request_data = request.get_json()
            else:
                request_data = request.form.to_dict()
        except Exception as e:
            data_error = False
        if not request_data:
            data_error = False
        if not data_error:
            _text = '数据解析失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)
        # print('callback request_data:', request_data)
        # print('get ip:', get_ip())
        # print('='*30)
        return self.callback_func(request_data, channelUid, log_dict)


# 代收订单查询
class payOrderQuery(ApiBaseCls):
    '''
    代收订单查询接口
    '''
    add_url_rules = [['/<string:country>/pay/order/Query', 'pay_order_query']]

    def get(self, country):
        return abort(404)

    def post(self, country):
        log_dict = {
            "request_method": REQUEST_METHOD.POST,
            "url_path": str(request.path),
            'ip': str(get_ip()),
        }
        try:
            if request.content_type and 'multipart/form-data' in request.content_type:
                request_data = request.form.to_dict()
            else:
                request_data = request.get_json()
        except:
            log_dict['response_code'] = 400
            log_dict['response_text'] = '数据解析失败!'
            ApiRequestLogTable.insert_one(log_dict)
            return xtjson.json_params_error('数据解析失败！')
        log_dict['request_data'] = json.dumps(request_data)

        mchId = request_data.get('mchId') or ''
        orderId = request_data.get('orderId') or ''
        mchOrderId = request_data.get('mchOrderId') or ''
        is_bot = request_data.get('is_bot') or ''
        sign = request_data.get('sign') or ''
        if not mchId or not mchId.strip() or not sign or not sign.strip():
            _text = '数据参数错误！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        if not orderId and not mchOrderId:
            _text = '数据错误-1！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        merchant_data = self.check_host(mchId)
        if not merchant_data:
            _text = '请求数据异常！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)
        if merchant_data.get('merchant_id') != str(mchId):
            _text = 'mchId：数据错误03！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        mtext = generate_sign(request_data, merchant_data.get('secret_key'))
        if mtext != sign:
            _text = '验证失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        cf_ip = get_ip() or ''
        ip_whitelist = merchant_data.get('ip_whitelist') or ''
        ip_check = False
        for pp in cf_ip.split(','):
            if pp in ip_whitelist:
                ip_check = True
                break

        gd_ips = ['103.56.160.92', '13.213.30.91']
        for tp in gd_ips:
            if tp in cf_ip:
                ip_check = True
                break

        if not ip_check:
            self.add_api_log(log_data=log_dict, code=406, text='异常IP！')
            return xtjson.json_params_error('异常IP！', code=406)

        order_data = CollectionOrderTable.find_one({
            'merchant_id': mchId,
            'merchant_order_id': mchOrderId
        })
        if not order_data:
            order_data = CollectionOrderTable.find_one({
                'merchant_id': mchId,
                'order_id': orderId
            })
            if not order_data:
                _text = '订单查询失败！'
                self.add_api_log(text=_text, log_data=log_dict, code=400)
                return xtjson.json_params_error('订单查询失败！')

        createdAt = ''
        if order_data.get('order_time'):
            createdAt = order_data.get('order_time').strftime('%Y-%m-%d %H:%M:%S')
        paidAt = ''
        if order_data.get('pay_time'):
            paidAt = order_data.get('pay_time').strftime('%Y-%m-%d %H:%M:%S')

        if order_data.get('pay_statu') == PAY_STATUS.ispay:
            isPaid = 1
        else:
            isPaid = 0

        data = {
            'isPaid': isPaid,
            'isGotReceipt': '1' if order_data.get('callback_statu') == CallbackState.SUCCESS else '0',
            'amount': float(order_data.get('order_amount')),
            'payAmount': format(order_data.get('actual_amount') or 0),
            'costFee': format(order_data.get('repay_amount') or 0),
            'createdAt': createdAt,
            'paidAt': paidAt,
        }
        if is_bot:
            data['orderId'] = order_data.get('order_id')
            data['merchantOrderId'] = order_data.get('merchant_order_id')
        message = ''
        if order_data.get('is_lose'):
            message = order_data.get('lose_reason') or ''
        self.add_api_log(text='', log_data=log_dict)
        return xtjson.json_result(data=data, message=message)


# 代付创建订单API
class payoutApi(ApiBaseCls):
    add_url_rules = [['/<string:country>/payout/create', 'payoytApi']]

    def add_tg_msg(self, msg, merchant_id, merchant_order_id, order_amount):
        text = '【代付订单创建失败】\n\n'
        text += f"商户ID: {merchant_id}\n"
        text += f"商户订单号: {merchant_order_id}\n"
        text += f"订单金额: {order_amount}\n"
        text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
        text += f"原因: {msg}"
        _ddl = {
            'text': text,
            'sned_state': False,
            'send_monitor_group': True,
        }
        TelegramSendMessageTable.insert_one(_ddl)

    def get_repay_amount(self, amount, mpbt_data):
        mpbt_rate = mpbt_data.get('rate') or 0
        repay_amount = 0
        if mpbt_rate:
            repay_amount = round(amount * mpbt_rate, 2)

        interval_datas = mpbt_data.get('interval_datas') or []
        for data in interval_datas:
            start_amount = data.get('start_amount') or 0
            end_amount = data.get('end_amount') or 0
            _m_amount = data.get('amount') or 0
            if start_amount <= amount and end_amount >= amount:
                repay_amount += _m_amount
                break



        return repay_amount

    def add_request_log(self, request_data={}, request_method=REQUEST_METHOD.POST, response_code=200, response_text=''):
        log_dict = {
            "request_method": request_method,
            "request_data": json.dumps(request_data),
            "url_path": str(request.url),
            'ip': str(get_ip()),
            'response_code': response_code,
            'response_text': response_text,
        }
        ApiRequestLogTable.insert_one(log_dict)

    def split_randomly(self, total, max_value):
        _scf = max_value - 20000
        result = []
        while total > 0:
            # 随机选择一个不超过max_value且不超过剩余总数的数
            if total <= _scf:
                result.append(total)
                break
            num = random.randint(_scf, min(total, max_value))
            result.append(num)
            total -= num
        return result

    def post(self, country):
        try:
            if request.content_type and 'multipart/form-data' in request.content_type:
                request_data = request.form.to_dict()
            else:
                request_data = request.get_json()
        except Exception as e:
            self.add_request_log(response_code=401, response_text='数据解析错误!')
            return xtjson.json_params_error('数据解析错误！', code=401)

        mchId = str(request_data.get('mchId') or '')
        mchOrderId = request_data.get('mchOrderId') or ''
        amount = request_data.get('amount') or ''
        notifyUrl = request_data.get('notifyUrl') or ''
        bankCode = str(request_data.get('bankCode') or '').replace('\t', '').replace('\n', '').replace('\r', '')
        bankAccount = request_data.get('bankAccount') or ''
        bankOwner = str(request_data.get('bankOwner') or '').replace('\t','').replace('\n','').replace('\r','')
        walletType = request_data.get('walletType') or ''
        sign = request_data.get('sign') or ''
        bt = ['mchId', 'mchOrderId', 'amount', 'notifyUrl', 'bankCode', 'bankAccount', 'bankOwner', 'sign', 'walletType']
        for btt in bt:
            _v = str(request_data.get(btt) or '')
            if not _v or not _v.strip():
                self.add_request_log(request_data=request_data, response_code=402, response_text=f'{btt}: 不可为空！')
                return xtjson.json_params_error(f'{btt}: 不可为空！',code=402)

        if not walletType:
            self.add_request_log(request_data=request_data, response_code=403, response_text='walletType：参数错误！')
            return xtjson.json_params_error('walletType：参数错误！',code=403)

        _state, msg = is_valid_url(notifyUrl)
        if not _state:
            self.add_request_log(request_data=request_data, response_code=403, response_text='notifyUrl：参数错误！')
            return xtjson.json_params_error('notifyUrl：参数错误！',code=403)

        if not bankCode or not bankCode.strip():
            self.add_request_log(request_data=request_data, response_code=403, response_text='bankCode：参数错误！')
            return xtjson.json_params_error('bankCode: 参数错误！',code=403)

        merchant_data = self.check_host(mchId)
        if not merchant_data:
            _text = '请求数据异常！'
            self.add_request_log(request_data=request_data, response_code=403, response_text='请求数据异常!')
            return xtjson.json_params_error(_text)
        if merchant_data.get('merchant_id') != str(mchId):
            self.add_request_log(request_data=request_data, response_code=403, response_text='mchId：参数错误！')
            return xtjson.json_params_error('mchId：参数错误！', code=403)

        if merchant_data.get('country') != country:
            _text = '数据访问错误！'
            self.add_request_log(request_data=request_data, response_code=403, response_text='数据访问错误!')
            return xtjson.json_params_error(_text)

        mtext = generate_sign(request_data, merchant_data.get('secret_key'))
        if mtext != sign:
            self.add_tg_msg('签名验证失败！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=409, response_text='签名验证失败！')
            return xtjson.json_params_error('签名验证失败！', code=409)

        try:
            amount = float(amount)
        except:
            self.add_request_log(request_data=request_data, response_code=403, response_text='amount: 参数错误！')
            return xtjson.json_params_error('amount: 参数错误！',code=403)

        bank_data = BankTable.find_one({'code': bankCode.strip()})
        if not bank_data:
            self.add_tg_msg('bankCode：参数错误！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=403, response_text='bankCode：参数错误！')
            return xtjson.json_params_error('bankCode: 参数错误 11！',code=403)

        # 检测商户代付功能是否开启
        if not merchant_data.get('paybehalf_switch'):
            _text = '业务暂不可用！'
            self.add_tg_msg('业务暂不可用！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=421, response_text=_text)
            return xtjson.json_params_error(_text)

        if not merchant_data.get('statu'):
            _text = '商户已停止使用！'
            self.add_tg_msg('商户已停止使用！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=400, response_text=_text)
            return xtjson.json_params_error(_text)

        cf_ip = get_ip() or ''
        ip_whitelist = merchant_data.get('ip_whitelist') or ''
        if not ip_whitelist:
            text = '【代付下单IP异常提醒】\n\n'
            text += f"商户Id: {mchId}\n"
            text += f"商户订单号: {mchOrderId}\n"
            text += f"订单金额: {amount}\n"
            text += f"订单时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
            text += f"原因: 商户!"
            _ddl = {
                'text': text,
                'sned_state': False,
                'send_mch_group': True,
            }
            TelegramSendMessageTable.insert_one(_ddl)
            self.add_tg_msg('异常IP！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=406, response_text='异常IP！')
            return xtjson.json_params_error('异常IP！', code=406)

        ip_check = False
        for pp in cf_ip.split(','):
            if pp in ip_whitelist:
                ip_check = True
                break
        if not ip_check:
            self.add_tg_msg('异常IP！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=406, response_text='异常IP！')
            return xtjson.json_params_error('异常IP！', code=406)

        wt_data = WalletTypesTable.find_one({'code': walletType, 'country': country})
        if not wt_data:
            self.add_tg_msg('钱包编码错误！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=403, response_text='钱包编码错误！')
            return xtjson.json_params_error('钱包编码错误！', code=403)

        paybehalf_min_money = merchant_data.get('paybehalf_min_money') or 10
        paybehalf_max_money = merchant_data.get('paybehalf_max_money') or 300000000
        if amount < paybehalf_min_money:
            self.add_tg_msg('金额过小！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=410, response_text='金额过小！')
            return xtjson.json_params_error('金额过小！', code=410)
        if amount > paybehalf_max_money:
            self.add_tg_msg('金额过大！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=411, response_text='金额过大！')
            return xtjson.json_params_error('金额过大！', code=411)

        try:
            _k = str(mchId).strip() + '_' + mchOrderId.strip()
            AtomKeyTable.insert_one({'mkey': _k})
        except:
            self.add_tg_msg('mchOrderId：不可重复！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=403, response_text='mchOrderId:不可重复_1！')
            return xtjson.json_params_error('mchOrderId：不可重复！', code=403)

        if payoutOrderTable.find_one({'merchant_order_id': mchOrderId.strip()}):
            self.add_tg_msg('mchOrderId：不可重复！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=403, response_text='mchOrderId:不可重复！')
            return xtjson.json_params_error('mchOrderId：不可重复！', code=403)

        try:
            _ck = SiteRedis.get(str(mchId) + str(mchOrderId))
            if _ck:
                self.add_tg_msg('mchOrderId：不可重复！', mchId, mchOrderId, amount)
                self.add_request_log(request_data=request_data, response_code=403, response_text='mchOrderId:不可重复！')
                return xtjson.json_params_error('mchOrderId：不可重复！', code=403)
            else:
                SiteRedis.set(str(mchId) + str(mchOrderId), 1, expire=10)
        except:
            self.add_tg_msg('mchOrderId：不可重复！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=403, response_text='mchOrderId:数据错误！')
            return xtjson.json_params_error('mchOrderId：数据错误！', code=403)

        # 代付配置检测
        _payout_config_data = payountConfigTable.find_one({}) or {}
        payount_statu = _payout_config_data.get('payount_statu') or False
        vn_maintain_bankcodes = _payout_config_data.get('vn_maintain_bankcodes') or ''
        vn_maintain_bankcodes = vn_maintain_bankcodes.split(',')
        ph_maintain_bankcodes = _payout_config_data.get('ph_maintain_bankcodes') or ''
        ph_maintain_bankcodes = ph_maintain_bankcodes.split(',')
        if not payount_statu:
            self.add_tg_msg('当前业务维护中，暂不可用！', mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=407, response_text='当前业务维护中，暂不可用！')
            return xtjson.json_params_error('当前业务维护中，暂不可用！', code=407)
        if country == COUNTRYS.VN:
            if not _payout_config_data.get('vn_payount_statu'):
                self.add_tg_msg(f'{bankCode}：通道维护，暂不可用！', mchId, mchOrderId, amount)
                self.add_request_log(request_data=request_data, response_code=407, response_text=f'{bankCode}：通道维护，暂不可用！')
                return xtjson.json_params_error(f'{bankCode}：该银行维护中，暂不可用！', code=407)
            if bankCode in vn_maintain_bankcodes:
                self.add_tg_msg(f'{bankCode}：该银行维护中，暂不可用！', mchId, mchOrderId, amount)
                self.add_request_log(request_data=request_data, response_code=407, response_text=f'{bankCode}：该银行维护中，暂不可用1！')
                return xtjson.json_params_error(f'{bankCode}：该银行维护中，暂不可用！', code=407)
        if country == COUNTRYS.PH:
            if not _payout_config_data.get('ph_payount_statu'):
                self.add_tg_msg(f'{bankCode}：通道维护，暂不可用！', mchId, mchOrderId, amount)
                self.add_request_log(request_data=request_data, response_code=407, response_text=f'{bankCode}：通道维护，暂不可用！')
                return xtjson.json_params_error(f'{bankCode}：该银行维护中，暂不可用！06', code=407)
            if bankCode in ph_maintain_bankcodes:
                self.add_tg_msg(f'{bankCode}：该银行维护中，暂不可用！', mchId, mchOrderId, amount)
                self.add_request_log(request_data=request_data, response_code=407, response_text=f'{bankCode}：该银行维护中，暂不可用1！')
                return xtjson.json_params_error(f'{bankCode}：该银行维护中，暂不可用！07', code=407)

        # 代付通道检测
        _statu, _Res = payout_control_func(merchant_data, bankCode, amount)
        if not _statu:
            self.add_tg_msg(_Res, mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=413, response_text=_Res)
            return xtjson.json_params_error(_Res, code=413)

        sf_data = _Res.get('sf_data')
        payout_verification_amount = merchant_data.get('payout_verification_amount') or 0
        # 获取代付银行信息
        mpbt_data = mchPayoutBankTable.find_one({
            'merchant_uuid': merchant_data.get('uuid'),
            'bank_code': bankCode,
            'wallet_type_uuid': wt_data.get('uuid'),
        })
        wallet_type = mpbt_data.get('wallet_type') or ''

        # 获取手续费
        repay_amount = self.get_repay_amount(amount, mpbt_data)

        mw_data = MchWalletTable.find_one({'wallet_type_uuid': wt_data.get('uuid'), 'mch_uuid': merchant_data.get('uuid')})
        _t_balance_amount = mw_data.get('balance_amount') or 0
        if _t_balance_amount < (repay_amount+amount) or _t_balance_amount <= 0:
            self.add_tg_msg("商户钱包余额不足!", mchId, mchOrderId, amount)
            self.add_request_log(request_data=request_data, response_code=408, response_text='商户钱包余额不足！')
            return xtjson.json_params_error('商户钱包余额不足！', code=408)

        ouuid = shortuuid.uuid()
        order_id = payout_generate_unique_order_id()
        _order_data = {
            'uuid': ouuid,
            'merchant_id': mchId,
            'merchant_order_id': mchOrderId.strip(),
            'order_id': order_id,
            'order_amount': amount,
            'actual_amount': 0,
            'repay_amount': repay_amount,
            'order_time': datetime.datetime.now(),
            'pay_statu': PAY_STATUS.notpay,
            'callback_statu': CallbackState.NOT_CALLEDBACK,
            'callback_url': notifyUrl,
            'bank_memo': '',
            'payee_bank_code': bankCode or '',
            'payee_account': bankAccount or '',
            'payee_owner': bankOwner or '',

            'country': sf_data.get('country'),
            'three_party_create_order': False,

            'wallet_type': wallet_type,
            'is_test_order': True if merchant_data.get('is_test') else False,

            'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_progress,
            'sf_create_error_msg': '',
            'wallet_type_uuid': wt_data.get('uuid'),
        }
        if merchant_data.get('telegram_group_id') and payout_verification_amount and payout_verification_amount <= amount:
            _order_data['manual_verification_type'] = ManualVerificationTypes.Unverified

        if not merchant_data.get('is_test'):
            _order_data.update({
                'three_party_uuid': sf_data.get('uuid'),
            })

        payoutOrderTable.insert_one(_order_data)
        payoutOrderProcessTable.insert_one({
            'order_id': order_id, 'text': f'创建订单！代付三方：{sf_data.get("name")}'
        })
        payout_deduct(order_uuid=ouuid, merchant_data=merchant_data)
        self.add_request_log(request_data=request_data, response_code=200)
        return xtjson.json_result()


# 代付订单查询
class payoutQueryApi(ApiBaseCls):
    add_url_rules = [['/<string:country>/payout/Query/<string:reqType>', 'payoutQueryApi']]

    def add_request_log(self, request_data={}, request_method=REQUEST_METHOD.POST, response_code=200, response_text=''):
        log_dict = {
            "request_method": request_method,
            "request_data": json.dumps(request_data),
            "url_path": str(request.path),
            'ip': str(get_ip()),
            'response_code': response_code,
            'response_text': response_text,
        }
        ApiRequestLogTable.insert_one(log_dict)

    def post(self, country, reqType):
        try:
            request_data = request.get_json()
        except Exception as e:
            self.add_request_log(response_code=401, response_text='数据解析失败!')
            return xtjson.json_params_error('数据解析失败！', code=401)

        if reqType == 'bill':
            mchId = request_data.get('mchId') or ''
            orderId = request_data.get('orderId') or ''
            mchOrderId = request_data.get('mchOrderId') or ''
            is_bot = request_data.get('is_bot') or ''
            sign = request_data.get('sign') or ''

            if not mchId or not mchId.strip() or not sign or not sign.strip():
                self.add_request_log(request_data=request_data, response_code=402, response_text='缺少参数!')
                return xtjson.json_params_error('缺少参数！', code=402)

            if not orderId and not mchOrderId:
                self.add_request_log(request_data=request_data, response_code=402, response_text='缺少参数!')
                return xtjson.json_params_error('缺少参数！', code=402)

            merchant_data = self.check_host(mchId)
            if not merchant_data:
                _text = '请求数据异常！'
                self.add_request_log(request_data=request_data, response_code=403, response_text='请求数据异常!')
                return xtjson.json_params_error(_text)
            if merchant_data.get('merchant_id') != str(mchId):
                self.add_request_log(request_data=request_data, response_code=403, response_text='mchId：参数错误！')
                return xtjson.json_params_error('mchId：参数错误！', code=403)

            mtext = generate_sign(request_data, merchant_data.get('secret_key'))
            if mtext != sign:
                self.add_request_log(request_data=request_data, response_code=409, response_text='验证失败！')
                return xtjson.json_params_error('验证失败！', code=409)

            fff1 = {
                'merchant_id': mchId,
                '$or': [{'merchant_order_id': mchOrderId}, {'order_id': orderId}]
            }
            order_data = payoutOrderTable.find_one(fff1)
            if not order_data:
                self.add_request_log(request_data=request_data, response_code=405, response_text='无效订单!')
                return xtjson.json_params_error('无效订单！', code=405)

            if order_data.get('pay_statu') == PAY_STATUS.pay_reject:
                isPaid = 2
            elif order_data.get('pay_statu') == PAY_STATUS.ispay:
                isPaid = 1
            else:
                isPaid = 0

            testdata = {
                'isPaid': isPaid,
                'isGotReceipt': '1' if order_data.get('callback_statu') == CallbackState.SUCCESS else '0',
                'amount': float(order_data.get('order_amount') or 0),
                'costFee': float(order_data.get('repay_amount') or 0),
                'createdAt': order_data.get('order_time').strftime('%Y-%m-%d %H:%M:%S') or '',
                'paidAt': order_data.get('pay_time').strftime('%Y-%m-%d %H:%M:%S') if order_data.get('pay_time') else '',
            }
            if is_bot:
                testdata['orderId'] = order_data.get('order_id')
                testdata['merchantOrderId'] = order_data.get('merchant_order_id')
            message = ''
            self.add_request_log(request_data=request_data, response_code=200)
            return xtjson.json_result(data=testdata, message=message)


# 信息查询
class InfoQueryApi(ApiBaseCls):
    add_url_rules = [['/info/Query/<string:reqType>', 'InfoQueryApi']]

    def add_request_log(self, request_data={}, request_method=REQUEST_METHOD.POST, response_code=200, response_text=''):
        log_dict = {
            "request_method": request_method,
            "request_data": json.dumps(request_data),
            "url_path": str(request.path),
            'ip': str(get_ip()),
            'response_code': response_code,
            'response_text': response_text,
        }
        ApiRequestLogTable.insert_one(log_dict)

    def post(self, reqType):
        try:
            request_data = request.get_json()
        except Exception as e:
            self.add_request_log(response_code=401, response_text='数据解析失败!')
            return xtjson.json_params_error('数据解析失败！', code=401)

        if reqType == 'balance':
            mchId = request_data.get('mchId') or ''
            sign = request_data.get('sign') or ''
            if not mchId or not mchId.strip() or not sign or not sign.strip():
                self.add_request_log(request_data=request_data, response_code=402, response_text='缺少参数!')
                return xtjson.json_params_error('缺少参数！', code=402)

            merchant_data = self.check_host(mchId)
            if not merchant_data:
                _text = '请求数据异常！'
                self.add_request_log(request_data=request_data, response_code=403, response_text='请求数据异常!')
                return xtjson.json_params_error(_text)
            if merchant_data.get('merchant_id') != str(mchId):
                self.add_request_log(request_data=request_data, response_code=403, response_text='mchId：参数错误！')
                return xtjson.json_params_error('mchId：参数错误！', code=403)

            mtext = generate_sign(request_data, merchant_data.get('secret_key'))
            if mtext != sign:
                self.add_request_log(request_data=request_data, response_code=409, response_text='验证失败！')
                return xtjson.json_params_error('验证失败！', code=409)

            cf_ip = get_ip() or ''
            ip_whitelist = merchant_data.get('ip_whitelist') or ''
            ip_check = False
            for pp in cf_ip.split(','):
                if pp in ip_whitelist:
                    ip_check = True
                    break
            if '103.56.160.92' in cf_ip or '13.213.30.91' in cf_ip:
                ip_check = True
            if not ip_check:
                self.add_request_log(request_data=request_data, response_code=406, response_text='异常IP！')
                return xtjson.json_params_error('异常IP！', code=406)

            result_data = {
                'mchId': mchId
            }
            balance = 0
            mchw_datas = MchWalletTable.find_many({'mch_uuid': merchant_data.get('uuid')})
            for data in mchw_datas:
                wadata = WalletTypesTable.find_one({'uuid': data['wallet_type_uuid']})
                result_data[wadata.get('code')] = data.get('balance_amount') or 0
                balance += data.get('balance_amount') or 0
            result_data['balance'] = balance

            self.add_request_log(request_data=request_data, response_code=200)
            return xtjson.json_result(data=result_data)


# 代付订单回调
class payoutCallbackApiView(ApiBaseCls):
    add_url_rules = [['/payout/callback/<string:sflUid>', 'payout_callback_api']]
    api_name = '代付订单回调API'

    def get_request_data(self):
        if request.is_json:
            return request.get_json(silent=True) or {}

        # 表单（x-www-form-urlencoded + multipart）
        if request.mimetype in (
                'application/x-www-form-urlencoded',
                'multipart/form-data'
        ):
            data = request.form.to_dict()
            return data

        # 兜底（原始 body）
        return request.get_data(as_text=True)

    def callback_func(self, request_data, channelUid, log_dict):
        log_dict['request_data'] = json.dumps(request_data)
        sf_data = ThreePartyTable.find_one({'uuid': channelUid})
        if not sf_data:
            _text = '通道错误！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        _ip = get_ip()
        if _ip not in sf_data.get('callback_ip'):
            _text = 'IP异常！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error('IP异常！')
        set_rejection_information = sf_data.get('set_rejection_information') or ''

        pay_channel_cls = PayModuleCls.module_cls.get(sf_data.get('module_code'))
        if not pay_channel_cls:
            _text = '处理失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        _channel_d = {
            "mch_id": sf_data.get("mch_id", ""),
            "secret_key": sf_data.get("mch_secretkey", ""),
            "secret_key2": sf_data.get("mch_secretkey2", ""),
            "public_key": sf_data.get("public_key", ""),
        }
        _state, _res = pay_channel_cls(_channel_d).payout_callback(request_data)
        if not _state:
            self.add_api_log(text=_res, log_data=log_dict, code=400)
            return xtjson.json_params_error(_res)

        order_id = _res.get('order_id') or ''
        channel_order_id = _res.get('channel_order_id') or ''
        statu = _res.get('statu')
        amount = _res.get('amount') or 0
        msg = _res.get('msg') or ""
        order_data = payoutOrderTable.find_one({'order_id': order_id, 'three_party_uuid': sf_data.get('uuid')})
        if not order_data:
            _text = '订单不存在！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        if order_data.get('callback_statu') == CallbackState.SUCCESS:
            _text = '订单已回调！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        if order_data.get('pay_statu') == PAY_STATUS.ispay:
            _text = '订单已支付！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        crr_time = datetime.datetime.now()
        _update_data = {
            'channel_callback_statu': True,
            'channel_callback_time': crr_time,
        }
        if amount:
            _update_data['channel_callback_amount'] = amount
        if channel_order_id:
            _update_data['channel_order_id'] = channel_order_id
        if statu:
            mkey = f'{sf_data.get("uuid")}_{crr_time.strftime("%Y%m%d")}'
            _cdata = AtomCountTable.collection().find_one_and_update(
                {'mkey': mkey},
                {'$inc': {'number': 1}},
                upsert=True,
            )
            _update_data['pay_statu'] = PAY_STATUS.ispay
            _update_data['pay_time'] = crr_time
            if amount:
                _update_data['actual_amount'] = amount
                if int(amount) != int(order_data.get('order_amount')):
                    _update_data['pay_statu'] = PAY_STATUS.pay_failed
                    payoutOrderProcessTable.insert_one({
                        'order_id': order_id,
                        'text': f'三方支付失败，三方名称：{sf_data.get("name")}，备注：回调金额与订单金额不一致！'
                    })
                else:
                    payoutOrderProcessTable.insert_one({
                        'order_id': order_id,
                        'text': f'三方支付成功，三方名称：{sf_data.get("name")}'
                    })
        else:
            _update_data['pay_statu'] = PAY_STATUS.pay_failed
            _update_data['sf_create_error_msg'] = msg or ""
            payoutOrderProcessTable.insert_one({
                'order_id': order_id, 'text': f'三方回调支付失败，三方名称：{sf_data.get("name")}，备注："{msg or ""}"'
            })
            automatic_rejection_msg = get_eror_func(msg, set_rejection_information)
            if automatic_rejection_msg:
                _update_data['automatic_rejection'] = True
                _update_data['rejection_msg'] = automatic_rejection_msg
                text = '【代付支付失败自动驳回】\n\n'
                text += f"商户Id: {order_data.get('merchant_id')}\n"
                text += f"订单号: {order_id}\n"
                text += f"商户订单号: {order_data.get('merchant_order_id')}\n"
                text += f"订单金额: { amount }\n"
                text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                text += f"驳回原因: {automatic_rejection_msg or ''}"
                _ddl = {
                    'order_id': order_id,
                    'sned_state': False,
                    'text': text,
                    'send_mch_group': True,
                    'merchant_id': order_data.get('merchant_id'),
                }
                TelegramSendMessageTable.insert_one(_ddl)
            else:
                cs_statu = True
                if order_data.get('order_time') + datetime.timedelta(hours=20) < datetime.datetime.now():
                    cs_statu = False
                txmsg = True
                if check_is_zfsf(msg, set_rejection_information) and cs_statu:
                    bankCode = order_data.get('payee_bank_code')
                    merchant_data = MerchantTable.find_one({'merchant_id': order_data.get('merchant_id')}) or {}
                    _statu, _Res = payout_control_func(merchant_data, bankCode, amount, pcsf_uuid=order_data.get('three_party_uuid'), automatic_zf=True)
                    if _statu:
                        sf_data = _Res.get('sf_data')
                        payoutOrderProcessTable.insert_one({
                            'order_id': order_id,
                            'text': f'自动转其他三方支付，三方名称：{sf_data.get("name")}',
                        })
                        _update_data.update({
                            'three_party_uuid': sf_data.get('uuid'),
                            'pay_statu': PAY_STATUS.notpay,
                            'three_party_create_order': False,
                            'channel_callback_statu': False,
                            'is_test_order': False,
                            'callback_statu': CallbackState.NOT_CALLEDBACK,
                            'tp_create_order_statu': SF_CREATE_ORDER_STATU.create_progress,
                        })
                        txmsg = False
                    else:
                        payoutOrderProcessTable.insert_one({
                            'order_id': order_id,
                            'text': f'自动转其他三方支付，获取支付三方失败，备注："{_Res or ""}"',
                        })
                if txmsg:
                    text = '【代付三方回调支付失败】\n\n'
                    text += f"商户Id: {order_data.get('merchant_id')}\n"
                    text += f"订单号: {order_id}\n"
                    text += f"商户订单号: {order_data.get('merchant_order_id')}\n"
                    text += f"订单金额: {amount}\n"
                    text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                    text += f"失败原因: {msg or ''}"
                    _ddl = {
                        'order_id': order_id,
                        'sned_state': False,
                        'text': text,
                        'send_monitor_group': True,
                    }
                    TelegramSendMessageTable.insert_one(_ddl)

        payoutOrderTable.update_one({'_id': order_data.get('_id')}, {'$set': _update_data})
        return_data = _res.get('return_data')
        self.add_api_log(text=str(return_data), log_data=log_dict)
        return return_data

    def get(self, sflUid):
        log_dict = {
            "request_method": REQUEST_METHOD.POST,
            "url_path": str(request.url),
            'ip': str(get_ip()),
        }
        try:
            request_data = request.args.to_dict()
        except Exception as e:
            _text = '数据解析失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return _text, 400
        # print('callback request_data:', request_data)
        # print('get ip:', get_ip())
        # print('='*30)
        return self.callback_func(request_data, sflUid, log_dict)

    def post(self, sflUid):
        log_dict = {
            "request_method": REQUEST_METHOD.POST,
            "url_path": str(request.url),
            'ip': str(get_ip()),
        }
        try:
            request_data = self.get_request_data()
            if not request_data:
                _text = '数据解析失败！'
                self.add_api_log(text=_text, log_data=log_dict, code=400)
                return xtjson.json_params_error(_text)
        except Exception as e:
            _text = '数据解析失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)
        # print('callback request_data:', request_data)
        # print('get ip:', get_ip())
        # print('='*30)
        return self.callback_func(request_data, sflUid, log_dict)


# API测试
class TestIDNCallbackView(views.MethodView):
    add_url_rules = [['/IDN/callback/test', 'TestIDNCallbackView']]
    MCLS = TestDataTable

    def get(self):
        return xtjson.json_params_error()

    def post(self):
        request_data = {}
        try:
            if not request_data and request.form:
                for k, v in request.form.to_dict().items():
                    if isinstance(v, str):
                        request_data[k] = str(v).strip()
                    else:
                        request_data[k] = v or ''
            if not request_data and request.data:
                for k, v in json.loads(request.data.decode()).items():
                    if isinstance(v, str):
                        request_data[k] = str(v).strip()
                    else:
                        request_data[k] = v or ''
            if not request_data and request.json:
                for k, v in request.json.items():
                    if isinstance(v, str):
                        request_data[k] = str(v).strip()
                    else:
                        request_data[k] = v or ''
        except Exception as e:
            _text = '数据解析失败！'
            return xtjson.json_params_error(_text)

        _ip = get_ip()
        _dd = {
            'uuid': shortuuid.uuid(),
            'create_time': datetime.datetime.now(),
            'json_text': json.dumps(request_data),
            'ip': _ip,
        }
        TestDataTable.insert_one(_dd)
        return xtjson.json_result()


# 批量下发
class batchDistributionApiView(ApiBaseCls):
    add_url_rules = [['/payout/dd3/callback/<string:order_id>', 'batchDistributionApi']]
    api_name = '批量下发回调API'

    def get_request_data(self):
        if request.is_json:
            return request.get_json(silent=True) or {}

        # 表单（x-www-form-urlencoded + multipart）
        if request.mimetype in (
                'application/x-www-form-urlencoded',
                'multipart/form-data'
        ):
            data = request.form.to_dict()
            return data

        # 兜底（原始 body）
        return request.get_data(as_text=True)

    def callback_func(self, request_data, order_id, log_dict):
        log_dict['request_data'] = json.dumps(request_data)
        order_data = BatchDistributionTable.find_one({'order_id': order_id})
        if not order_data:
            _text = '订单不存在！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        sf_data = ThreePartyTable.find_one({'uuid': order_data.get('three_party_uuid')}) or {}
        _ip = get_ip()
        if _ip not in sf_data.get('callback_ip'):
            _text = 'IP异常！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error('IP异常！')

        pay_channel_cls = PayModuleCls.module_cls.get(sf_data.get('module_code'))
        if not pay_channel_cls:
            _text = '处理失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        _channel_d = {
            "mch_id": sf_data.get("mch_id", ""),
            "secret_key": sf_data.get("mch_secretkey", ""),
            "secret_key2": sf_data.get("mch_secretkey2", ""),
            "public_key": sf_data.get("public_key", ""),
        }
        _state, _res = pay_channel_cls(_channel_d).payout_callback(request_data)
        if not _state:
            self.add_api_log(text=_res, log_data=log_dict, code=400)
            return xtjson.json_params_error(_res)

        order_id = _res.get('order_id') or ''
        channel_order_id = _res.get('channel_order_id') or ''
        statu = _res.get('statu')
        amount = _res.get('amount') or 0
        msg = _res.get('msg') or ""
        order_data = BatchDistributionTable.find_one({'order_id': order_id, 'three_party_uuid': sf_data.get('uuid')})
        if not order_data:
            _text = '订单不存在！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        if order_data.get('channel_callback_statu'):
            _text = '订单已回调！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        if order_data.get('pay_statu') == PAY_STATUS.ispay:
            _text = '订单已支付！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)

        _update_data = {
            'channel_callback_statu': True,
            'channel_callback_time': datetime.datetime.now(),
        }
        if amount:
            _update_data['channel_callback_amount'] = amount
        if channel_order_id:
            _update_data['channel_order_id'] = channel_order_id

        if statu:
            _update_data['pay_statu'] = PAY_STATUS.ispay
            _update_data['pay_time'] = datetime.datetime.now()
            if amount:
                _update_data['actual_amount'] = amount
                if amount != order_data.get('order_amount'):
                    _update_data['pay_statu'] = PAY_STATUS.pay_failed
                    payoutOrderProcessTable.insert_one({
                        'order_id': order_id,
                        'text': f'三方支付失败，三方名称：{sf_data.get("name")}， 备注：回调金额与订单金额不一致！'
                    })
                else:
                    payoutOrderProcessTable.insert_one({
                        'order_id': order_id,
                        'text': f'三方支付成功，三方名称：{sf_data.get("name")}'
                    })
        else:
            _update_data['pay_statu'] = PAY_STATUS.pay_failed
            _update_data['payout_error_msg'] = msg or ""
            payoutOrderProcessTable.insert_one({
                'order_id': order_id, 'text': f'三方回调支付失败，三方名称：{sf_data.get("name")}，备注：{msg or ""}'
            })

        BatchDistributionTable.update_one({'_id': order_data.get('_id')}, {'$set': _update_data})
        if _update_data.get('pay_statu') == PAY_STATUS.ispay:
             cumulativeWithdrawalAmountTable.collection().find_one_and_update(
                {'payee_account': order_data.get('payee_account')},
                {'$inc': {'total_payout_amount': amount}},
                upsert=True,
            ) or {}

        return_data = _res.get('return_data')
        self.add_api_log(text=str(return_data), log_data=log_dict)
        return return_data

    def get(self, order_id):
        log_dict = {
            "request_method": REQUEST_METHOD.POST,
            "url_path": str(request.url),
            'ip': str(get_ip()),
        }
        try:
            request_data = request.args.to_dict()
        except Exception as e:
            _text = '数据解析失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return _text, 400
        # print('callback request_data:', request_data)
        # print('get ip:', get_ip())
        # print('='*30)
        return self.callback_func(request_data, order_id, log_dict)

    def post(self, order_id):
        log_dict = {
            "request_method": REQUEST_METHOD.POST,
            "url_path": str(request.url),
            'ip': str(get_ip()),
        }
        try:
            request_data = self.get_request_data()
            if not request_data:
                _text = '数据解析失败！'
                self.add_api_log(text=_text, log_data=log_dict, code=400)
                return xtjson.json_params_error(_text)
        except Exception as e:
            _text = '数据解析失败！'
            self.add_api_log(text=_text, log_data=log_dict, code=400)
            return xtjson.json_params_error(_text)
        # print('callback request_data:', request_data)
        # print('get ip:', get_ip())
        # print('='*30)
        return self.callback_func(request_data, order_id, log_dict)


