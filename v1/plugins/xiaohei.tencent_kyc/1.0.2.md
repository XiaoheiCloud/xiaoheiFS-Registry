# 腾讯云人脸核身

![腾讯云人脸核身 v1.0.2 · GPL-3.0 · 官方签名](./images/badges.png)

通过腾讯云 FaceID 创建核身流程，查询用户完成状态。需开通核身服务。

在腾讯云人脸核身控制台创建核身规则，记录规则编号。确保应用已配置好回跳域名和服务授权。

## 首次配置

在管理台打开「插件中心 → 插件市场」，安装 `tencent_kyc` 后进入「已安装」。首次使用选 `default` 即可。「添加实例」用于再接一套独立配置，例如第二个服务商账号。新实例默认停用，凭据和启用状态单独管理。

在「已安装」中保存凭据并启用实例，再到「实名供应商」和「实名认证配置」核对使用的供应商与认证场景。先征得测试人的同意，完成一次认证后在认证记录中核对最终结果。请勿公开证件、人脸或认证链接。

![腾讯云人脸核身配置表单示例](./images/settings.png)

截图取自小黑云财务 v0.4.2-beta.11 隔离环境，使用演示数据。密钥请在本机填写，勿发到评论或工单。

## 参数怎么填

| 参数 | 选择或建议值 | 填写说明 |
| --- | --- | --- |
| `secret_id` | 必填 | 有 FaceID 发起和查询权限的腾讯云子账号 SecretId。 |
| `secret_key` | 必填 | 和上项配套的 SecretKey，不能填成应用密钥。 |
| `rule_id` | 必填 | 核身控制台的 RuleId。按实际字符串复制，保留可能的前导零。 |
| `region` | 默认 ap-guangzhou | 按服务支持的地域填写。服务未明确指定时保留默认值。 |
| `timeout_sec` | 默认 10 | 发起或查询的单次请求等待秒数。 |

## 使用前核对

**跳转回来仍显示处理中？**

发起 DetectAuth 后会得到 BizToken 和认证链接。用本次 BizToken 查询 GetDetectInfo，检查规则与回跳配置。打开页面本身不能作为通过依据。

![腾讯云人脸核身已安装实例的功能与状态](./images/capabilities.png)

图中是更新前安装的实例，当前发布版本见页首。插件声明的能力还受服务商权限和实际配置限制。

## Start / QueryResult 约定

- `Start` 需要 `params.name` 与 `params.id_number`，可选：
  - `redirect_url`：完成后跳转 URL
  - `extra`：回传透传字段
  - `image_base64`：可选（具体能力取决于 RuleId 配置）
- `Start` 返回 token 为 `BizToken`，并返回 `url`（H5 认证地址）。

## 相关资料

插件免费，采用 GPL-3.0-only 许可。第三方服务的费用以签约价格为准。 [操作指南](https://danvei233.github.io/xiaoheiFS/guide/plugins/identity.html)
