# 凭证标记系统 (Voucher ID System)

## 概述

为每张原始凭证生成唯一标记，实现：
- ✅ 本地存储原始图片
- ✅ 飞书云盘备份（"原始凭证"字段）
- ✅ 多维表格记录标记
- ✅ 智能打印（优先云盘，其次本地）

## 凭证 ID 格式

```
RP{YYYYMMDDHHMMSS}_{随机 4 位}
```

示例：`RP20260315151100_A7B3`

- `RP` = Reimbursement Proof（报销凭证）
- `20260315151100` = 2026 年 03 月 15 日 15:11:00
- `A7B3` = 4 位随机数（避免同秒冲突）

## 存储结构

### 本地存储
```
~/.openclaw/workspace/reimbursement-vouchers/
├── 2026/
│   ├── 03/
│   │   ├── RP20260315151100_A7B3.jpg
│   │   └── RP20260315151200_B8C4.png
│   └── 04/
└── index.json (可选索引)
```

### 飞书云盘
- 上传到飞书云盘
- 关联到多维表格"原始凭证"字段
- 文件 token 存储在表格中

## 多维表格字段

| 字段名 | 类型 | 说明 |
|--------|------|------|
| 凭证 ID | text | 唯一凭证标记（如 RP20260315151100_A7B3） |
| 本地路径 | text | 相对路径（如 2026/03/RP20260315151100_A7B3.jpg） |
| 原始凭证 | 附件 | 飞书云盘附件（优先使用） |

## 工作流程

### 1. 收到图片 → 自动处理

```
用户发送图片
    ↓
生成凭证 ID (RP20260315151100_A7B3)
    ↓
保存本地 (~/.openclaw/workspace/reimbursement-vouchers/2026/03/)
    ↓
上传飞书云盘 → "原始凭证"字段
    ↓
OCR 识别
    ↓
写入多维表格（含凭证 ID、本地路径、原始凭证）
    ↓
回复用户确认
```

### 2. 打印凭证（智能选择源）

```
请求打印凭证 ID
    ↓
查询多维表格记录
    ↓
检查"原始凭证"字段是否有云盘附件？
    ├─ 是 → 下载云盘文件 → 打印 → 清理临时文件
    └─ 否 → 查找本地文件 → 打印
```

## 使用脚本

### voucher_manager.py - 凭证管理

```bash
# 生成新凭证 ID 并保存图片
python3 scripts/voucher_manager.py generate --image /path/to/image.jpg

# 查找凭证
python3 scripts/voucher_manager.py find --id RP20260315151100_A7B3

# 打印凭证（仅本地）
python3 scripts/voucher_manager.py print --id RP20260315151100_A7B3 --copies 2

# 列出所有凭证
python3 scripts/voucher_manager.py list --year 2026 --month 03
```

### retrieve_and_print.py - 智能检索与打印

```bash
# 搜索记录
python3 scripts/retrieve_and_print.py search \
  --app-token bascnXXX \
  --table-id tblRecords \
  --app-id cli_xxx \
  --app-secret xxx \
  --voucher-id "RP20260315*"

# 打印凭证（智能选择源：优先云盘，其次本地）
python3 scripts/retrieve_and_print.py print \
  --voucher-id RP20260315151100_A7B3 \
  --copies 2 \
  --app-token bascnXXX \
  --table-id tblRecords \
  --app-id cli_xxx \
  --app-secret xxx \
  --pretty

# 列出带凭证的记录（显示源）
python3 scripts/retrieve_and_print.py list \
  --app-token bascnXXX \
  --table-id tblRecords \
  --app-id cli_xxx \
  --app-secret xxx \
  --year 2026 \
  --month 03 \
  --pretty
```

### write_bitable_v2.py - 写入表格（完整功能）

```bash
python3 scripts/write_bitable_v2.py \
  --app-token bascnXXX \
  --table-id tblRecords \
  --data '{"type":"invoice","amount":100,"date":"2026-03-15"}' \
  --image /path/to/image.jpg \
  --app-id cli_xxx \
  --app-secret xxx \
  --pretty
```

输出示例：
```json
{
  "success": true,
  "record_id": "recXXX",
  "fields": {
    "凭证 ID": "RP20260315151100_A7B3",
    "本地路径": "2026/03/RP20260315151100_A7B3.jpg",
    "原始凭证": [{"file_token": "KXYM...", "name": "image.jpg"}]
  },
  "cloud_upload": {"success": true, "file_token": "KXYM..."},
  "local_voucher": {"voucher_id": "RP20260315151100_A7B3"}
}
```

## 打印源选择逻辑

### 优先级
1. **飞书云盘**（"原始凭证"字段）- 首选
2. **本地文件**（`~/.openclaw/workspace/reimbursement-vouchers/`）- 备选

