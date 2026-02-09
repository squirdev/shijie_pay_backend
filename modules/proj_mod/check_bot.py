import sys
sys.path.append('/www/shijiepay_BE')
import logging, datetime, aiohttp, asyncio, hashlib, redis, time, json
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ChatMemberHandler,
    ContextTypes,
    filters,
    CallbackQueryHandler, CallbackContext
)
from pymongo import MongoClient
from redis import StrictRedis
from urllib.parse import quote_plus
from transform_screenshot.transform_screenshot import generate_image


mc = StrictRedis(host='127.0.0.1', port=6379)
# token = '8568785375:AAEaQUS39Os8FN0TRcQyAJxewGAHB-Tldrg'
token = '8599549445:AAHNTjmFb5v7nk22kAK3QP5I07X8Pj7GD4o'
DB_INFO = {
    # 项目名称
    "PROJECT_NAME": "proj_pay4",
    # 数据库名称
    "MONGODB_DB": "proj_pay4",
    # 数据库用户名
    "MONGODB_USERNAME": "proj_pay4",
    # 数据库密码
    "MONGODB_PASSWORD": "proj_pay4_@#$gewrg",
    # 数据库地址
    "MONGODB_HSOT": "0.0.0.0",
    # 数据库端口
    "MONGODB_PORT": 27017,
    # 项目验证秘钥
    "SECRET_KEY": "",
    # 项目域名
    "MAIN_DOMAIN": "shijiepay.vip",
    # API域名
    "API_MAIN_DOMAIN": "api.shijiepay.vip",
    # 项目其他配置
    "PROJ_OTHER_CONFIG": {
        "GOOGLR_LABLE_MCH": "pay4mch",
        "GOOGLR_LABLE_MGR": "pay4mgr",
    }
}


class dbModbel():
    def __init__(self, col_name, create_index=False, unique=False):
        self.col_name = col_name
        self.create_index = create_index
        self.unique = unique


# 数据库处理
class DatabaseManager:

    def __init__(self):
        uri_template = 'mongodb://%s:%s@dds-gs55f65cec60e0842646-pub.mongodb.singapore.rds.aliyuncs.com:3717,dds-gs55f65cec60e0841357-pub.mongodb.singapore.rds.aliyuncs.com:3717/proj_pay4?replicaSet=mgset-311610225'
        username = 'project_pay4'
        password = quote_plus('project_pay4@9889895646556')  # 正确编码特殊字符
        self.client = MongoClient(
            uri_template % (username, password),
            connectTimeoutMS=20000,
            socketTimeoutMS=55000,
            maxPoolSize=300, # 增大连接池
            connect=True,
            retryWrites=True,
        )
        self.db = self.client[DB_INFO.get('MONGODB_DB')]

        self.merchant_table = self.db['merchant_table']
        self.wallet_types_table = self.db['wallet_types_table']
        self.mch_wallet_table = self.db['mch_wallet_table']
        self.telegram_send_message_table = self.db['telegram_send_message_table']
        self.payout_order_table = self.db['payout_order_table']
        self.collection_order_table = self.db['collection_order_table']
        self.tunnel_table = self.db['tunnel_table']
        self.groups_table = self.db['groups_table']
        self.cache_data_table = self.db['cache_data_table']
        # self.server_log_table = self.db[ServerLogTable.__tablename__]
        # self.reminder_message_table = self.db[ReminderMessageTable.__tablename__]
        # self.jk_url_table = self.db[JkUrlTables.__tablename__]

    # 判断是否创建了索引
    def check_index(self, colObj, field_name):
        has_index = False
        for index in colObj.list_indexes():
            for key in index['key']:
                if key == field_name:
                    has_index = True
                    break
            if has_index:
                break
        return has_index


class messageTypes:
    group = 'group'  # 群组
    private = 'private'  # 个人


class languageTypes:
    CH = 'ch'
    EN = 'en'
    VI = 'vi'
    name_all = (CH, VI, EN) # 中文 越南语 英文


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


class PAY_STATUS:
    ispay = 'ispay'
    notpay = 'notpay'
    pay_timeout = 'pay_timeout'
    pay_failed = 'pay_failed'
    pay_reject = 'pay_reject'
    paying = 'paying'
    name_arr = (ispay, notpay, pay_timeout, pay_failed, pay_reject, paying)
    name_dict = {
        ispay: {
            languageTypes.CH: '已支付',
            languageTypes.EN: 'Paid',
            languageTypes.VI: 'Trả',
        },
        notpay: {
            languageTypes.CH: '未支付',
            languageTypes.EN: 'Unpaid',
            languageTypes.VI: 'Chưa thanh toán',
        },
        pay_timeout: {
            languageTypes.CH: '支付超时',
            languageTypes.EN: 'Payment timeout',
            languageTypes.VI: 'Hết thời gian thanh toán',
        },
        pay_failed: {
            languageTypes.CH: '支付失败',
            languageTypes.EN: 'Payment failed',
            languageTypes.VI: 'Thanh toán không thành công',
        },
        pay_reject: {
            languageTypes.CH: '驳回支付',
            languageTypes.EN: 'Rejection of payment',
            languageTypes.VI: 'Từ chối thanh toán',
        },
        paying: {
            languageTypes.CH: '支付中',
            languageTypes.EN: 'Payment in progress',
            languageTypes.VI: 'Đang thanh toán',
        },
    }


