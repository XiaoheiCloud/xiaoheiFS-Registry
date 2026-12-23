# 芒竹云实名认证

![芒竹云实名认证 v1.0.2 · GPL-3.0 · 官方签名](./images/badges.png)

对接芒竹云实名服务，配置应用接口后核对核验结果及计费。

先确认芒竹云账户已开通哪种核验。姓名和证件号用二要素，需要核对手机号时用三要素，需要用户拍摄人脸时用面容认证。

## 首次配置

在管理台打开「插件中心 → 插件市场」，安装 `mangzhu_realname` 后进入「已安装」。首次使用选 `default` 即可。「添加实例」用于再接一套独立配置，例如第二个服务商账号。新实例默认停用，凭据和启用状态单独管理。

在「已安装」中保存凭据并启用实例，再到「实名供应商」和「实名认证配置」核对使用的供应商与认证场景。先征得测试人的同意，完成一次认证后在认证记录中核对最终结果。请勿公开证件、人脸或认证链接。

![芒竹云实名认证配置表单示例](./images/settings.png)

截图取自小黑云财务 v0.4.2-beta.11 隔离环境，使用演示数据。密钥请在本机填写，勿发到评论或工单。

## 参数怎么填

| 参数 | 选择或建议值 | 填写说明 |
| --- | --- | --- |
| `base_url` | 默认官方地址 | 通常保留 https://e.mangzhuyun.cn。只有服务商确认变更时才改。 |
| `api_key` | 必填 | 芒竹云控制台分配的接口密钥，核对服务权限与余额。 |
| `auth_mode` | 默认 three_factor | 二要素填 two_factor，三要素填 three_factor，面容填 face。 |
| `face_provider` | 面容模式 | 按开通服务填 baidu 或 wechat。非面容模式不依赖该项。 |
| `callback_url` | 按需 | 面容认证完成后返回的 HTTPS 地址。发起请求提供的地址可覆盖它。 |
| `timeout_sec` | 默认 10 | 接口请求等待秒数，不限制用户拍摄时间。 |

## 使用前核对

**三要素一直失败？**

确认请求同时提供姓名、证件号和本人手机号。面容模式先跳转，状态待处理时继续查询，不要直接标记通过。

![芒竹云实名认证已安装实例的功能与状态](./images/capabilities.png)

图中是更新前安装的实例，当前发布版本见页首。插件声明的能力还受服务商权限和实际配置限制。

## Start 参数约定

- 通用必填：`params.name`、`params.id_number`
- 三要素：额外传 `params.mobile`（兼容 `params.phone`）
- 面容流程：可传 `params.callback_url`

## 状态说明

- 同步模式（二要素/三要素）：
  - `Start` 会调用上游并缓存结果，返回 `next_step=query_result`
  - `QueryResult` 返回 `VERIFIED` 或 `FAILED`
- 面容模式（百度/微信）：
  - `Start` 返回 `url` 与 `token`，`next_step=redirect`
  - `QueryResult` 返回 `PENDING`/`VERIFIED`/`FAILED`

## 相关资料

插件免费，采用 GPL-3.0-only 许可。第三方服务的费用以签约价格为准。 [操作指南](https://danvei233.github.io/xiaoheiFS/guide/plugins/identity.html)
