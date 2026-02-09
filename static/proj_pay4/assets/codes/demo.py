import requests
import hashlib
import uuid



# 商户配置
MERCHANT_ID = '2545315'
MERCHANT_SECRET = '6a4d4f443f305486b48a0c39ccdc9585'
# 代收下单
API_PAYMENT_URL = '/api/PH/pay/create'
# 代付下单
API_PAYOUT_URL = '/api/PH/payout/create'



# 生成签名函数
def generate_sign(data, MERCHANT_SECRET):
    # 过滤掉值为 None 或空字符串的字段
    filtered_items = {k: v for k, v in data.items() if v not in [None, '']}
    sorted_items = sorted(filtered_items.items())
    sign_str = '&'.join([f"{k}={v}" for k, v in sorted_items])
    sign_str += f"&key={MERCHANT_SECRET}"
    return hashlib.md5(sign_str.encode('utf-8')).hexdigest()


# 代收下单
def payment_create():
    # 生成唯一订单号
    order_id = f'ORDER{uuid.uuid4()}'
    data = {
        'mchId': MERCHANT_ID,
        'mchOrderId': order_id,
        'amount': "100.00", # 为字符串，保留两位小数
        'payMethod': 'GCASH-H',
        'notifyUrl': 'https://yourdomain.com/notify',
        'backUrl': 'https://yourdomain.com/success',  # 可选
    }
    # 添加签名到参数中
    data['sign'] = generate_sign(data, MERCHANT_SECRET)
    headers = {'Content-Type': 'application/json'}
    # 发起 POST 请求
    try:
        response = requests.post(url=API_PAYMENT_URL, json=data, headers=headers)
        result = response.json()
        print(result)
        if result.get('code') == 200:
            pay_url = result['data']['payUrl']
            systemOrderNo = result['data']['systemOrderNo'] # 返回系统订单号
            print('✅ 订单创建成功！请跳转至支付链接：')
            print(pay_url)
        else:
            print(f"❌ 订单创建失败: {result.get('message')}")
    except Exception as e:
        print(f"❌ 请求出错: {str(e)}")


# 代付下单
def payout_create():
    # 生成唯一订单号
    order_id = f'ORDER{uuid.uuid4()}'
    data = {
        "mchId": MERCHANT_ID,
        "mchOrderId": order_id,
        "walletType": "APY001",
        "bankCode": "aaa",
        "bankAccount": "123456",
        "bankOwner": "aaa",
        "amount": "100.00", # 为字符串保留两位小数
        'notifyUrl': 'https://yourdomain.com/notify',
    }
    # 添加签名到参数中
    data['sign'] = generate_sign(data, MERCHANT_SECRET)
    headers = {'Content-Type': 'application/json'}
    # 发起 POST 请求
    try:
        response = requests.post(url=API_PAYOUT_URL, json=data, headers=headers)
        result = response.json()
        if result.get('code') == 200:
            print('✅ 订单创建成功！')
        else:
            print(f"❌ 订单创建失败: {result.get('message')}")
    except Exception as e:
        print(f"❌ 请求出错: {str(e)}")



# 回调签名验证示例（服务端接收异步通知时使用）
def verify_callback_sign(callback_data:dict, secret:str):
    '''
        callback_data: 回调数据
        secret：商户秘钥
        return: True or False
    '''
    sign = callback_data.get('sign')
    filtered_items = {
        k: v for k, v in callback_data.items()
        if k != "sign" and v not in [None, ""]
    }
    # 按 key 排序
    sorted_items = sorted(filtered_items.items())
    sign_str = '&'.join([f"{k}={v}" for k, v in sorted_items])
    sign_str += f"&key={secret}"
    expected_sign = hashlib.md5(sign_str.encode('utf-8')).hexdigest()
    return expected_sign == sign