class CallbackState:
    '''
    回调状态
    '''
    SUCCESS = 'success'
    FAILED = 'failed'
    NOT_CALLEDBACK = 'not_calledback'
    name_arr = (SUCCESS, FAILED, NOT_CALLEDBACK)
    name_dict = {
        SUCCESS: '成功',
        FAILED: '失败',
        NOT_CALLEDBACK: '未回调',
    }
    SUCCESS_TEXT = {
        languageTypes.CH: '回调成功',
        languageTypes.EN: 'success',
        languageTypes.VI: 'thành công',
    }
    FAILED_TEXT = {
        languageTypes.CH: '回调失败',
        languageTypes.EN: 'fail',
        languageTypes.VI: 'thất bại',
    }
    NOT_CALLEDBACK_TEXT = {
        languageTypes.CH: '未回调',
        languageTypes.EN: 'No callback',
        languageTypes.VI: 'Không gọi lại',
    }


def format_money(data):
    try:
        if not data:
            return 0
        return f"{data:,.2f}"
    except:
        return data


TEST_GROUP_ID = -1003468379494
manage_group_id = -1003468379494


async def fetch_data(url: str, json_data: dict) -> dict:
    # async with aiohttp.ClientSession() as session:
    #     async with session.get(url) as response:
    #         return await response.text()
    # 发送 POST 请求
    timeout = aiohttp.ClientTimeout(total=15)  # 设置总超时时间为10秒
    headers = {'Content-Type': 'application/json'}
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        try:
            async with session.post(url, json=json_data) as response:
                if response.status == 200:
                    response_json = await response.json()
                    return response_json
        except:
            pass
    return {}


# 定义启动命令的处理函数
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message.chat.type == messageTypes.private:
        await update.message.reply_text("I'm a bot, please talk to me!")
        return
    else:
        id = update.message.chat.id
        name = update.message.chat.title
    await update.message.reply_text("I'm a bot, please talk to me!")


# 定义启动命令的处理函数
async def help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = f'''【🤖 机器人指令说明】

🟢 基础指令
/start     初始化机器人
/help      查看帮助信息
/get_id    查看群信息
/unlockkey <商户账户>    商户申请解锁密钥

🟠 查询功能
/bal                查看账户余额
/out <订单号>     查询代付订单信息
/pay <订单号>     查询代收订单信息
/pop <订单号>     查询代付支付凭证

⚙ 设置命令
/setlang <语言>    设置语言(ch、en、vi)

'''
    await update.message.reply_text(text)