### 自动选择
```bash
# 自动选择（默认）
python3 scripts/retrieve_and_print.py print -v RP20260315151100_A7B3

# 强制使用云盘
python3 scripts/retrieve_and_print.py print -v RP20260315151100_A7B3 -s cloud

# 强制使用本地
python3 scripts/retrieve_and_print.py print -v RP20260315151100_A7B3 -s local
```

## 完整示例

### 场景 1：新图片处理
```bash
# 1. 发送图片给飞书机器人
# 2. 自动处理：
#    - 生成凭证 ID: RP20260315153000_ABCD
#    - 保存本地：2026/03/RP20260315153000_ABCD.jpg
#    - 上传云盘：file_token=KXYM...
#    - 写入表格：凭证 ID + 本地路径 + 原始凭证
```

### 场景 2：打印凭证
```bash
# 查询记录
python3 scripts/retrieve_and_print.py search \
  -a JN4CbZX0jaXRIjsBPBLcjMkNnog \
  -t tblbjzVa4ehgVGpK \
  --app-id cli_a925649eb9b15cc2 \
  --app-secret fMwWuDxnYkUu7zhYsX1fWcKoNrF7cyhz \
  -v "RP20260315*" \
  -p

# 打印（自动选择源）
python3 scripts/retrieve_and_print.py print \
  -v RP20260315153000_ABCD \
  -a JN4CbZX0jaXRIjsBPBLcjMkNnog \
  -t tblbjzVa4ehgVGpK \
  --app-id cli_a925649eb9b15cc2 \
  --app-secret fMwWuDxnYkUu7zhYsX1fWcKoNrF7cyhz \
  -n 2 \
  -p
```

### 场景 3：批量打印月度凭证
```bash
#!/bin/bash
# print_monthly.sh

YEAR="2026"
MONTH="03"
APP_TOKEN="JN4CbZX0jaXRIjsBPBLcjMkNnog"
TABLE_ID="tblbjzVa4ehgVGpK"
APP_ID="cli_a925649eb9b15cc2"
APP_SECRET="fMwWuDxnYkUu7zhYsX1fWcKoNrF7cyhz"

# 获取当月所有凭证
RECORDS=$(python3 scripts/retrieve_and_print.py list \
  -a $APP_TOKEN -t $TABLE_ID \
  --app-id $APP_ID --app-secret $APP_SECRET \
  -y $YEAR -m $MONTH -p)

# 提取凭证 ID 并逐个打印
echo "$RECORDS" | python3 -c "
import sys, json
data = json.load(sys.stdin)
for r in data.get('records', []):
    print(f\"打印：{r['voucher_id']} (源：{r['source']})\")
" | while read line; do
    VOUCHER_ID=$(echo "$line" | cut -d' ' -f2)
    python3 scripts/retrieve_and_print.py print \
      -v $VOUCHER_ID \
      -a $APP_TOKEN -t $TABLE_ID \
      --app-id $APP_ID --app-secret $APP_SECRET
done
```

## API 调用示例

### 查询凭证源状态
```bash
curl -X GET "https://open.feishu.cn/open-apis/bitable/v1/apps/bascnXXX/tables/tblRecords/records?filter[condition][AND][0][field_name]=凭证 ID&filter[condition][AND][0][operator]=is&filter[condition][AND][0][value]=RP20260315151100_A7B3" \
  -H "Authorization: Bearer TOKEN" | jq '.data.items[0].fields | {原始凭证，本地路径}'
```

### 检查本地文件
```bash
python3 scripts/voucher_manager.py find --id RP20260315151100_A7B3
```

## 优势

| 特性 | 说明 |
|------|------|
| **双重备份** | 本地 + 云盘，永不丢失 |
| **智能打印** | 自动选择最佳源 |
| **可追溯** | 唯一 ID，完整审计链 |
| **高效检索** | 凭证 ID 快速定位 |
| **容错机制** | 云盘失败自动降级到本地 |

## 故障排查

### 云盘上传失败
```bash
# 检查日志
tail /tmp/reimbursement.log

# 本地文件仍可用，不影响打印
python3 scripts/voucher_manager.py print --id RP20260315151100_A7B3
```

### 打印失败
```bash
# 检查打印机状态
lpstat -p

# 测试打印
echo "Test" | lp

# 检查凭证源
python3 scripts/retrieve_and_print.py search \
  -a APP_TOKEN -t TABLE_ID \
  --app-id ID --app-secret SECRET \
  -v RP20260315151100_A7B3 -p
```

### 清理临时文件
```bash
# 手动清理
rm -rf /tmp/feishu_voucher_*

# 或运行清理命令
python3 scripts/retrieve_and_print.py cleanup
```

---

*最后更新：2026-03-15*
