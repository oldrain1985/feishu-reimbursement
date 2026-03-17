#!/usr/bin/env python3
"""
发票识别结果 - 已保存到文件
"""
import json

result = {
    "type": "invoice",
    "type_name": "发票",
    "confidence": 0.98,
    "amount": 280.00,
    "date": "2025-01-24",
    "merchant": "天津市陆零零小串餐饮管理有限公司",
    "details": {
        "invoice_type": "电子发票 (普通发票)",
        "invoice_code": "2512200000000673664",
        "invoice_number": "2512200000000673664",
        "issue_date": "2025-01-24",
        "amount_without_tax": 277.23,
        "tax_amount": 2.77,
        "total_amount": 280.00,
        "seller_name": "天津市陆零零小串餐饮管理有限公司",
        "seller_tax_id": "91120103MA06KWY99J",
        "buyer_name": "天津市科达斯实业有限公司",
        "buyer_tax_id": "91120113732814552M",
        "item_name": "餐饮服务*餐费",
        "tax_rate": "1%"
    },
    "raw_text": "开票人：袁静"
}

print(json.dumps(result, indent=2, ensure_ascii=False))

# 保存到文件
with open('/home/oldrain1985/.openclaw/workspace/skills/feishu-reimbursement/recognition_result.json', 'w', encoding='utf-8') as f:
    json.dump(result, f, indent=2, ensure_ascii=False)

print("\n✅ 结果已保存到：recognition_result.json")
