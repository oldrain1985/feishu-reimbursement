# 飞书报销助手 - 配置清单

## ✅ 已完成
- [x] 技能代码创建
- [x] 发票识别逻辑
- [x] 多维表格 Schema 设计

## ⏳ 需要你手动配置

### 1. 阿里百炼 API Key
- [ ] 访问：https://dashscope.console.aliyun.com/apiKey
- [ ] 创建或复制 API Key（格式：`sk-xxxxxxxx`）
- [ ] 确认开通了 Qwen-VL 服务
- [ ] 当前状态：❌ Key 无效，需要重新获取

### 2. 飞书开放平台应用

#### 2.1 创建应用
- [ ] 访问：https://open.feishu.cn/
- [ ] 点击"创建企业自建应用"
- [ ] 应用名称：报销助手
- [ ] 应用类型：机器人
- [ ] 记录 App ID（格式：`cli_xxxxxxxxxxxx`）
- [ ] 记录 App Secret（点击"查看"复制）

#### 2.2 配置权限
进入"权限管理"，添加以下权限：
- [ ] `im:message` - 发送和接收消息
- [ ] `im:chat` - 群聊权限
- [ ] `bitable:app` - 多维表格
- [ ] `drive:file` - 云文档

#### 2.3 事件订阅
- [ ] 进入"事件订阅"
- [ ] 添加事件：`im.message.receive_v1`
- [ ] 订阅 URL：（需要你的服务器地址，本地测试可用 ngrok）
- [ ] 记录 Verification Token
- [ ] 记录 Encrypt Key（可选）

#### 2.4 发布应用
- [ ] 创建版本
- [ ] 提交审核
- [ ] 审核通过后发布

### 3. 飞书多维表格

#### 3.1 创建表格
- [ ] 打开飞书云文档
- [ ] 新建 → 多维表格 → 空白表格
- [ ] 命名：报销管理

#### 3.2 配置字段（报销记录表）

| 字段名 | 类型 | 配置 |
|--------|------|------|
| record_id | 自动编号 | 格式 🔢000000 |
| image_type | 单选 | 发票、支付截图、转账截图、收据 |
| amount | 数字 | 精度 2，符号 ¥ |
| transaction_date | 日期 | YYYY-MM-DD |
| merchant | 文本 | - |
| tax_amount | 数字 | 精度 2，符号 ¥ |
| invoice_code | 文本 | - |
| invoice_number | 文本 | - |
| status | 单选 | 待确认、已确认、有问题 |
| original_image | 附件 | 最多 1 个 |
| notes | 文本 | - |
| created_time | 创建时间 | 自动 |

#### 3.3 记录 Token
- [ ] 从 URL 复制 app_token：`https://xxx.feishu.cn/base/bascnXXX?table=tblXXX`
  - app_token: `bascnXXXXXXXXX`
  - table_id: `tblXXXXXXXXX`

#### 3.4 分享表格给应用
- [ ] 点击表格右上角"分享"
- [ ] 添加成员 → 搜索"报销助手"
- [ ] 授予"可编辑"权限

### 4. 环境变量配置

创建 `~/.openclaw/workspace/skills/feishu-reimbursement/.env`：

```bash
DASHSCOPE_API_KEY="sk-xxxxxxxxxxxxxxxx"
FEISHU_APP_ID="cli_xxxxxxxxxxxx"
FEISHU_APP_SECRET="xxxxxxxxxxxxxxxx"
BITABLE_APP_TOKEN="bascnxxxxxxxxx"
BITABLE_TABLE_ID="tblxxxxxxxxx"
```

### 5. 测试

```bash
# 测试识别
python3 test_recognition.py

# 测试写入
python3 scripts/write_bitable.py \
  --app-token "bascnXXX" \
  --table-id "tblXXX" \
  --data '{"type":"invoice","amount":280,"date":"2025-01-24","merchant":"测试公司"}'
```

---

## 📊 当前进度

| 步骤 | 状态 | 说明 |
|------|------|------|
| 技能代码 | ✅ 完成 | 所有脚本已创建 |
| API Key | ❌ 无效 | 需要重新获取正确的 Key |
| 飞书应用 | ⏳ 待配置 | 需要手动创建 |
| 多维表格 | ⏳ 待配置 | 需要手动创建 |
| 测试 | ⏳ 等待 | 配置完成后测试 |

---

## 🎯 下一步行动

**优先级 1：获取正确的阿里百炼 API Key**
1. 访问 https://dashscope.console.aliyun.com/apiKey
2. 创建新的 API Key
3. 确认开通 Qwen-VL 服务
4. 复制完整的 Key（`sk-` 开头）

**优先级 2：创建飞书多维表格**（可以先做这个，不需要审核）
1. 按上述步骤创建表格
2. 配置字段
3. 分享给我（我可以帮你写入测试数据）

**优先级 3：创建飞书应用**（需要时间审核）
1. 创建应用
2. 配置权限
3. 提交审核（1-2 工作日）

---

**你想先做哪个？我可以：**
- A. 等你获取正确的 API Key 后测试识别
- B. 先帮你设计多维表格的详细字段（你可以手动创建）
- C. 提供飞书应用创建的详细截图指引
