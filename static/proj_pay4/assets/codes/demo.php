<?php

// 商户配置
$BASE_URL = "https://yourgateway.com";  // ← 修改为真实网关
$MERCHANT_ID = "2545315";
$MERCHANT_SECRET = "6a4d4f443f305486b48a0c39ccdc9585";

$API_PAYMENT_URL = $BASE_URL . "/api/PH/pay/create";
$API_PAYOUT_URL  = $BASE_URL . "/api/PH/payout/create";


/**
 * 生成签名
 */
function generate_sign($data, $secret)
{
    // 去除空值
    $filtered = [];
    foreach ($data as $k => $v) {
        if ($v !== null && $v !== "") {
            $filtered[$k] = $v;
        }
    }

    // 按 key 字典序排序
    ksort($filtered);

    // 拼接 key=value&key=value
    $sign_str = "";
    foreach ($filtered as $k => $v) {
        $sign_str .= "{$k}={$v}&";
    }

    // 最后加 key
    $sign_str .= "key={$secret}";

    // md5 小写
    return strtolower(md5($sign_str));
}


/**
 * 代收下单
 */
function payment_create()
{
    global $MERCHANT_ID, $MERCHANT_SECRET, $API_PAYMENT_URL;

    // 生成唯一订单号
    $order_id = "ORDER" . uniqid();

    $data = [
        "mchId"       => $MERCHANT_ID,
        "mchOrderId"  => $order_id,
        "amount"      => "100.00",
        "payMethod"   => "GCASH-H",
        "notifyUrl"   => "https://yourdomain.com/notify",
        "backUrl"     => "https://yourdomain.com/success"
    ];

    // 生成签名
    $data["sign"] = generate_sign($data, $MERCHANT_SECRET);

    // CURL POST JSON
    $response = http_post_json($API_PAYMENT_URL, $data);

    echo "请求参数：\n";
    print_r($data);

    echo "\n响应结果：\n";
    print_r($response);

    if (isset($response["code"]) && $response["code"] == 200) {
        echo "✅ 订单创建成功\n";
        echo "支付链接: " . $response["data"]["payUrl"] . "\n";
        echo "系统订单号: " . $response["data"]["systemOrderNo"] . "\n";
    } else {
        echo "❌ 下单失败：" . ($response["message"] ?? "未知错误") . "\n";
    }
}


/**
 * 代付下单
 */
function payout_create()
{
    global $MERCHANT_ID, $MERCHANT_SECRET, $API_PAYOUT_URL;

    $order_id = "ORDER" . uniqid();

    $data = [
        "mchId"        => $MERCHANT_ID,
        "mchOrderId"   => $order_id,
        "walletType"   => "APY001",
        "bankCode"     => "aaa",
        "bankAccount"  => "123456",
        "bankOwner"    => "aaa",
        "amount"       => "100.00",
        "notifyUrl"    => "https://yourdomain.com/notify",
    ];

    $data["sign"] = generate_sign($data, $MERCHANT_SECRET);

    $response = http_post_json($API_PAYOUT_URL, $data);

    echo "请求参数：\n";
    print_r($data);

    echo "\n响应结果：\n";
    print_r($response);

    if (isset($response["code"]) && $response["code"] == 200) {
        echo "✅ 代付下单成功\n";
    } else {
        echo "❌ 代付失败：" . ($response["message"] ?? "未知错误") . "\n";
    }
}


/**
 * CURL 封装函数（POST JSON）
 */
function http_post_json($url, $data)
{
    $ch = curl_init();

    $payload = json_encode($data, JSON_UNESCAPED_UNICODE);

    curl_setopt_array($ch, [
        CURLOPT_URL            => $url,
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_POST           => true,
        CURLOPT_HTTPHEADER     => [
            "Content-Type: application/json"
        ],
        CURLOPT_POSTFIELDS     => $payload
    ]);

    $response = curl_exec($ch);

    if ($response === false) {
        return ["error" => curl_error($ch)];
    }

    curl_close($ch);

    return json_decode($response, true);
}


/**
 * 验证回调签名
 */
function verify_callback_sign($callback_data, $secret)
{
    if (!isset($callback_data["sign"])) {
        return false;
    }

    $sign = $callback_data["sign"];

    // 去掉 sign 字段
    unset($callback_data["sign"]);

    // 去掉空值
    $filtered = [];
    foreach ($callback_data as $k => $v) {
        if ($v !== null && $v !== "") {
            $filtered[$k] = $v;
        }
    }

    ksort($filtered);

    // 拼接成 key=value...
    $sign_str = "";
    foreach ($filtered as $k => $v) {
        $sign_str .= "{$k}={$v}&";
    }
    $sign_str .= "key={$secret}";

    $expected_sign = strtolower(md5($sign_str));

    return $sign === $expected_sign;
}


?>
