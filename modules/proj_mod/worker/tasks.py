import atexit, datetime, time
from apscheduler.schedulers.background import BackgroundScheduler
from models.cms_user import CmsUserTable
from models.third_party_table import ThreePartyTable, ChannelApiLogTable
from modules.proj_mod.third_party import PayModuleCls
from constants import ThreepartyApiTypes
from models.site_table import TelegramSendMessageTable, SiteConfigTable
from site_exts import mcr
from models.statistics_table import DataTotalCacheTable, FormTotalCacheTable
from models.mer_table import MerchantTable, MchWalletTable, WalletTypesTable
from modules.view_helpres.total_func import mch_data_total_func, threeparty_data_total_func, MerchantForm
from models.pay_table import CollectionOrderTable



# 禁用超过5天未登录的后台用户
def disable_inactive_merchants(app):
    with app.app_context():
        now = datetime.datetime.now()
        cutoff = now - datetime.timedelta(days=5)
        inactive_merchants = CmsUserTable.find_many({'statu': True})
        for m in inactive_merchants:
            if not m.get('current_login_time') or m.get('current_login_time') < cutoff:
                note = f'超过五天未登录，自动停用，时间：{datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}'
                CmsUserTable.update_one({'_id': m.get('_id')}, {'$set': {'statu': False, 'note': note}})


# 刷新三方余额
def refresh_sf_balance(app):
    with app.app_context():
        sf_datas = ThreePartyTable.find_many({})
        for data in sf_datas:
            if not data.get('payout_statu') and not data.get('payment_statu'):
                continue

            pay_channel_cls = PayModuleCls.module_cls.get(data.get('module_code'))
            if not pay_channel_cls:
                continue

            _channel_d = {
                "mch_id": data.get("mch_id", ""),
                "secret_key": data.get("mch_secretkey", ""),
                "secret_key2": data.get("mch_secretkey2", ""),
                "country": data.get("country", ""),
                "mch_account": data.get("mch_account", ""),
            }
            try:
                _res = pay_channel_cls(_channel_d, {}).get_balance()
                if not _res.get('status'):
                    continue
            except:
                continue

            # 添加通道日志
            log_dict = _res.get('log_dict') or {}
            log_dict.update({"three_party_uuid": data.get('uuid') })
            log_dict.update({"api_type": ThreepartyApiTypes.get_balance})
            ChannelApiLogTable.insert_one(log_dict)

            balance = _res.get('balance')
            min_limit_balance_amount = data.get('min_limit_balance_amount') or 0
            max_limit_balance_amount = data.get('max_limit_balance_amount') or 0

            kkk1 = f'{data.get("uuid")}_zd'
            kkk2 = f'{data.get("uuid")}_zg'
            vvv1 = mcr.get(kkk1)
            vvv2 = mcr.get(kkk2)

            if balance < min_limit_balance_amount and not vvv1:
                text = '【三方余额最低限制提醒】\n\n'
                text += f"三方名称: {data.get('name')}\n"
                text += f"当前余额: {'{:,.2f}'.format(balance)}\n"
                _ddl = {
                    'text': text,
                    'sned_state': False,
                    'send_monitor_group': True,
                }
                TelegramSendMessageTable.insert_one(_ddl)
                mcr.set(kkk1, 1, 300)
            if balance > max_limit_balance_amount and not vvv2:
                text = '【三方余额最高限制提醒】\n\n'
                text += f"三方名称: {data.get('name')}\n"
                text += f"当前余额: {'{:,.2f}'.format(balance)}\n"
                _ddl = {
                    'text': text,
                    'sned_state': False,
                    'send_monitor_group': True,
                }
                TelegramSendMessageTable.insert_one(_ddl)
                mcr.set(kkk2, 1, 300)

            ThreePartyTable.update_one({'_id': data['_id']}, {'$set': {
                'balance_amount': _res.get('balance')
            }})
        time.sleep(1)


# 商户统计和三方统计缓存昨天的
def data_total_cache(app):
    with app.app_context():
        # 商户数据统计缓存
        crr_now = datetime.datetime.now()
        if crr_now.hour < 1:
            time.sleep(60)
            return
        now = crr_now - datetime.timedelta(days=1)
        crr_datte = now.strftime('%Y-%m-%d')
        _today = now.date()
        start_time = datetime.datetime.combine(_today, datetime.datetime.min.time())
        end_time = datetime.datetime.combine(_today, datetime.datetime.max.time())

        _mdatas = []
        mdatas = MerchantTable.find_many({})
        for mdata in mdatas:
            cache_data = DataTotalCacheTable.find_one({
                'merchant_uuid': mdata.get('uuid'),
                'date': crr_datte,
            })
            if cache_data:
                continue
            _mdatas.append(mdata)

        if _mdatas:
            result_data = mch_data_total_func(_mdatas, start_time, end_time)
            for data in result_data:
                cache_data = DataTotalCacheTable.find_one({
                    'merchant_uuid': data.get('merchant_uuid'),
                    'date': crr_datte,
                })
                if cache_data:
                    continue
                DataTotalCacheTable.insert_one({
                    'merchant_uuid': data.get('merchant_uuid'),
                    'date': crr_datte,
                    'data': data
                })
            print('ssuccess 111!')

        sf_datas = []
        sf_datas1 = ThreePartyTable.find_many({})
        for sf_data in sf_datas1:
            cache_data = DataTotalCacheTable.find_one({
                'sf_uuid': sf_data.get('uuid'),
                'date': crr_datte,
            })
            if cache_data:
                continue
            sf_datas.append(sf_data)
        if sf_datas:
            result_data = threeparty_data_total_func(sf_datas, start_time, end_time)
            for data in result_data:
                cache_data = DataTotalCacheTable.find_one({
                    'sf_uuid': data.get('sf_uuid'),
                    'date': crr_datte,
                })
                if cache_data:
                    continue
                DataTotalCacheTable.insert_one({
                    'sf_uuid': data.get('sf_uuid'),
                    'date': crr_datte,
                    'data': data
                })
            print('ssuccess 222!')

        # 商户报表统计昨天
        _mdatas2 = []
        mdatas2 = MerchantTable.find_many({})
        for mdata in mdatas2:
            cache_data = FormTotalCacheTable.find_one({
                'merchant_uuid': mdata.get('uuid'),
                'date': crr_datte,
            })
            if cache_data:
                continue
            _mdatas2.append(mdata)

        if _mdatas2:
            MerchantForm.merchantForm_func(_mdatas2, start_time, end_time)

        time.sleep(60)


