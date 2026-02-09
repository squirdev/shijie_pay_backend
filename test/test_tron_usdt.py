# -*- coding: utf-8 -*-
"""
TRON USDT 支付接口测试脚本

使用方法:
    python test/test_tron_usdt.py [function_name]
    
    示例:
        python test/test_tron_usdt.py balance          # 测试 get_balance()
        python test/test_tron_usdt.py payment_create   # 测试 create_payment_order()
        python test/test_tron_usdt.py payment_query   # 测试 payment_order_query()
        python test/test_tron_usdt.py all              # 测试所有功能

运行前准备:
    1. 确保 TRON Payment SDK FastAPI 服务正在运行 (默认: http://127.0.0.1:8000)
    2. 更新下面的凭证为实际的 TRON USDT 值:
       - mch_id: 商户ID (必须与 FastAPI MERCHANT_KEY 配置匹配)
       - secret_key: 密钥 (必须与 FastAPI MERCHANT_KEY 匹配)
       - api_domain: FastAPI 基础URL (默认: http://127.0.0.1:8000)
    3. 更新测试数据 (订单ID、金额等)
"""

import sys
import os
import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.proj_mod.third_party.tron_usdt import TronUSDTCls
import json

# ============================================================================
# 配置 - 请更新这些值
# ============================================================================
CHANNEL_DATA = {
    "mch_id": "1848",                    # 商户ID (必须与 FastAPI 配置匹配)
    "secret_key": "vtxVKIXq95VC5ilPwd2W6jCIVfqFNoUc",                  # 密钥 (必须与 FastAPI MERCHANT_KEY 匹配)
    "api_domain": "http://127.0.0.1:8000",           # FastAPI 基础URL
    "payMethod": "TRON_USDT",                        # 支付方式代码
}

# 币种代码
CURRENCY = "USDT"

# 测试订单数据 - 实际测试时请更新
TEST_ORDER_ID = f"TEST{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"
TEST_AMOUNT = 10000  # 100.00 USDT，单位分 (10000分 = 100.00 USDT)

# 回调URL (请更新为您的域名)
API_DOMAIN = "api.example.com"  # 您的API域名
TEST_NOTIFY_URL = f"https://{API_DOMAIN}/api/pay/callback/tron_usdt"
TEST_RETURN_URL = f"https://{API_DOMAIN}/pay/return"

# 存储创建的订单ID用于查询测试
CREATED_ORDER_ID = None
CREATED_CHANNEL_ORDER_ID = None

# 用于在测试运行之间持久化订单ID的文件
ORDER_ID_FILE = ".tron_test_order_id.txt"

# ============================================================================
# 测试函数
# ============================================================================

