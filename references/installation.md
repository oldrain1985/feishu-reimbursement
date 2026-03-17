# 安装与配置指南

## 前置要求

- Python 3.8+
- 飞书企业账号（管理员权限）
- 阿里百炼账号（用于 Qwen-VL）

## 步骤 1：安装依赖

```bash
cd /path/to/feishu-reimbursement

# 创建虚拟环境（推荐）
python3 -m venv venv
source venv/bin/activate

# 安装 Python 依赖
pip install dashscope requests flask reportlab
```

## 步骤 2：配置阿里百炼

1. 访问 https://dashscope.console.aliyun.com/
2. 注册/登录阿里云账号
3. 开通 **模型服务** → **Qwen-VL**
4. 创建 API Key
5. 记录 API Key（格式：`sk-xxxxxxxx`）

## 步骤 3：配置飞书开放平台

### 3.1 创建应用

1. 访问 https://open.feishu.cn/
2. 点击"创建企业自建应用"
3. 填写应用名称（如"报销助手"）
4. 选择应用类型：机器人

### 3.2 配置权限

进入"权限管理"，添加以下权限：

| 权限名称 | 权限标识 | 用途 |
|----------|----------|------|
| 发送和接收消息 | `im:message` | 接收用户图片 |
| 群聊权限 | `im:chat` | 识别聊天上下文 |
| 多维表格 | `bitable:app` | 读写报销数据 |
| 云文档 | `drive:file` | 上传原始凭据 |

### 3.3 配置事件订阅

1. 进入"事件订阅"
2. 点击"添加事件"
3. 选择 `im.message.receive_v1`
4. 填写订阅地址（你的服务器 URL）
   - 如：`https://your-domain.com/feishu/event`
5. 保存后获取 **Verification Token** 和 **Encrypt Key**

### 3.4 发布应用

1. 进入"版本管理与发布"
2. 点击"创建版本"
3. 提交审核（通常需要 1-2 个工作日）
4. 审核通过后点击"发布"

## 步骤 4：创建飞书多维表格

### 4.1 手动创建（推荐）

1. 打开飞书云文档
2. 新建 → 多维表格 → 空白表格
3. 命名为"报销管理"
4. 按以下方式配置字段：

**表 1：报销记录表**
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
| order_id | 文本 | - |
| payer | 文本 | - |
| payee | 文本 | - |
| notes | 文本 | - |
| original_image | 附件 | 最多 1 个 |
| status | 单选 | 待确认、已确认、有问题 |

**表 2：月度汇总表**
| 字段名 | 类型 | 配置 |
|--------|------|------|
| month | 日期 | YYYY-MM |
| invoice_total | 数字 | 精度 2，符号 ¥ |
| payment_total | 数字 | 精度 2，符号 ¥ |
| transfer_total | 数字 | 精度 2，符号 ¥ |
| receipt_total | 数字 | 精度 2，符号 ¥ |
| grand_total | 公式 | `invoice_total + payment_total + transfer_total + receipt_total` |
| record_count | 数字 | - |
| report_pdf | 附件 | 最多 1 个 |

5. 记录 **app_token** 和 **table_id**
   - 从 URL 获取：`https://xxx.feishu.cn/base/bascnXXX?table=tblXXX`

### 4.2 分享表格给应用

1. 点击多维表格右上角"分享"
2. 添加成员 → 搜索你的应用名称
3. 授予"可编辑"权限

## 步骤 5：配置环境变量

```bash
# 编辑 ~/.bashrc 或 ~/.zshrc
export DASHSCOPE_API_KEY="sk-xxxxxxxxxxxxxxxx"
export FEISHU_APP_ID="cli_xxxxxxxxxxxx"
export FEISHU_APP_SECRET="xxxxxxxxxxxxxxxx"
export FEISHU_ENCRYPTION_KEY="xxxxxxxx"  # 可选，事件订阅加密
export BITABLE_APP_TOKEN="bascnxxxxxxxxx"
export BITABLE_TABLE_ID="tblxxxxxxxxx"

# 生效
source ~/.bashrc
```

## 步骤 6：部署机器人服务

### 6.1 本地测试

```bash
cd /path/to/feishu-reimbursement

# 启动服务
python3 scripts/feishu_bot_handler.py --port 5000 --debug
```

### 6.2 生产部署（systemd）

创建服务文件 `/etc/systemd/system/feishu-reimbursement.service`：

```ini
[Unit]
Description=Feishu Reimbursement Bot
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/path/to/feishu-reimbursement
Environment="PATH=/path/to/venv/bin"
Environment="DASHSCOPE_API_KEY=sk-xxx"
Environment="FEISHU_APP_ID=cli_xxx"
Environment="FEISHU_APP_SECRET=xxx"
Environment="BITABLE_APP_TOKEN=bascnxxx"
Environment="BITABLE_TABLE_ID=tblxxx"
ExecStart=/path/to/venv/bin/python3 scripts/feishu_bot_handler.py --port 5000
Restart=always

[Install]
WantedBy=multi-user.target
```

启动服务：
```bash
sudo systemctl daemon-reload
sudo systemctl enable feishu-reimbursement
sudo systemctl start feishu-reimbursement
sudo systemctl status feishu-reimbursement
```

### 6.3 配置反向代理（Nginx）

```nginx
server {
    listen 443 ssl;
    server_name your-domain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location /feishu/event {
        proxy_pass http://127.0.0.1:5000/feishu/event;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 步骤 7：测试

### 7.1 测试图片识别

```bash
python3 scripts/recognize_image.py \
  --image test_invoice.jpg \
  --pretty
```

### 7.2 测试写入多维表格

```bash
python3 scripts/write_bitable.py \
  --app-token "bascnXXX" \
  --table-id "tblXXX" \
  --data '{"type":"invoice","amount":100,"date":"2024-01-15","merchant":"测试公司"}' \
  --pretty
```

### 7.3 飞书机器人测试

1. 在飞书中找到你的机器人
2. 发送一张发票图片
3. 等待识别回复

预期回复：
```
✅ 已识别：发票
💰 金额：¥100.00
📊 已记入报销记录表
```

## 步骤 8：配置定时任务（可选）

### 生成月度报销单

```bash
# 编辑 crontab
crontab -e

# 每月 1 号 9:00 自动生成上月报告
0 9 1 * * cd /path/to/feishu-reimbursement && \
  source venv/bin/activate && \
  python3 scripts/generate_monthly_report.py \
    --app-token $BITABLE_APP_TOKEN \
    --table-id $BITABLE_TABLE_ID \
    --auto \
    --output-dir /var/reports >> /var/log/reimbursement.log 2>&1
```

## 常见问题

### Q: 图片识别很慢？
A: Qwen-VL 识别通常需要 3-10 秒，取决于图片大小和网络。可以设置超时时间。

### Q: 如何修改识别阈值？
A: 编辑 `recognize_image.py` 中的 prompt，调整置信度判断逻辑。

### Q: 可以识别外币吗？
A: 当前版本主要支持人民币。如需外币，需修改 prompt 增加币种识别。

### Q: 如何导出数据？
A: 飞书多维表格支持导出 Excel/CSV，点击表格右上角"···" → "导出为"。

## 下一步

- 查看 [classification-rules.md](classification-rules.md) 了解分类规则
- 查看 [bitable-schema.md](bitable-schema.md) 了解表格设计
- 查看 [troubleshooting.md](troubleshooting.md) 故障排查