# 获取群信息
async def group_info(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if update.message.chat.type == messageTypes.private:
        await update.message.reply_text("I'm a bot, please talk to me!")
        return
    group_id = update.message.chat.id
    group_name = update.message.chat.title
    text = f'''群id：{group_id}
群名称：{group_name}'''
    await update.message.reply_text(text)


# 获取余额命令的处理函数
async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if messageTypes.group not in update.message.chat.type:
        return
    group_id = update.message.chat.id
    mch_datas = db_mongo.merchant_table.find({'$or':[{'telegram_balance_group_id': str(group_id)}, {'telegram_group_id': str(group_id)}]})
    if not mch_datas:
        await update.message.reply_text(f"商户信息不存在！")
        return
    total_account = 0
    _text = '【商户余额】\n'
    for mch_data in mch_datas:
        _text += f'商户账户：{mch_data.get("account")}\n'
        mch_w_datas = db_mongo.mch_wallet_table.find({'mch_uuid': mch_data['uuid']})
        for mch_w in mch_w_datas:
            wdata = db_mongo.wallet_types_table.find_one({'uuid': mch_w['wallet_type_uuid']}) or {}
            _text += f'''{wdata.get("name")}：{format_money(mch_w.get("balance_amount"))}\n'''
            total_account += mch_w.get("balance_amount") or 0
        _text += f'{"="*15}\n'
    _text = _text.strip('\n').strip("="*15)
    _text += f'\n总计余额：{format_money(total_account)}'
    await update.message.reply_text(_text, parse_mode="Markdown")
    return


# 查询代收订单的处理函数
async def payment(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if messageTypes.group not in update.message.chat.type:
        return
    group_id = update.message.chat.id
    try:
        command = update.message.text.split()[0]  # 获取命令
        orderId = update.message.text.split()[1]  # 获取订单号
    except:
        return
    if not orderId:
        return

    group_data = db_mongo.groups_table.find_one({'group_id': str(group_id)}) or {}
    language_code = group_data.get('language') or languageTypes.CH

    order_data =  db_mongo.collection_order_table.find_one({'$or':[
        {'order_id': orderId},
        {'merchant_order_id': orderId},
    ]}) or {}
    if not order_data:
        await update.message.reply_text('订单不存在！')
        return
    mch_data = db_mongo.merchant_table.find_one({'merchant_id': order_data.get('merchant_id')}) or {}
    if not mch_data:
        await update.message.reply_text('订单数据错误！')
        return

    telegram_group_id = mch_data.get('telegram_group_id') or ''
    if str(group_id) not in telegram_group_id:
        await update.message.reply_text('当前订单商户未授权查询功能，请联系客服授权后查询！')
        return

    if order_data.get('pay_statu') == PAY_STATUS.ispay:
        pay_text = PAY_STATUS.name_dict.get(PAY_STATUS.ispay).get(language_code)
    elif order_data.get('pay_statu') in [PAY_STATUS.pay_reject, PAY_STATUS.pay_failed]:
        pay_text = PAY_STATUS.name_dict.get(order_data.get('pay_statu')).get(language_code)
    else:
        pay_text = PAY_STATUS.name_dict.get(PAY_STATUS.notpay).get(language_code)
    if order_data.get('callback_statu') == CallbackState.SUCCESS:
        callback_text = CallbackState.SUCCESS_TEXT.get(language_code)
    elif order_data.get('pay_statu') == CallbackState.FAILED:
        callback_text = CallbackState.FAILED_TEXT.get(language_code)
    else:
        callback_text = CallbackState.NOT_CALLEDBACK_TEXT.get(language_code)

    if language_code == languageTypes.EN:
        text = f'''
System Orders: {order_data.get('order_id')}
Merchant order number: {order_data.get('merchant_order_id')}
Order amount: {format_money(order_data.get('order_amount'))}
Payment amount: {format_money(order_data.get('actual_amount'))}
state: {pay_text}, {callback_text}
Order time: {order_data.get('order_time').strftime("%m-%d %H:%M:%S")}'''
    elif language_code == languageTypes.VI:
        text = f'''
Lệnh hệ thống: {order_data.get('order_id')}
Số đơn hàng của người bán: {order_data.get('merchant_order_id')}
Số lượng đặt hàng: {format_money(order_data.get('order_amount'))}
Số tiền thanh toán: {format_money(order_data.get('actual_amount'))}
tình trạng: {pay_text}, {callback_text}
Thời gian đặt hàng: {order_data.get('order_time').strftime("%m-%d %H:%M:%S")}'''
    else:
        text = f'''
系统订单: {order_data.get('order_id')}
商户订单号: {order_data.get('merchant_order_id')}
订单金额: {format_money(order_data.get('order_amount'))}
支付金额: {format_money(order_data.get('actual_amount'))}
状态: {pay_text}, {callback_text}
订单时间: {order_data.get('order_time').strftime("%m-%d %H:%M:%S")}'''
    await update.message.reply_text(text)
    return


# 查询代付订单的处理函数
async def payout(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if messageTypes.group not in update.message.chat.type:
        return
    group_id = update.message.chat.id
    try:
        command = update.message.text.split()[0]  # 获取命令
        orderId = update.message.text.split()[1]  # 获取订单号
    except:
        return
    if not orderId:
        return
    order_data =  db_mongo.payout_order_table.find_one({'$or': [
        {'order_id': orderId},
        {'merchant_order_id': orderId},
    ]}) or {}
    if not order_data:
        await update.message.reply_text('订单不存在！')
        return
    mch_data = db_mongo.merchant_table.find_one({'merchant_id': order_data.get('merchant_id')}) or {}
    if not mch_data:
        await update.message.reply_text('订单数据错误！')
        return

    group_data = db_mongo.groups_table.find_one({'group_id': str(group_id)}) or {}
    language_code = group_data.get('language') or languageTypes.CH

    telegram_group_id = mch_data.get('telegram_group_id') or ''
    if str(group_id) not in telegram_group_id and str(group_id) not in str(TEST_GROUP_ID):
        await update.message.reply_text('当前订单商户未授权查询功能，请联系客服授权后查询！')
        return

    if order_data.get('pay_statu') == PAY_STATUS.ispay:
        pay_text = PAY_STATUS.name_dict.get(PAY_STATUS.ispay).get(language_code)
    elif order_data.get('pay_statu') in [PAY_STATUS.pay_reject, PAY_STATUS.pay_failed]:
        if order_data.get('callback_statu') == CallbackState.NOT_CALLEDBACK:
            pay_text = PAY_STATUS.name_dict.get(PAY_STATUS.paying).get(language_code)
        else:
            pay_text = PAY_STATUS.name_dict.get(order_data.get('pay_statu')).get(language_code)
    else:
        pay_text = PAY_STATUS.name_dict.get(PAY_STATUS.notpay).get(language_code)

    if order_data.get('callback_statu') == CallbackState.SUCCESS:
        callback_text = CallbackState.SUCCESS_TEXT.get(language_code)
    elif order_data.get('pay_statu') == CallbackState.FAILED:
        callback_text = CallbackState.FAILED_TEXT.get(language_code)
    else:
        callback_text = CallbackState.NOT_CALLEDBACK_TEXT.get(language_code)

    if language_code == languageTypes.EN:
        text = f'''
System Orders: {order_data.get('order_id')}
Merchant order number: {order_data.get('merchant_order_id')}
Order amount: {format_money(order_data.get("order_amount") or 0)}
Order time: {order_data.get('order_time').strftime("%m-%d %H:%M:%S")}
state: {pay_text}, {callback_text}
Remark: {order_data.get("rejection_msg") or ""}'''
    elif language_code == languageTypes.VI:
        text = f'''
Lệnh hệ thống: {order_data.get('order_id')}
Số đơn hàng của người bán: {order_data.get('merchant_order_id')}
Số lượng đặt hàng: {format_money(order_data.get("order_amount") or 0)}
Thời gian đặt hàng: {order_data.get('order_time').strftime("%m-%d %H:%M:%S")}
tình trạng: {pay_text}, {callback_text}
Nhận xét: {order_data.get("rejection_msg") or ""}'''
    else:
        text = f'''
系统订单: {order_data.get('order_id')}
商户订单号: {order_data.get('merchant_order_id')}
订单金额: {format_money(order_data.get("order_amount") or 0)}
订单时间: {order_data.get('order_time').strftime("%m-%d %H:%M:%S")}
状态: {pay_text}, {callback_text}
备注: {order_data.get("rejection_msg") or ""}'''
    await update.message.reply_text(text)
    return


# 商户申请解锁密钥
async def unlockkey_func(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if messageTypes.group not in update.message.chat.type:
        return
    group_id = update.message.chat.id
    try:
        command = update.message.text.split()[0]  # 获取命令
        mdata_account = update.message.text.split()[1]  # 获取账户账户
    except:
        return
    if not mdata_account:
        return
    mch_data = db_mongo.merchant_table.find_one({'account': mdata_account.strip()}) or {}
    if not mch_data:
        await update.message.reply_text('商户错误！')
        return
    if mch_data['telegram_group_id'] != str(group_id):
        await update.message.reply_text('商户绑定信息错误！')
        return
    if not mch_data.get('is_locking'):
        await update.message.reply_text('商户密钥未被锁定无需解锁！')
        return
    if mch_data.get('is_locking') and mch_data.get('is_unlock'):
        await update.message.reply_text('商户密钥已申请解锁，等待管理员审批，无需重复操作！')
        return
    db_mongo.merchant_table.update_one({'_id': mch_data.get('_id')}, {'$set': {
       'is_unlock': True,
    }})
    await update.message.reply_text('商户密钥申请解锁成功，等待管理员审批！')
    return


# 管理员审批商户密钥解锁
async def confirm_func(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if messageTypes.group not in update.message.chat.type:
        return
    group_id = update.message.chat.id
    try:
        command = update.message.text.split()[0]  # 获取命令
        mdata_id = update.message.text.split()[1]  # 获取商户id
    except:
        return
    if group_id != manage_group_id:
        return
    mch_data = db_mongo.merchant_table.find_one({'merchant_id': str(mdata_id).strip()}) or {}
    if not mch_data:
        await update.message.reply_text('商户错误！')
        return
    if not mch_data.get('is_locking'):
        await update.message.reply_text('商户密钥未锁单，无需解锁！')
        return
    if not mch_data.get('is_unlock'):
        await update.message.reply_text('商户未申请解锁密钥，等待商户提交申请解锁密钥！')
        return
    db_mongo.merchant_table.update_one({'_id': mch_data.get('_id')}, {'$set': {
       'is_locking': False,
       'is_unlock': False,
    }})
    await update.message.reply_text('商户密钥解锁成功！')
    return


def stat_order_5_30_min(merchant_id, tunnel_uuid):
    kkk = f'mch_toatl_chach_bot_{merchant_id}_{tunnel_uuid}'
    vvv = mc.get(kkk)
    if vvv:
        return json.loads(vvv.decode())

    now = datetime.datetime.now()
    t5 = now - datetime.timedelta(minutes=5)
    t30 = now - datetime.timedelta(minutes=30)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    pipeline = [
        {
            "$match": {
                "order_time": {"$gte": today_start, "$lte": now},
                "merchant_id": merchant_id,
                "tunnel_uuid": tunnel_uuid,
            }
        },
        {
            "$group": {
                "_id": None,

                # ===== 5分钟 =====
                "total_5": {
                    "$sum": {"$cond": [{"$gte": ["$order_time", t5]}, 1, 0]}
                },
                "success_5": {
                    "$sum": {
                        "$cond": [
                            {
                                "$and": [
                                    {"$gte": ["$order_time", t5]},
                                    {"$eq": ["$pay_statu", PAY_STATUS.ispay]},
                                    {"$eq": ["$callback_statu", CallbackState.SUCCESS]},
                                ]
                            },
                            1,
                            0
                        ]
                    }
                },
                "amount_5": {
                    "$sum": {
                        "$cond": [
                            {
                                "$and": [
                                    {"$gte": ["$order_time", t5]},
                                    {"$eq": ["$pay_statu", PAY_STATUS.ispay]},
                                    {"$eq": ["$callback_statu", CallbackState.SUCCESS]},
                                ]
                            },
                            "$order_amount",
                            0
                        ]
                    }
                },

                # ===== 30分钟 =====
                "total_30": {"$sum": {"$cond": [{"$gte": ["$order_time", t30]}, 1, 0]}},
                "success_30": {
                    "$sum": {
                        "$cond": [
                            {
                                "$and": [
                                    {"$gte": ["$order_time", t30]},
                                    {"$eq": ["$pay_statu", PAY_STATUS.ispay]},
                                    {"$eq": ["$callback_statu", CallbackState.SUCCESS]},
                                ]
                            },
                            1,
                            0
                        ]
                    }
                },
                "amount_30": {
                    "$sum": {
                        "$cond": [
                            {
                                "$and": [
                                    {"$gte": ["$order_time", t30]},
                                    {"$eq": ["$pay_statu", PAY_STATUS.ispay]},
                                    {"$eq": ["$callback_statu", CallbackState.SUCCESS]},
                                ]
                            },
                            "$order_amount",
                            0
                        ]
                    }
                },

                # ===== 当天 =====
                "total_today": {"$sum": 1},
                "success_today": {
                    "$sum": {
                        "$cond": [
                            {
                                "$and": [
                                    {"$eq": ["$pay_statu", PAY_STATUS.ispay]},
                                    {"$eq": ["$callback_statu", CallbackState.SUCCESS]},
                                ]
                            },
                            1,
                            0
                        ]
                    }
                },
                "amount_today": {
                    "$sum": {
                        "$cond": [
                            {
                                "$and": [
                                    {"$eq": ["$pay_statu", PAY_STATUS.ispay]},
                                    {"$eq": ["$callback_statu", CallbackState.SUCCESS]},
                                ]
                            },
                            "$order_amount",
                            0
                        ]
                    }
                },
            }
        }
    ]

    res = list(db_mongo.collection_order_table.aggregate(pipeline))
    if not res:
        return {}

    d = res[0]
    result_data = {
        "5min": {
            "total": d["total_5"],
            "success": d["success_5"],
            "amount": d["amount_5"],
            "rate": round(d["success_5"] / d["total_5"] * 100, 2) if d["total_5"] else 0,
        },
        "30min": {
            "total": d["total_30"],
            "success": d["success_30"],
            "amount": d["amount_30"],
            "rate": round(d["success_30"] / d["total_30"] * 100, 2) if d["total_30"] else 0,
        },
        "today": {
            "total": d["total_today"],
            "success": d["success_today"],
            "amount": d["amount_today"] or 0,
            "rate": round(d["success_today"] / d["total_today"] * 100, 2) if d["total_today"] else 0,
        }
    }
    mc.set(kkk, json.dumps(result_data), 12)
    return result_data


# 代收通道统计
async def payment_td_total(update: Update, context: CallbackContext):
    if messageTypes.group not in update.message.chat.type:
        return
    group_id = update.message.chat.id
    try:
        command = update.message.text.split()[0]  # 获取命令
        td_code = update.message.text.split()[1]  # 通道类型
    except:
        return
    if not td_code:
        return
    mch_data = db_mongo.merchant_table.find_one({'telegram_group_id': str(group_id)}) or {}
    if not mch_data:
        await update.message.reply_text(f"商户信息不存在！")
        return
    # mch_data = db_mongo.merchant_table.find_one({'merchant_id': '2573250918'}) or {}

    tunnel_datat = db_mongo.tunnel_table.find_one({'code': td_code})
    if not tunnel_datat:
        await update.message.reply_text('通道不存在！')
        return

    merchant_id = mch_data.get('merchant_id')
    tunnel_uuid = tunnel_datat.get('uuid')
    result_data = stat_order_5_30_min(merchant_id, tunnel_uuid)
    if not result_data:
        text = f' ======【收款：{td_code}】 ======\n\n'
        text += f'商户id: {mch_data.get("merchant_id")}\n'
        text += f'近5分钟实时成功率（0/0）: 0%，成功总额：0\n'
        text += f'近30分钟实时成功率（0/0）: 0%，成功总额：0\n'
        text += f'今日成功率（0/0）: 0%，成功总额：0\n'
        await update.message.reply_text(text)
        return
    data_5min = result_data.get("5min")
    data_30min = result_data.get("30min")
    data_today = result_data.get("today")
    text = f' ======【收款：{td_code}】 ======\n\n'
    text += f'商户id: {mch_data.get("merchant_id")}\n'
    text += f'近5分钟实时成功率（{data_5min.get("success")}/{data_5min.get("total")}）: {data_5min.get("rate"):.2f}%，成功总额：{data_5min.get("amount"):,.2f}\n'
    text += f'近30分钟实时成功率（{data_30min.get("success")}/{data_30min.get("total")}）: {data_30min.get("rate"):.2f}%，成功总额：{data_30min.get("amount"):,.2f}\n'
    text += f'今日成功率（{data_today.get("success")}/{data_today.get("total")}）: {data_today.get("rate"):.2f}%，成功总额：{data_today.get("amount"):,.2f}\n'
    await update.message.reply_text(text)
    return


# 代付查单凭证
async def payout_pop(update, context):
    if messageTypes.group not in update.message.chat.type:
        return
    group_id = update.message.chat.id
    try:
        command = update.message.text.split()[0]  # 获取命令
        orderId = update.message.text.split()[1]  # 获取订单号
    except:
        return
    if not orderId:
        return
    order_data =  db_mongo.payout_order_table.find_one({'$or': [
        {'order_id': orderId},
        {'merchant_order_id': orderId},
    ]}) or {}
    if not order_data:
        await update.message.reply_text('订单不存在！')
        return

    if order_data.get('pay_statu') != PAY_STATUS.ispay:
        await update.message.reply_text('订单未支付成功！')
        return

    mch_data = db_mongo.merchant_table.find_one({'merchant_id': order_data.get('merchant_id')}) or {}
    if not mch_data:
        await update.message.reply_text('订单数据错误！')
        return

    telegram_group_id = mch_data.get('telegram_group_id') or ''
    if str(group_id) not in telegram_group_id and str(group_id) not in str(TEST_GROUP_ID):
        await update.message.reply_text('当前订单商户未授权查询功能，请联系客服授权后查询！')
        return

    if order_data.get('payee_bank_code') != 'GCash':
        await update.message.reply_text('请联系客服索取！')
        return

    name = order_data.get('payee_owner')
    phone = order_data.get('payee_account')
    amount = f"{order_data.get('order_amount'):,.2f}"
    timeid = order_data.get('order_time').strftime("%b %d %Y, %I:%M %p")
    img_bytes = generate_image(name,phone,amount,timeid,'')
    await update.message.reply_photo(photo=img_bytes)


# 发送变化通知
async def send_monitoring_message(context):
    crr_time = datetime.datetime.now()
    print(f'{crr_time.strftime("%m-%d %H:%M:%S")} -- send_scheduled_message polling...')

    group_id = -1003468379494
    # 该服务器为北京时间
    datas = db_mongo.telegram_send_message_table.find({
        'sned_state': False,
        'send_monitor_group': True,
        'create_time': {'$gt': datetime.datetime.now() - datetime.timedelta(minutes=90)},
    }, limit=50)
    for data in datas:
        msg_text = data.get('text') or ''
        if not msg_text:
            db_mongo.telegram_send_message_table.update_one({'_id': data.get('_id')}, {'$set': {'sned_state': True}})
            continue
        try:
            _t_message  = await context.bot.send_message(chat_id=group_id, text=msg_text)
            if _t_message:
                db_mongo.telegram_send_message_table.update_one({'_id': data.get('_id')}, {'$set': {'sned_state': True}})
        except Exception as e:
            print(str(e))
            try_error = data.get('try_error') or 0
            if try_error >= 3:
                db_mongo.telegram_send_message_table.update_one({'_id': data.get('_id')}, {'$set': {'sned_state': True}})
            else:
                try_error = try_error + 1
                db_mongo.telegram_send_message_table.update_one({'_id': data.get('_id')}, {'$set': {'try_error': try_error}})
        print('='*30)
    time.sleep(1)


# 商户群发送变化通知
async def send_mch_monitoring_message(context):
    crr_time = datetime.datetime.now()
    print(f'{crr_time.strftime("%m-%d %H:%M:%S")} -- send_scheduled_message polling...')

    # 该服务器为北京时间
    datas = db_mongo.telegram_send_message_table.find({
        'sned_state': False,
        'send_mch_group': True,
        'create_time': {'$gt': datetime.datetime.now() - datetime.timedelta(minutes=90)},
    }, limit=50)
    for data in datas:
        merchant_data = db_mongo.merchant_table.find_one({'merchant_id': data.get('merchant_id')}) or {}
        if not merchant_data:
            db_mongo.telegram_send_message_table.update_one({'_id': data.get('_id')}, {'$set': {'sned_state': True}})
            continue
        try:
            group_id = merchant_data.get('telegram_group_id') or ''
            if not group_id:
                db_mongo.telegram_send_message_table.update_one({'_id': data.get('_id')},{'$set': {'sned_state': True}})
                continue
            group_id = int(group_id)
        except:
            db_mongo.telegram_send_message_table.update_one({'_id': data.get('_id')}, {'$set': {'sned_state': True}})
            continue

        msg_text = data.get('text') or ''
        if not msg_text:
            db_mongo.telegram_send_message_table.update_one({'_id': data.get('_id')}, {'$set': {'sned_state': True}})
            continue
        try:
            _t_message  = await context.bot.send_message(chat_id=group_id, text=msg_text)
            if _t_message:
                db_mongo.telegram_send_message_table.update_one({'_id': data.get('_id')}, {'$set': {'sned_state': True}})
        except Exception as e:
            print(str(e))
            try_error = data.get('try_error') or 0
            if try_error >= 3:
                db_mongo.telegram_send_message_table.update_one({'_id': data.get('_id')}, {'$set': {'sned_state': True}})
            else:
                try_error = try_error + 1
                db_mongo.telegram_send_message_table.update_one({'_id': data.get('_id')}, {'$set': {'try_error': try_error}})
        print('='*30)
    time.sleep(1)


# 数据统计
async def data_total_func(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if messageTypes.group not in update.message.chat.type:
        return
    group_id = update.message.chat.id
    try:
        command = update.message.text.split()[0]  # 获取命令
        typrl = ''
        if len(update.message.text.split()) > 1:
            typrl = update.message.text.split()[1]  # 获取通道
    except:
        return

    if group_id != TEST_GROUP_ID:
        return

    # mch_datas = db_mongo.merchant_table.find({'$or':[{'telegram_balance_group_id': str(group_id)}, {'telegram_group_id': str(group_id)}]})
    mch_data = db_mongo.merchant_table.find({'merchant_id': '2573250918'})
    if not mch_data:
        await update.message.reply_text(f"商户信息不存在！")
        return

    tunnel_data = {}
    if typrl:
        tunnel_data = db_mongo.tunnel_table.find_one({'code': typrl.strip()}) or {}
        if not tunnel_data:
            await update.message.reply_text('该通道不存在！')
            return
    crr_time = datetime.datetime.now()
    _today = crr_time.date()
    time_start = datetime.datetime.combine(_today, datetime.datetime.min.time())
    end_time = datetime.datetime.combine(_today, datetime.datetime.max.time())
    fff1 = {
        'order_time': {'$gte': time_start, '$lte': end_time},
        'merchant_id': mch_data['merchant_id'],
    }
    if tunnel_data:
        fff1[''] = ''

    payment_count = db_mongo.collection_order_table.count()
    payment_success_count = db_mongo.collection_order_table.count({
        'order_time': {'$gte': time_start, '$lte': end_time},
        'pay_statu': PAY_STATUS.ispay,
    })


# 修改语言命令
async def setlang(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if messageTypes.group not in update.message.chat.type:
        return
    group_id = update.message.chat.id
    group_name = update.message.chat.title
    try:
        command = update.message.text.split()[0]  # 获取命令
        language_code = update.message.text.split()[1]  # 获取语言代码
    except:
        return
    if not language_code or not language_code.strip():
        return
    language_code = language_code.lower().strip()
    if language_code not in languageTypes.name_all:
        return
    data = db_mongo.groups_table.find_one({'group_id': str(group_id)}) or {}
    if not data:
        db_mongo.groups_table.insert_one({
            'group_id': str(group_id),
            'group_name': str(group_name),
            'language': language_code,
        })
    else:
        db_mongo.groups_table.update_one({'group_id': str(group_id)}, {'$set': {'language': language_code}})
    await update.message.reply_text("success!")
    return


# 机器人进群初始化
async def bot_added_to_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.chat_member.chat
    new_status = update.chat_member.new_chat_member.status

    group_id = update.message.chat.id
    group_name = update.message.chat.title

    # 判断机器人是否刚被加入群
    if new_status == "member":
        # ===== 在这里做初始化 =====
        # 写数据库初始化、生成配置、记录群ID等
        group_id = chat.id
        group_title = chat.title or "未命名群聊"
        logging.info(f"机器人加入群 {group_title} ({group_id})，执行初始化任务…")

        group_data = db_mongo.groups_table.find_one({'group_id': str(group_id)}) or {}
        if not group_data:
            db_mongo.groups_table.insert_one({
                'group_id': str(group_id),
                'group_name': str(group_name),
                'language': languageTypes.CH,
            })

        # 在群里发布初始化信息
        await context.bot.send_message(
            chat_id=chat.id,
            text=f"👋 欢迎使用世界付聚合系统：\n\n群名称：{group_title}\n群ID：{group_id}\n\n初始化任务已完成，可以开始使用功能！"
        )



# 代付订单人工审核
async def payout_order_review(context):
    crr_time = datetime.datetime.now()
    print(f'{crr_time.strftime("%m-%d %H:%M:%S")} -- send_scheduled_message polling...')
    datas = db_mongo.payout_order_table.find({
        'pay_statu': PAY_STATUS.notpay,
        'callback_statu': CallbackState.NOT_CALLEDBACK,
        'manual_verification_type': ManualVerificationTypes.Unverified,
        'create_time': {'$gt': datetime.datetime.now() - datetime.timedelta(hours=2)},
    })
    for data in datas:
        if data.get('is_send_msg'):
            continue
        mdata = db_mongo.merchant_table.find_one({'merchant_id': data.get('merchant_id')}) or {}
        group_id = mdata.get('telegram_group_id') or ''
        if not group_id:
            continue
        button1 = InlineKeyboardButton(text="通过", callback_data=f"btn__{data.get('uuid')}__1")
        button2 = InlineKeyboardButton(text="拒绝", callback_data=f"btn__{data.get('uuid')}__0")
        keyboard = InlineKeyboardMarkup([[button1, button2]])
        try:
            msg_text = '【代付订单审核】\n\n'
            msg_text += f"商户id: {data.get('merchant_id')}\n"
            msg_text += f"系统订单号: {data.get('order_id')}\n"
            msg_text += f"商户订单号: {data.get('merchant_order_id')}\n"
            msg_text += f"订单金额: {data.get('order_amount'):,.2f}\n"
            msg_text += f"订单时间: {data.get('order_time').strftime('%Y-%m-%d %H:%M:%S')}\n"
            db_mongo.cache_data_table.insert_one({
                'mkey': f"fh_{data.get('order_id')}",
                'text': msg_text,
            })
            _t_message = await context.bot.send_message(chat_id=group_id, text=msg_text, reply_markup=keyboard)
            if _t_message:
                db_mongo.payout_order_table.update_one({'_id': data.get('_id')}, {'$set': {'is_send_msg': True}})
        except Exception as e:
            try_error = data.get('try_error') or 0
            if try_error >= 3:
                db_mongo.payout_order_table.update_one({'_id': data.get('_id')}, {'$set': {'is_send_msg': True}})
            else:
                try_error = try_error + 1
                db_mongo.payout_order_table.update_one({'_id': data.get('_id')}, {'$set': {'try_error': try_error}})
    time.sleep(1)

# 处理按钮点击事件
async def button_click(update, context):
    query1 = update.callback_query
    await query1.answer()  # 必须先调用 `answer` 来告诉 Telegram 已收到点击

    first_name = query1.from_user.first_name or ''
    last_name = query1.from_user.last_name or ''
    username = query1.from_user.username or ''

    btn_Data = str(query1.data)
    if not btn_Data.startswith('btn__') or '__' not in btn_Data:
        return
    _, order_uuid, kvvv = btn_Data.split('__')
    order_data = db_mongo.payout_order_table.find_one({'uuid': order_uuid}) or {}
    mdata = db_mongo.merchant_table.find_one({'merchant_id': order_data.get('merchant_id')}) or {}
    if not mdata:
        await query1.message.reply_text("操作失败！")
        return
    tg_group_review_user = mdata.get('tg_group_review_user') or ''
    if tg_group_review_user:
        _is_sq = False
        for _tau in tg_group_review_user.split('\n'):
            if _tau.replace('@', '').replace(' ', '') == str(username):
                _is_sq = True
                break
        if not _is_sq:
            await query1.message.reply_text(f"抱歉，您没有权限处理！@{username}")
            return

    cdatat = db_mongo.cache_data_table.find_one({
        'mkey': f"fh_{order_data.get('order_id')}",
    })
    text_msg = cdatat.get('text') or ''
    await query1.edit_message_text(text=text_msg)
    if order_data.get('create_time') < (datetime.datetime.now() - datetime.timedelta(minutes=9)):
        await query1.message.reply_text("操作超时！")
        return

    manual_verification_type = order_data.get('manual_verification_type')
    if manual_verification_type != ManualVerificationTypes.Unverified:
        await query1.message.reply_text("已处理，请勿重复操作！")
        return

    # 根据 callback_data 做不同的反馈
    if kvvv == '1':
        try:
            _text = f'【通过支付订单】\n\n商户订单号: {order_data.get("merchant_order_id")}\n操作人: {first_name + " " + last_name}\n操作人用户名: @{username}'
            await query1.message.reply_text(_text)
        except:
            pass
        db_mongo.payout_order_table.update_one({'_id': order_data.get('_id')}, {'$set': {
            'manual_verification_type': ManualVerificationTypes.Verified,
        }})
    elif btn_Data.endswith('__0'):
        try:
            _text = f'【拒绝支付订单】\n\n商户订单号: {order_data.get("merchant_order_id")}\n操作人: {first_name + " " + last_name}\n操作人用户名: @{username}'
            await query1.message.reply_text(_text)
        except:
            pass
        db_mongo.payout_order_table.update_one({'_id': order_data.get('_id')}, {'$set': {
            'manual_verification_type': ManualVerificationTypes.VerificationFailed,
        }})


async def main() -> None:
    # 创建机器人应用程序实例
    application = Application.builder().token(token).build()

    # 添加命令处理器
    application.add_handler(CommandHandler('start', start))
    application.add_handler(CommandHandler('bal', balance))
    application.add_handler(CommandHandler('pay', payment))
    application.add_handler(CommandHandler('out', payout))
    application.add_handler(CommandHandler('get_id', group_info))
    # application.add_handler(CommandHandler('CHA', data_total_func))
    application.add_handler(CommandHandler('setlang', setlang))
    application.add_handler(CommandHandler('help', help))
    application.add_handler(CommandHandler('pop', payout_pop))
    application.add_handler(CommandHandler('rate', payment_td_total))
    application.add_handler(CommandHandler('unlockkey', unlockkey_func))
    application.add_handler(CommandHandler('confirm', confirm_func))
    # 监听机器人加入群事件
    application.add_handler(ChatMemberHandler(bot_added_to_group, ChatMemberHandler.MY_CHAT_MEMBER))

    # 确保 job_queue 已正确创建
    job_queue = application.job_queue
    if job_queue is None:
        print("job_queue is None")
        return
    # 定时任务：每 3 秒检查数据库是否发生变化
    job_queue.run_repeating(send_monitoring_message, interval=2, first=0)
    job_queue.run_repeating(send_mch_monitoring_message, interval=2, first=0)
    job_queue.run_repeating(payout_order_review, interval=3, first=0)

    application.add_handler(CallbackQueryHandler(button_click))

    # 添加处理普通文本消息的处理器
    # application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    # 启动机器人，运行事件循环
    await application.initialize()
    await application.start()
    await application.updater.start_polling()
    logging.info("Bot started. Press Ctrl+C to stop.")

    # 保持运行直到手动停止
    try:
        await asyncio.Event().wait()
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopping...")

    # 停止机器人
    await application.updater.stop()
    await application.stop()
    await application.shutdown()


if __name__ == '__main__':
    db_mongo = DatabaseManager()
    asyncio.run(main())
