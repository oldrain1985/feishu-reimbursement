# 飞书多维表格 Schema 设计

## 应用结构

```
报销管理应用 (bascnXXX)
├── 报销记录表 (tblRecords)
├── 月度汇总表 (tblMonthly)
└── 配置表 (tblConfig)
```

---

## 表 1：报销记录表 (reimbursement_records)

### 字段定义

| 字段名 (name) | 字段类型 (type) | 配置 (config) | 必填 | 说明 |
|---------------|-----------------|---------------|------|------|
| record_id | auto_number | {"format": "🔢000000"} | 是 | 记录 ID，格式如 000001 |
| image_type | single_select | {"options": [{"name": "发票","color":"blue"},{"name": "支付截图","color":"green"},{"name": "转账截图","color":"orange"},{"name": "收据","color":"gray"}]} | 是 | 图片分类 |
| amount | number | {"format": {"precision": 2, "symbol": "¥"}} | 是 | 金额（元） |
| transaction_date | date | {"format": "YYYY-MM-DD"} | 是 | 交易/开票日期 |
| merchant | text | {} | 是 | 商户/销售方名称 |
| tax_amount | number | {"format": {"precision": 2, "symbol": "¥"}} | 否 | 税额（仅发票） |
| invoice_code | text | {} | 否 | 发票代码（仅发票） |
| invoice_number | text | {} | 否 | 发票号码（仅发票） |
| order_id | text | {} | 否 | 订单号/交易单号 |
| payer | text | {} | 否 | 付款人 |
| payee | text | {} | 否 | 收款人 |
| notes | text | {} | 否 | 备注/识别详情 |
| original_image | attachment | {"file_count": 1} | 是 | 原始图片附件 |
| status | single_select | {"options": [{"name": "待确认","color":"yellow"},{"name": "已确认","color":"green"},{"name": "有问题","color":"red"}]} | 是 | 识别状态 |
| created_time | created_time | {} | 自动 | 创建时间 |
| updated_time | modified_time | {} | 自动 | 更新时间 |

### API 操作示例

#### 创建记录

```bash
curl -X POST "https://open.feishu.cn/open-apis/bitable/v1/apps/bascnXXX/tables/tblRecords/records" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "fields": {
      "image_type": "发票",
      "amount": 100.00,
      "transaction_date": "2024-01-15",
      "merchant": "某某公司",
      "tax_amount": 6.00,
      "invoice_code": "011001900111",
      "invoice_number": "12345678",
      "status": "待确认",
      "notes": "自动识别"
    }
  }'
```

#### 查询记录

```bash
# 查询某月所有记录
curl -X GET "https://open.feishu.cn/open-apis/bitable/v1/apps/bascnXXX/tables/tblRecords/records?filter[condition][AND][0][field_name]=transaction_date&filter[condition][AND][0][operator]=is_within&filter[condition][AND][0][value]={\"start\":\"2024-01-01\",\"end\":\"2024-01-31\"}" \
  -H "Authorization: Bearer $TOKEN"
```

#### 批量创建

```bash
# 一次最多 500 条
curl -X POST "https://open.feishu.cn/open-apis/bitable/v1/apps/bascnXXX/tables/tblRecords/records/batch_create" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "records": [
      {"fields": {...}},
      {"fields": {...}}
    ]
  }'
```

---

## 表 2：月度汇总表 (monthly_summary)

### 字段定义

| 字段名 (name) | 字段类型 (type) | 配置 | 必填 | 说明 |
|---------------|-----------------|------|------|------|
| month | date | {"format": "YYYY-MM"} | 是 | 月份 |
| invoice_total | number | {"format": {"precision": 2, "symbol": "¥"}} | 是 | 发票总额 |
| payment_total | number | {"format": {"precision": 2, "symbol": "¥"}} | 是 | 支付截图总额 |
| transfer_total | number | {"format": {"precision": 2, "symbol": "¥"}} | 是 | 转账截图总额 |
| receipt_total | number | {"format": {"precision": 2, "symbol": "¥"}} | 是 | 收据总额 |
| grand_total | formula | "invoice_total + payment_total + transfer_total + receipt_total" | 自动 | 总计 |
| record_count | number | {} | 是 | 记录数 |
| report_pdf | attachment | {"file_count": 1} | 否 | 报销单 PDF |
| generated_at | created_time | {} | 自动 | 生成时间 |

### 汇总公式

```javascript
// 月度汇总计算逻辑
invoice_total = SUM(报销记录表 WHERE image_type="发票" AND MONTH(transaction_date)=当前月)
payment_total = SUM(报销记录表 WHERE image_type="支付截图" AND MONTH(transaction_date)=当前月)
transfer_total = SUM(报销记录表 WHERE image_type="转账截图" AND MONTH(transaction_date)=当前月)
receipt_total = SUM(报销记录表 WHERE image_type="收据" AND MONTH(transaction_date)=当前月)
record_count = COUNT(报销记录表 WHERE MONTH(transaction_date)=当前月)
```

---

## 表 3：配置表 (config)

### 字段定义

| 字段名 | 类型 | 说明 | 示例值 |
|--------|------|------|--------|
| config_key | text | 配置键 | dashscope_api_key |
| config_value | text | 配置值 | sk-xxx |
| description | text | 说明 | 阿里百炼 API Key |
| updated_at | modified_time | 更新时间 | 自动 |

### 常用配置项

| config_key | 说明 |
|------------|------|
| dashscope_api_key | 阿里百炼 API Key |
| feishu_app_id | 飞书应用 ID |
| feishu_app_secret | 飞书应用密钥 |
| auto_confirm_threshold | 自动确认置信度阈值 | 0.9 |
| amount_alert_threshold | 金额告警阈值 | 1000 |
| pdf_output_path | PDF 输出路径 | /tmp/reports |

---

## 创建多维表格应用

### 方法 1：手动创建（推荐首次使用）

1. 打开飞书，进入云文档
2. 点击"新建" → "多维表格"
3. 选择"从模板创建"或"空白表格"
4. 按上述 Schema 添加字段
5. 记录 app_token（URL 中的 bascnXXX）

### 方法 2：API 创建

```bash
# 创建应用
curl -X POST "https://open.feishu.cn/open-apis/bitable/v1/apps" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "报销管理",
    "folder_token": "fldcnXXX"
  }'

# 创建表
curl -X POST "https://open.feishu.cn/open-apis/bitable/v1/apps/bascnXXX/tables" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "报销记录表",
    "fields": [...]
  }'
```

---

## 字段类型参考

| type | 说明 | config 示例 |
|------|------|-------------|
| text | 文本 | `{}` |
| number | 数字 | `{"format": {"precision": 2}}` |
| date | 日期 | `{"format": "YYYY-MM-DD"}` |
| single_select | 单选 | `{"options": [{"name": "选项 1","color":"blue"}]}` |
| attachment | 附件 | `{"file_count": 1}` |
| formula | 公式 | `{"expression": "field1 + field2"}` |
| auto_number | 自动编号 | `{"format": "🔢000000"}` |
| created_time | 创建时间 | `{}` |
| modified_time | 修改时间 | `{}` |

---

## 最佳实践

1. **字段命名** - 使用英文 snake_case，显示名称用中文
2. **索引优化** - 对 transaction_date、image_type 建立筛选索引
3. **权限控制** - 设置仅创建者可编辑自己的记录
4. **自动化** - 使用飞书自动化规则实现状态流转
5. **备份** - 定期导出表格数据备份
