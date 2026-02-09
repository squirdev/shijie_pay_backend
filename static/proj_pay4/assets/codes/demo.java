import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;

import javax.crypto.Mac;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.*;

public class Pay2WorldClient {

    // 商户配置
    private static final String BASE_URL = "https://yourgateway.com";   // 修改为真实网关
    private static final String MERCHANT_ID = "2545315";
    private static final String MERCHANT_SECRET = "6a4d4f443f305486b48a0c39ccdc9585";

    private static final String PAYMENT_URL = BASE_URL + "/api/PH/pay/create";
    private static final String PAYOUT_URL = BASE_URL + "/api/PH/payout/create";

    private static final ObjectMapper mapper = new ObjectMapper();

    /**
     * 生成 MD5 签名
     */
    public static String generateSign(Map<String, Object> data, String secret) {
        Map<String, Object> filtered = new HashMap<>();

        // 去除空值
        for (Map.Entry<String, Object> entry : data.entrySet()) {
            Object v = entry.getValue();
            if (v != null && !v.toString().isEmpty()) {
                filtered.put(entry.getKey(), v);
            }
        }

        // key 排序
        List<String> keys = new ArrayList<>(filtered.keySet());
        Collections.sort(keys);

        // 拼接 k=v&k=v...
        StringBuilder sb = new StringBuilder();
        for (String k : keys) {
            sb.append(k).append("=").append(filtered.get(k)).append("&");
        }

        // 添加 key
        sb.append("key=").append(secret);

        // MD5 小写
        return md5Lower(sb.toString());
    }

    private static String md5Lower(String input) {
        try {
            MessageDigest md = MessageDigest.getInstance("MD5");
            byte[] b = md.digest(input.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();

            for (byte value : b) {
                sb.append(String.format("%02x", value)); // 小写
            }

            return sb.toString();
        } catch (Exception e) {
            throw new RuntimeException("MD5 失败", e);
        }
    }

    /**
     * HTTP POST JSON
     */
    public static Map<String, Object> postJson(String url, Map<String, Object> data) {
        try {
            String json = mapper.writeValueAsString(data);

            HttpClient client = HttpClient.newHttpClient();

            HttpRequest request = HttpRequest.newBuilder()
                    .uri(new URI(url))
                    .header("Content-Type", "application/json")
                    .POST(HttpRequest.BodyPublishers.ofString(json))
                    .build();

            HttpResponse<String> response = client.send(request, HttpResponse.BodyHandlers.ofString());

            return mapper.readValue(response.body(), new TypeReference<Map<String, Object>>() {});
        } catch (Exception e) {
            e.printStackTrace();
            return Map.of("error", e.getMessage());
        }
    }

    /**
     * 代收下单
     */
    public static void paymentCreate() {
        String orderId = "ORDER" + UUID.randomUUID();

        Map<String, Object> data = new LinkedHashMap<>();
        data.put("mchId", MERCHANT_ID);
        data.put("mchOrderId", orderId);
        data.put("amount", "100.00");
        data.put("payMethod", "GCASH-H");
        data.put("notifyUrl", "https://yourdomain.com/notify");
        data.put("backUrl", "https://yourdomain.com/success");

        // 添加签名
        data.put("sign", generateSign(data, MERCHANT_SECRET));

        System.out.println("👉 请求参数：" + data);

        Map<String, Object> result = postJson(PAYMENT_URL, data);

        System.out.println("👉 响应结果：" + result);

        if (result.containsKey("code") && ((Number) result.get("code")).intValue() == 200) {
            Map<String, Object> d = (Map<String, Object>) result.get("data");
            System.out.println("✅ 支付订单创建成功");
            System.out.println("支付链接：" + d.get("payUrl"));
            System.out.println("系统订单号：" + d.get("systemOrderNo"));
        } else {
            System.out.println("❌ 下单失败: " + result.get("message"));
        }
    }

    /**
     * 代付下单
     */
    public static void payoutCreate() {
        String orderId = "ORDER" + UUID.randomUUID();

        Map<String, Object> data = new LinkedHashMap<>();
        data.put("mchId", MERCHANT_ID);
        data.put("mchOrderId", orderId);
        data.put("walletType", "APY001");
        data.put("bankCode", "aaa");
        data.put("bankAccount", "123456");
        data.put("bankOwner", "aaa");
        data.put("amount", "100.00");
        data.put("notifyUrl", "https://yourdomain.com/notify");

        data.put("sign", generateSign(data, MERCHANT_SECRET));

        System.out.println("👉 请求参数：" + data);

        Map<String, Object> result = postJson(PAYOUT_URL, data);

        System.out.println("👉 响应结果：" + result);

        if (result.containsKey("code") && ((Number) result.get("code")).intValue() == 200) {
            System.out.println("✅ 代付订单创建成功");
        } else {
            System.out.println("❌ 代付失败: " + result.get("message"));
        }
    }

    /**
     * 回调签名验证
     */
    public static boolean verifyCallbackSign(Map<String, Object> callbackData, String secret) {
        if (!callbackData.containsKey("sign")) return false;

        String sign = callbackData.get("sign").toString();
        callbackData.remove("sign");

        Map<String, Object> filtered = new HashMap<>();
        for (Map.Entry<String, Object> entry : callbackData.entrySet()) {
            if (entry.getValue() != null && !entry.getValue().toString().isEmpty()) {
                filtered.put(entry.getKey(), entry.getValue());
            }
        }

        List<String> keys = new ArrayList<>(filtered.keySet());
        Collections.sort(keys);

        StringBuilder sb = new StringBuilder();
        for (String k : keys) {
            sb.append(k).append("=").append(filtered.get(k)).append("&");
        }
        sb.append("key=").append(secret);

        String expected = md5Lower(sb.toString());

        return expected.equals(sign);
    }

    public static void main(String[] args) {
        paymentCreate();
        // payoutCreate();
    }
}
