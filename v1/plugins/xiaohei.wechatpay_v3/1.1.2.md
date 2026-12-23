# 微信支付V3

![微信支付V3 v1.1.2 · GPL-3.0 · 官方签名](./images/badges.png)

支持 Native、JSAPI 和 H5 收款。配置商户证书、回调和订单查询。

用于微信支付直连商户。电脑扫码选 Native，微信内选 JSAPI，微信外的手机浏览器选 H5。只开通商户已获授权的方式。

## 首次配置

在管理台打开「插件中心 → 插件市场」，安装 `wechatpay_v3` 后进入「已安装」。首次使用选 `default` 即可。「添加实例」用于再接一套独立配置，例如第二个服务商账号。新实例默认停用，凭据和启用状态单独管理。

在「已安装」中打开实例配置，填好下列参数后保存。先启用实例，再打开支付方式，最后检查订单支付和钱包充值各自的开关。

![微信支付V3配置表单示例](./images/settings.png)

截图取自小黑云财务 v0.4.2-beta.11 隔离环境，使用演示数据。密钥请在本机填写，勿发到评论或工单。

## 参数怎么填

| 参数 | 选择或建议值 | 填写说明 |
| --- | --- | --- |
| `mch_id` | 必填 | 商户平台中的直连商户号，核对与 AppID 的绑定。 |
| `app_id` | 必填 | 实际收款应用的 AppID。JSAPI 用户的 openid 必须来自同一个 AppID。 |
| `merchant_serial_no` | 必填 | 商户 API 证书序列号。不能填微信支付公钥 ID。 |
| `merchant_private_key_pem` | 必填 | 与证书配对的商户私钥，通常是 apiclient_key.pem，保留 PEM 首尾行和换行。 |
| `api_v3_key` | 必填 | 在商户平台设置的 32 字节 API v3 密钥，用于解密通知，和旧版 API 密钥不同。 |
| `wechat_public_key_id` | 成对填写 | 公钥模式复制完整公钥编号，保留 PUB_KEY_ID_ 前缀。 |
| `wechat_public_key_pem` | 成对填写 | 上项对应的微信支付公钥。仍使用平台证书的存量商户可两项一起留空，服务需能下载证书。 |
| `default_notify_url` | 通常留空 | 备用异步通知地址，由主控为订单、充值分别生成。 |
| `default_return_url` | 通常留空 | 浏览器返回的备用页面，付款结果以已验证的状态为准。 |
| `timeout_sec` | 默认 10 | 单次请求等待秒数，提交超时先查单。 |

## 让收银台显示支付方式

![微信支付V3启用后的支付方式](./images/channels.png)

1. 实例启用后，打开「支付方式」，只启用需要的渠道。若列表为空，先检查实例是否已加载、凭据格式是否正确，再刷新列表。
2. 在「平台配置 → 支付设置」分别核对订单支付与钱包充值。只启用插件，收银台仍可能只显示人工审核和余额。
3. 用测试商户分别核对一笔订单和一笔充值，检查支付状态与实际流水。页面返回成功后仍要等验签通知或查单确认。

## 使用前核对

**能跳转却不到账？**

核对回调可达性、服务器时钟、商户号以及公钥和 API v3 密钥。若只有 H5 无法调起，检查在微信登记的域名。

![微信支付V3已安装实例的功能与状态](./images/capabilities.png)

图中是更新前安装的实例，当前发布版本见页首。插件声明的能力还受服务商权限和实际配置限制。

## 通知和入账

订单与充值分别使用以下地址。将 `{provider}` 替换成表中完整的支付方式标识。

- 订单使用 `POST /api/v1/payments/notify/{provider}`
- 充值使用 `POST /api/v1/wallet/payments/notify/{provider}`

反向代理应原样转发请求体和 `Wechatpay-*` 请求头。插件验证时间戳（允许前后 5 分钟）、平台签名和密文，核对商户号、AppID、交易类型、币种及交易状态。支付成功时返回商户支付单号 `order_no`、微信交易号 `trade_no` 和订单总金额（整数分）。宿主应核对本地支付记录和金额，幂等入账后再响应 `{"code":"SUCCESS","message":"SUCCESS"}`。页面跳转和 JSAPI 调起结果均不能作为到账依据。

## 有效期、查单和原路退款

- 宿主在下单前保存唯一的 `order_no`，插件将它原样用作 `out_trade_no`。新单号为 6 至 32 位，允许数字、英文字母、下划线、短横线和星号。下单时 `trade_no` 为空，成功回调或查单后再取得微信交易号。
- `extra.expires_at` 为 Unix 秒数字符串，缺省有效期 15 分钟。H5 跳转链接仅在 5 分钟内有效，因此 H5 订单的有效期最多为 5 分钟。重新发起支付前请先查原单，避免重复支付。
- `QueryPayment` 和 `ClosePayment` 均以商户支付单号请求微信。查无此单、超时、验签失败或关单失败时不能推定订单已关闭。关单与付款同时发生时，须重新查单确认。
- `Refund` 优先使用微信交易号，缺少交易号时以商户支付单号申请原路退款。`total_amount` 为原支付总额，`amount` 为本次退款额，均为人民币整数分。每笔退款使用唯一且固定的 `refund_no`。
- 微信返回 `SUCCESS` 时退款成功，`PROCESSING` 表示仍在处理。支付查单的 `REFUND` 也不能证明退款到账。本版本不自动重试或轮询退款。处理超时、结果不明或状态异常时，请在微信支付商户平台按原退款单号核实，避免以新单号重复退款。

## 本地验证

在 `backend` 目录执行 `go test ./plugin-demo/pluginv1/payment_wechatpay_v3`。测试使用本地模拟网关和临时密钥，不需要真实商户凭据。

如需与独立网关联调，可在 `backend` 目录运行以下命令。需要 Go 1.24 或更高版本构建 [wxpay-sim](https://github.com/puppyhe/wxpay-sim/tree/29d9a3e94ac5e149f814f11e45b0d888fbbac9fb)。

```sh
simdir=$(mktemp -d)
git clone https://github.com/puppyhe/wxpay-sim.git "$simdir/src"
git -C "$simdir/src" checkout --detach 29d9a3e94ac5e149f814f11e45b0d888fbbac9fb
go -C "$simdir/src" build -o "$simdir/wxpay-sim" .
WXPAY_SIM_BIN="$simdir/wxpay-sim" go test -count=1 -v -run '^TestWXPaySim$' ./plugin-demo/pluginv1/payment_wechatpay_v3
```

测试自动创建临时商户和密钥，启动本机回调服务并开启严格验签。平台证书和微信支付公钥各跑一遍扫码、H5 和 JSAPI，检查查单、重复通知、错误签名、关单和退款。过期用例需要实际等待约 64 秒，添加 `-short` 可跳过等待。测试结束后会关闭服务并删除临时商户，下载的模拟器保留在 `$simdir`。

模拟器可以验证接口行为。正式上线前还需要用真实商户检查支付产品权限、H5 授权域名、微信内调起与公网回调。

## 相关资料

插件免费，采用 GPL-3.0-only 许可。第三方服务的费用以签约价格为准。 [操作指南](https://danvei233.github.io/xiaoheiFS/guide/plugins/payment.html)
