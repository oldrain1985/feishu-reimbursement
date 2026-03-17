---
name: feishu-reimbursement
description: |
  飞书报销助手 - 自动识别发票/支付截图/转账截图/收据，分类整理并生成报销单。
  使用阿里百炼 Qwen-VL 进行 OCR 识别，飞书多维表格存储数据。
  触发场景：飞书机器人收到图片消息时自动处理。
---

# 飞书报销助手 (Feishu Reimbursement Assistant)

## 核心功能

1. **智能识别** - 使用阿里百炼 Qwen-VL 识别图片中的关键信息
2. **自动分类** - 区分发票、支付截图、转账截图、收据
3. **结构化存储** - 写入飞书多维表格 (Bitable)
4. **月度汇总** - 自动生成月度报销单和凭据 PDF
5. **邮箱自动检测** - 自动监控邮箱，识别发票邮件并处理

## 工作流程

```
用户发送图片 → 飞书机器人接收 → Qwen-VL 识别 → 分类 → 写入多维表格 → 生成月度报表
```

## 配置要求

### 环境变量

```bash
# 阿里百炼 API Key
export DASHSCOPE_API_KEY="your-dashscope-api-key"

# 飞书应用凭证 (从飞书开放平台获取)
export FEISHU_APP_ID="cli_xxx"
export FEISHU_APP_SECRET="xxx"
```

### 飞书开放平台配置

1. 创建企业自建应用
2. 开通以下权限：
   - `im:message` - 接收消息
   - `im:chat` - 机器人会话
   - `bitable:app` - 多维表格操作
   - `drive:file` - 文件上传（用于 PDF 生成）
3. 配置事件订阅：
   - 订阅 `im.message.receive_v1` 事件
   - 订阅 URL 指向你的机器人服务端点

## 图片分类规则

详见 [references/classification-rules.md](references/classification-rules.md)

| 类型 | 特征 | 提取字段 |
|------|------|----------|
| **发票** | 发票代码、发票号码、税局监制章 | 金额、税额、开票日期、销售方、购买方、商品明细 |
| **支付截图** | 微信/支付宝支付成功页面 | 金额、支付时间、商户名称、订单号 |
| **转账截图** | 银行/微信/支付宝转账记录 | 金额、转账时间、收款人、付款人 |
| **收据** | 商户手写/打印收据 | 金额、日期、商户名称、商品/服务 |

## 多维表格 Schema

详见 [references/bitable-schema.md](references/bitable-schema.md)

### 主表：报销记录 (reimbursement_records)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| 记录 ID | 自动编号 | 唯一标识 |
| 图片类型 | 单选 | 发票/支付截图/转账截图/收据 |
| 金额 | 数字 | 报销金额（元） |
| 日期 | 日期 | 交易/开票日期 |
| 商户/销售方 | 文本 | 对方名称 |
| 备注 | 文本 | 自动识别的备注信息 |
| 原始图片 | 附件 | 上传的原始截图 |
| 识别状态 | 单选 | 待确认/已确认/有问题 |
| 创建时间 | 创建时间 | 记录创建时间 |

### 汇总表：月度报销 (monthly_summary)

| 字段名 | 类型 | 说明 |
|--------|------|------|
| 月份 | 日期 | YYYY-MM |
| 发票总额 | 数字 | 发票类金额合计 |
| 支付截图总额 | 数字 | 支付截图类金额合计 |
| 转账截图总额 | 数字 | 转账截图类金额合计 |
| 收据总额 | 数字 | 收据类金额合计 |
| 总计 | 数字 | 所有类型合计 |
| 记录数 | 数字 | 当月记录总数 |
| 报销单 PDF | 附件 | 生成的月度报销单 PDF |

## 使用脚本

### 识别图片

```bash
python3 scripts/recognize_image.py --image /path/to/image.jpg
```

输出 JSON 格式：
```json
{
  "type": "invoice",
  "amount": 100.00,
  "date": "2024-01-15",
  "merchant": "某某公司",
  "confidence": 0.95,
  "raw_text": "识别的原始文本..."
}
```

### 写入多维表格

```bash
python3 scripts/write_bitable.py \
  --app_token "bascnXXX" \
  --table_id "tblXXX" \
  --data '{"type":"invoice","amount":100,"date":"2024-01-15"}'
```

### 生成月度报销单

```bash
python3 scripts/generate_monthly_report.py \
  --app_token "bascnXXX" \
  --year 2024 \
  --month 1
```

## 飞书机器人事件处理

当机器人收到消息时：

1. 解析消息中的图片附件
2. 下载图片到临时目录
3. 调用 `recognize_image.py` 识别
4. 根据分类调用 `write_bitable.py` 写入
5. 回复用户确认消息

示例回复：
```
✅ 已识别：增值税电子发票
💰 金额：¥100.00
📅 日期：2024-01-15
🏪 商户：某某公司
📊 已记入报销记录表
```

## 定时任务

建议配置以下定时任务：

### 每月初生成上月报销单

```bash
# 每月 1 号 9:00 执行
0 9 1 * * python3 scripts/generate_monthly_report.py --auto
```

### 每周提醒未确认记录

```bash
# 每周一 10:00 执行
0 10 * * 1 python3 scripts/remind_pending.py
```

## 安全注意事项

1. **敏感信息处理** - 识别后的图片如包含敏感信息，建议自动删除
2. **人工确认环节** - 所有自动识别的记录默认状态为"待确认"
3. **金额阈值告警** - 单笔超过设定阈值时发送通知
4. **重复检测** - ✅ 已启用，自动阻止重复发票和相似记录

## 故障排查

详见 [references/troubleshooting.md](references/troubleshooting.md)

### 常见问题

1. **识别准确率低** - 检查图片清晰度，Qwen-VL 对模糊图片效果较差
2. **多维表格写入失败** - 检查 app_token 和字段名是否匹配
3. **机器人收不到消息** - 检查事件订阅配置和权限

## 扩展建议

- 对接公司财务系统 API
- 支持批量导入历史截图
- 添加预算预警功能
- 支持多币种识别
