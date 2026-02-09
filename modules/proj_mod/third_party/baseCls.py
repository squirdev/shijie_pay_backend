import hashlib, requests, base64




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



class PayBaseCls():
    apiHost = ''
    headers = {
        "User-Agent": "My User Agent 1.0",
        "Content-Type": "application/json"
    }
    SfOrderPayStatus = SfOrderPayStatus


    # 生成签名函数
    def md5_generate_sign(self, data, MERCHANT_SECRET, sign_k='sign', is_upper=False):
        # 过滤掉值为空的数据（None 或 ''）
        filtered_items = [(k, v) for k, v in data.items() if v not in (None, '')]

        # 按 key 排序
        sorted_items = sorted(filtered_items)

        # 拼接字符串
        sign_str = '&'.join([f"{k}={v}" for k, v in sorted_items])
        if not sign_k:
            sign_str += f"&{MERCHANT_SECRET}"
        else:
            sign_str += f"&{sign_k}={MERCHANT_SECRET}"

        md5Str = hashlib.md5(sign_str.encode('utf-8')).hexdigest()
        return md5Str.upper() if is_upper else md5Str

    # 代收下单函数
    def create_payment_order(self):
        pass

    # 代收回调处理函数
    def payment_callback(self, request_data):
        pass

    # 代收查询
    def payment_order_query(self, order_id):
        pass

    # 代付下单函数
    def create_payout_order(self):
        pass

    # 代付回调处理
    def payout_callback(self, request_data):
        pass

    # 代付查询
    def payout_order_query(self, order_id):
        pass

    # 获取余额
    def get_balance(self):
        pass

    # 代付支付凭证
    def payout_certificate(self, order_id):
        pass

    def image_url_to_base64(self, url):
        try:
            # 下载图片
            resp = requests.get(url, timeout=5)
            resp.raise_for_status()  # 处理 404 等错误
            # 转 Base64
            b64 = base64.b64encode(resp.content).decode("utf-8")
            return f"data:image/png;base64,{b64}"
        except:
            return ''