def test_get_balance():
    """测试 get_balance() 函数"""
    print("=" * 70)
    print("测试: get_balance()")
    print("=" * 70)
    print()
    print("注意: get_balance() 当前返回 0.0 (占位符)")
    print("      在 FastAPI 中实现余额接口以获取真实余额")
    print()
    
    try:
        tron = TronUSDTCls(CHANNEL_DATA, data_json={}, currency=CURRENCY)
        result = tron.get_balance()
        
        if result.get("status"):
            balance = result.get("balance", 0)
            print(f"✅ 成功!")
            print(f"   余额: {balance} USDT")
            _print_log_details(result.get("log_dict", {}))
            return True
        else:
            print(f"❌ 失败!")
            print(f"   错误: {result.get('msg', '未知错误')}")
            _print_log_details(result.get("log_dict", {}))
            return False
    except Exception as e:
        print(f"❌ 异常: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_create_payment_order():
    """测试 create_payment_order() 函数"""
    global CREATED_ORDER_ID, CREATED_CHANNEL_ORDER_ID
    
    print("=" * 70)
    print("测试: create_payment_order()")
    print("=" * 70)
    print()
    
    order_data = {
        "orderId": TEST_ORDER_ID,
        "amount": TEST_AMOUNT,
        "currency": CURRENCY,
        "notifyUrl": TEST_NOTIFY_URL,
        "returnUrl": TEST_RETURN_URL,
        "payMethod": CHANNEL_DATA.get("payMethod", "TRON_USDT"),
        "clientIp": "127.0.0.1",
    }
    
    print(f"订单ID: {TEST_ORDER_ID}")
    print(f"金额: {TEST_AMOUNT} 分 ({TEST_AMOUNT/100:.2f} {CURRENCY})")
    print(f"FastAPI URL: {CHANNEL_DATA.get('api_domain', 'http://127.0.0.1:8000')}")
    print()
    print("调用 create_payment_order()...")
    print("(这将调用 FastAPI: POST /api/PH/pay/create)")
    print("-" * 70)
    
    try:
        tron = TronUSDTCls(CHANNEL_DATA, data_json=order_data, currency=CURRENCY)
        result = tron.create_payment_order()
        
        if result.get("status"):
            pay_url = result.get("payUrl", "")
            channel_order_id = result.get("channel_order_id", "")
            
            # 存储用于查询测试
            CREATED_ORDER_ID = TEST_ORDER_ID
            CREATED_CHANNEL_ORDER_ID = channel_order_id
            
            # 保存到文件以便下次测试运行
            try:
                with open(ORDER_ID_FILE, 'w') as f:
                    f.write(f"{TEST_ORDER_ID}\n{channel_order_id}\n")
            except Exception:
                pass  # 忽略文件写入错误
            
            print(f"✅ 成功!")
            print(f"   商户订单ID (mchOrderId): {TEST_ORDER_ID} ← 用于 payment_query")
            print(f"   渠道订单ID (systemOrderId): {channel_order_id}")
            print(f"   支付URL (TRON地址): {pay_url}")
            print()
            print("   下一步:")
            print(f"   1. 向地址发送 {TEST_AMOUNT/100:.2f} USDT: {pay_url}")
            print(f"   2. 等待区块链确认")
            print(f"   3. 运行: python test/test_tron_usdt.py payment_query")
            print(f"      提示时输入: {TEST_ORDER_ID}")
            print()
            _print_log_details(result.get("log_dict", {}))
            return True
        else:
            print(f"❌ 失败!")
            print(f"   错误: {result.get('msg', '未知错误')}")
            _print_log_details(result.get("log_dict", {}))
            return False
    except Exception as e:
        print(f"❌ 异常: {str(e)}")
        print()
        print("常见问题:")
        print("  1. FastAPI 服务未运行? 检查: http://127.0.0.1:8000/health")
        print("  2. mch_id 或 secret_key 错误? 必须与 FastAPI MERCHANT_KEY 配置匹配")
        print("  3. 网络错误? 检查 CHANNEL_DATA 中的 api_domain")
        import traceback
        traceback.print_exc()
        return False


def test_payment_order_query():
    """测试 payment_order_query() 函数"""
    global CREATED_ORDER_ID, CREATED_CHANNEL_ORDER_ID
    
    print("=" * 70)
    print("测试: payment_order_query()")
    print("=" * 70)
    print()
    print("注意: FastAPI 需要:")
    print("  - mchId: 商户ID (自动从 CHANNEL_DATA: 1848)")
    print("  - mchOrderId: 商户订单ID (来自 create_payment_order 的 orderId)")
    print("  - sign: 签名 (自动计算)")
    print()
    
    # 如果内存中没有，尝试从文件加载
    if not CREATED_ORDER_ID:
        try:
            if os.path.exists(ORDER_ID_FILE):
                with open(ORDER_ID_FILE, 'r') as f:
                    lines = f.readlines()
                    if len(lines) >= 1:
                        CREATED_ORDER_ID = lines[0].strip()
                    if len(lines) >= 2:
                        CREATED_CHANNEL_ORDER_ID = lines[1].strip()
        except Exception:
            pass
    
    # 使用创建的订单ID或询问用户
    if CREATED_ORDER_ID:
        print(f"找到之前 create_payment_order 创建的订单:")
        print(f"  ✅ 商户订单ID (mchOrderId): {CREATED_ORDER_ID} ← 使用这个!")
        print(f"  ⚠️  渠道订单ID (systemOrderId): {CREATED_CHANNEL_ORDER_ID} ← 不要使用这个!")
        print()
        order_id = input(f"输入要查询的商户订单ID (或按回车使用 {CREATED_ORDER_ID}): ").strip()
        if not order_id:
            order_id = CREATED_ORDER_ID
        channel_order_id = CREATED_CHANNEL_ORDER_ID or ""
    else:
        print("⚠️  未找到之前的订单。请输入:")
        print("  - 商户订单ID: 您在 create_payment_order 中使用的 orderId")
        print("    示例: TEST20260209210957")
        print("  - 不是渠道订单ID (systemOrderId)，如: a209d8eb-8d7b-4b04-885a-ef8cb02f5357")
        print()
        order_id = input("输入要查询的商户订单ID (mchOrderId): ").strip()
        if not order_id:
            print("❌ 商户订单ID 是必需的!")
            return False
        print()
        print("注意: 渠道订单ID (systemOrderId) 是可选的，FastAPI 不使用它。")
        channel_order_id = input("输入渠道订单ID (systemOrderId，可选 - 按回车跳过): ").strip() or ""
    
    print()
    print(f"查询参数:")
    print(f"  商户ID (mchId): {CHANNEL_DATA.get('mch_id')} (来自配置)")
    print(f"  商户订单ID (mchOrderId): {order_id}")
    if channel_order_id:
        print(f"  渠道订单ID (systemOrderId): {channel_order_id} (FastAPI 不使用)")
    print()
    print("调用 payment_order_query()...")
    print("(这将调用 FastAPI: POST /api/PH/pay/order/Query)")
    print("-" * 70)
    
    try:
        order_data = {"orderId": order_id}
        tron = TronUSDTCls(CHANNEL_DATA, data_json=order_data, currency=CURRENCY)
        result = tron.payment_order_query(order_id=order_id, channel_order_id=channel_order_id)
        
        if result.get("status"):
            pay_info = result.get("pay_info", {})
            pay_statu = pay_info.get("pay_statu", "")
            amount = pay_info.get("amount", 0)
            
            status_map = {
                "ispay": "✅ 已支付",
                "notpay": "⏳ 未支付",
                "paying": "🔄 支付中",
                "pay_failed": "❌ 失败",
                "not_exist": "❓ 未找到",
            }
            status_display = status_map.get(pay_statu, pay_statu)
            
            print(f"✅ 成功!")
            print(f"   订单状态: {status_display} ({pay_statu})")
            print(f"   金额: {amount} USDT")
            _print_log_details(result.get("log_dict", {}))
            return True
        else:
            print(f"❌ 失败!")
            print(f"   错误: {result.get('msg', '未知错误')}")
            _print_log_details(result.get("log_dict", {}))
            return False
    except Exception as e:
        print(f"❌ 异常: {str(e)}")
        print()
        print("常见问题:")
        print("  1. FastAPI 服务未运行? 检查: http://127.0.0.1:8000/health")
        print("  2. 订单未找到? 确保订单存在于 FastAPI 数据库中")
        import traceback
        traceback.print_exc()
        return False


def test_interface_check():
    """测试接口是否符合 PayBaseCls 要求"""
    print("=" * 70)
    print("测试: 接口检查")
    print("=" * 70)
    print()
    print("检查 TronUSDTCls 是否实现了所需的 PayBaseCls 方法...")
    print("-" * 70)
    
    try:
        from modules.proj_mod.third_party.baseCls import PayBaseCls
        
        tron = TronUSDTCls(CHANNEL_DATA, data_json={}, currency=CURRENCY)
        
        required_methods = [
            "create_payment_order",
            "payment_callback",
            "payment_order_query",
            "create_payout_order",
            "payout_callback",
            "payout_order_query",
            "get_balance",
            "payout_certificate",
        ]
        
        missing = []
        for method_name in required_methods:
            if not hasattr(tron, method_name):
                missing.append(method_name)
            elif not callable(getattr(tron, method_name)):
                missing.append(f"{method_name} (不可调用)")
        
        if missing:
            print(f"❌ 失败!")
            print(f"   缺少方法: {', '.join(missing)}")
            return False
        
        print(f"✅ 成功!")
        print(f"   所有必需方法都已实现:")
        for method_name in required_methods:
            method = getattr(tron, method_name)
            if method_name in ["create_payout_order", "payout_callback", "payout_order_query", "payout_certificate"]:
                status = "⚠️  NotImplementedError (预期)"
            else:
                status = "✅ 已实现"
            print(f"      - {method_name}: {status}")
        
        # 检查继承
        if not isinstance(tron, PayBaseCls):
            print(f"❌ 失败!")
            print(f"   TronUSDTCls 不是 PayBaseCls 的子类")
            return False
        
        print()
        print(f"   继承: ✅ TronUSDTCls 继承自 PayBaseCls")
        return True
        
    except Exception as e:
        print(f"❌ 异常: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_fastapi_health():
    """测试 FastAPI 服务是否可达"""
    print("=" * 70)
    print("测试: FastAPI 健康检查")
    print("=" * 70)
    print()
    
    base_url = CHANNEL_DATA.get("api_domain", "http://127.0.0.1:8000")
    health_url = base_url.rstrip("/") + "/health"
    
    print(f"检查 FastAPI 健康端点: {health_url}")
    print("-" * 70)
    
    try:
        import requests
        resp = requests.get(health_url, timeout=5)
        
        if resp.status_code == 200:
            print(f"✅ 成功!")
            print(f"   FastAPI 正在运行且可达")
            print(f"   响应: {resp.text}")
            return True
        else:
            print(f"⚠️  警告!")
            print(f"   FastAPI 返回状态码: {resp.status_code}")
            print(f"   响应: {resp.text}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"❌ 失败!")
        print(f"   无法连接到 {base_url} 的 FastAPI")
        print()
        print("   请确保:")
        print(f"   1. FastAPI 正在运行: cd modules/proj_mod/third_party/tron-payment-sdk/examples")
        print(f"   2. 运行: python fastapi_integration.py")
        print(f"   3. 或: uvicorn fastapi_integration:app --host 0.0.0.0 --port 8000")
        return False
    except Exception as e:
        print(f"❌ 异常: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def _print_log_details(log_dict):
    """打印日志详情的辅助函数"""
    if log_dict:
        print()
        print("请求详情:")
        print(f"   URL: {log_dict.get('request_url', 'N/A')}")
        print(f"   方法: {log_dict.get('request_type', 'N/A')}")
        if log_dict.get('request_data'):
            req_data = log_dict.get('request_data', '')
            if isinstance(req_data, str):
                if len(req_data) > 200:
                    print(f"   请求数据: {req_data[:200]}...")
                else:
                    print(f"   请求数据: {req_data}")
            else:
                print(f"   请求数据: {json.dumps(req_data, indent=2, ensure_ascii=False)[:200]}...")
        print(f"   响应代码: {log_dict.get('response_code', 'N/A')}")
        if log_dict.get('response_data'):
            resp_data = log_dict.get('response_data', '')
            if isinstance(resp_data, str):
                if len(resp_data) > 300:
                    print(f"   响应数据: {resp_data[:300]}...")
                else:
                    print(f"   响应数据: {resp_data}")
            else:
                print(f"   响应数据: {json.dumps(resp_data, indent=2, ensure_ascii=False)[:300]}...")
        if log_dict.get('error_text'):
            print(f"   错误: {log_dict.get('error_text')}")


def test_all():
    """运行所有测试"""
    print()
    print("=" * 70)
    print("运行所有测试")
    print("=" * 70)
    print()
    
    results = {}
    tests = [
        ("FastAPI 健康检查", test_fastapi_health),
        ("接口检查", test_interface_check),
        ("余额查询", test_get_balance),
        ("支付创建", test_create_payment_order),
        # 注意: 查询测试需要真实的订单ID，所以在"all"中跳过
        # ("支付查询", test_payment_order_query),
    ]
    
    for test_name, test_func in tests:
        print()
        results[test_name] = test_func()
        print()
    
    print("=" * 70)
    print("测试摘要")
    print("=" * 70)
    for test_name, success in results.items():
        status = "✅ 通过" if success else "❌ 失败"
        print(f"  {test_name}: {status}")
    print("=" * 70)
    print()
    print("注意: 要测试 payment_order_query()，请运行:")
    print("      python test/test_tron_usdt.py payment_query")
    print()


# ============================================================================
# 主程序
# ============================================================================

if __name__ == "__main__":
    # 检查配置
    if CHANNEL_DATA.get("mch_id") == "YOUR_MERCHANT_ID" or CHANNEL_DATA.get("secret_key") == "YOUR_SECRET_KEY":
        print("⚠️  警告: 请更新 CHANNEL_DATA 为实际凭证!")
        print("   - mch_id: 您的商户ID")
        print("   - secret_key: 您的密钥 (必须与 FastAPI MERCHANT_KEY 匹配)")
        print()
        response = input("仍然继续? (y/n): ").strip().lower()
        if response != 'y':
            print("退出。请更新配置后重试。")
            sys.exit(1)
        print()
    
    test_map = {
        "health": test_fastapi_health,
        "interface": test_interface_check,
        "balance": test_get_balance,
        "payment_create": test_create_payment_order,
        "payment_query": test_payment_order_query,
        "all": test_all,
    }
    
    if len(sys.argv) > 1:
        test_name = sys.argv[1].lower()
        if test_name in test_map:
            test_map[test_name]()
        else:
            print(f"未知测试: {test_name}")
            print(f"可用测试: {', '.join(test_map.keys())}")
    else:
        print("使用方法: python test/test_tron_usdt.py [test_name]")
        print()
        print("可用测试:")
        print("  health          - 测试 FastAPI 健康端点")
        print("  interface       - 测试接口是否符合 PayBaseCls")
        print("  balance         - 测试 get_balance()")
        print("  payment_create  - 测试 create_payment_order()")
        print("  payment_query   - 测试 payment_order_query()")
        print("  all             - 运行所有测试")
        print()
        print("示例: python test/test_tron_usdt.py health")
        print()
        print("运行前:")
        print("  1. 确保 FastAPI 正在运行: http://127.0.0.1:8000")
        print("  2. 更新 CHANNEL_DATA 为您的凭证")
        print("  3. 如需要，更新测试订单数据")