# 监控三方3分钟有订单但是无回调的情况
def jk_sf_3m_not_callback(app):
    with app.app_context():
        sf_datas = ThreePartyTable.find_many({})
        if not sf_datas:
            return

        crr_time = datetime.datetime.now()
        start_time = crr_time - datetime.timedelta(minutes=3)
        for sf_data in sf_datas:
            order_cc = CollectionOrderTable.count({
                'order_time': {'$gte': start_time, '$lte': crr_time},
                'three_party_uuid': sf_data.get('uuid'),
            })
            if not order_cc:
                continue

            kkk2 = f'{sf_data.get("uuid")}_3wht'
            vvv1 = mcr.get(kkk2)

            order_ht_cc = CollectionOrderTable.count({
                'order_time': {'$gte': start_time, '$lte': crr_time},
                'three_party_uuid': sf_data.get('uuid'),
                'channel_callback_statu': True,
            })
            if not order_ht_cc and not vvv1:
                text = '【三方3分钟内有订单无回调提醒】\n\n'
                text += f"三方名称: {sf_data.get('name')}\n"
                text += f"时间: {datetime.datetime.now().strftime('%m-%d %H:%M:%S')}\n"
                if sf_data.get('sf_not_callback_close') and sf_data.get('payment_statu'):
                    text += f'备注：停用三方代收功能！'
                    ThreePartyTable.update_one({'uuid': sf_data.get('uuid')}, {'$set': {
                        'payment_statu': False,
                    }})
                _ddl = {
                    'text': text,
                    'sned_state': False,
                    'send_monitor_group': True,
                }
                TelegramSendMessageTable.insert_one(_ddl)
                mcr.set(kkk2, 1, 60)


# 持续监控数据
def jk_data_3m(app):
    with app.app_context():
        mdatas = MerchantTable.find_many({})
        if mdatas:
            for mdata in mdatas:
                try:
                    balance_reminder = int(mdata.get('balance_reminder') or 100000)
                except Exception as e:
                    balance_reminder = 100000
                wwdatas = MchWalletTable.find_many({'mch_uuid': mdata.get('uuid')}) or []
                balance = 0
                for wdata in wwdatas:
                    balance += wdata.get('balance_amount') or 0

                key11 = f'mch_balance_reminder_tz_{mdata.get("mch_uuid")}'
                vvv11 = mcr.get(key11)
                if balance_reminder >= balance and not vvv11:
                    text = '⚠️ 代付余额不足提醒 ⚠️\n'
                    text += f"商户ID: {mdata.get('merchant_id')}\n"
                    text += f"商户账户: {mdata.get('account')}\n"
                    text += f"当前余额: {balance}\n"
                    text += f"预警阈值: {balance_reminder}\n"
                    _ddl = {
                        'sned_state': False,
                        'text': text,
                        'send_mch_group': True,
                        'merchant_id': mdata.get('merchant_id'),
                    }
                    TelegramSendMessageTable.insert_one(_ddl)
                    mcr.set(key11, 1, 300)


def init_scheduler(app):
    """初始化定时任务"""
    scheduler = BackgroundScheduler(timezone="Asia/Shanghai")
    # 每天凌晨1点执行一次
    scheduler.add_job(func=lambda: disable_inactive_merchants(app), trigger='cron', hour=1, minute=0)
    # 5分钟执行一次
    scheduler.add_job(
        func=lambda: data_total_cache(app),
        trigger='interval',
        minutes=10,
        max_instances = 1,  # 不允许任务重叠
        coalesce = True  # 如果错过执行，则只执行一次
    )
    scheduler.add_job(
        func=lambda: jk_sf_3m_not_callback(app),
        trigger='interval',
        minutes=1,
        max_instances = 1,  # 不允许任务重叠
        coalesce = True  # 如果错过执行，则只执行一次
    )
    scheduler.add_job(
        func=lambda: jk_data_3m(app),
        trigger='interval',
        minutes=1,
        max_instances = 1,  # 不允许任务重叠
        coalesce = True  # 如果错过执行，则只执行一次
    )
    scheduler.add_job(
        func=lambda: refresh_sf_balance(app),
        trigger='interval',
        minutes=1,
        max_instances = 1,  # 不允许任务重叠
        coalesce = True  # 如果错过执行，则只执行一次
    )
    scheduler.start()

    # 关闭时自动停止调度器
    atexit.register(lambda: scheduler.shutdown())

