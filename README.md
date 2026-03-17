# 飞书报销助手 (Feishu Reimbursement Assistant)

自动识别发票/支付截图/转账截图/收据，分类整理并生成报销单。

## 核心功能

- 🤖 智能识别 - 使用阿里百炼 Qwen-VL 进行 OCR 识别
- 📊 自动分类 - 区分发票、支付截图、转账截图、收据
- 🗃️ 结构化存储 - 写入飞书多维表格
- 📈 月度汇总 - 自动生成月度报销单
- 📧 邮箱监控 - 自动检测发票邮件

## 快速开始

### 1. 安装依赖

```bash
pip3 install -r requirements.txt
```

### 2. 配置环境变量

```bash
# 阿里百炼 API Key
export DASHSCOPE_API_KEY="your-dashscope-api-key"

# 飞书应用凭证
export FEISHU_APP_ID="your-app-id"
export FEISHU_APP_SECRET="your-app-secret"

# 邮箱配置（可选）
export EMAIL_ADDRESS="your-email@163.com"
export EMAIL_PASSWORD="your-auth-code"
```

### 3. 运行测试

```bash
python3 scripts/recognize_image.py --image /path/to/invoice.jpg
```

## 目录结构

```
├── SKILL.md                 # 技能说明
├── requirements.txt         # Python 依赖
├── scripts/                 # Python 脚本
│   ├── recognize_image.py   # 图片识别
│   ├── write_bitable.py     # 写入表格
│   ├── generate_monthly_report.py  # 月度报告
│   └── email_monitor.py     # 邮箱监控
├── references/              # 参考文档
│   ├── bitable-schema.md    # 表格 Schema
│   ├── classification-rules.md  # 分类规则
│   └── troubleshooting.md   # 故障排查
└── README.md                # 本文件
```

## 详细文档

- [技能说明](SKILL.md)
- [安装指南](references/installation.md)
- [故障排查](references/troubleshooting.md)

## License

MIT
