#!/usr/bin/env python3
"""测试发票识别"""
import base64
import json
import requests

API_KEY = "sk-sp-6b72e63b3b7d48fa88650bf5aa4ed4b3"
IMAGE_PATH = "/home/oldrain1985/.openclaw/media/inbound/8234987e-8fe7-4099-8bd3-1f6b375c3ad6.jpg"

# 编码图片
with open(IMAGE_PATH, "rb") as f:
    image_base64 = base64.b64encode(f.read()).decode("utf-8")

prompt = """请仔细分析这张发票图片，提取以下信息并以严格的 JSON 格式输出：

需要提取的字段：
- invoice_type: 发票类型
- invoice_code: 发票代码
- invoice_number: 发票号码
- issue_date: 开票日期（YYYY-MM-DD）
- amount_without_tax: 不含税金额（数字）
- tax_amount: 税额（数字）
- total_amount: 价税合计（数字）
- seller_name: 销售方名称
- seller_tax_id: 销售方税号
- buyer_name: 购买方名称
- buyer_tax_id: 购买方税号

输出严格 JSON 格式：
{
  "type": "invoice",
  "type_name": "发票",
  "confidence": 0.98,
  "amount": 总金额，
  "date": "YYYY-MM-DD",
  "merchant": "销售方名称",
  "details": {
    "invoice_type": "...",
    "invoice_code": "...",
    "invoice_number": "...",
    "issue_date": "...",
    "amount_without_tax": 0.00,
    "tax_amount": 0.00,
    "total_amount": 0.00,
    "seller_name": "...",
    "seller_tax_id": "...",
    "buyer_name": "...",
    "buyer_tax_id": "..."
  }
}"""

url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
headers = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}
payload = {
    "model": "qwen-vl-max",
    "input": {
        "messages": [{
            "role": "user",
            "content": [
                {"image": f"data:image/jpeg;base64,{image_base64}"},
                {"text": prompt}
            ]
        }]
    }
}

print("正在调用阿里百炼 Qwen-VL 识别发票...")
response = requests.post(url, headers=headers, json=payload, timeout=60)
result = response.json()

if response.status_code == 200:
    content = result["output"]["choices"][0]["message"]["content"][0]["text"]
    print("\n✅ 识别成功！\n")
    print(content)
else:
    print(f"\n❌ 识别失败：{response.status_code}")
    print(json.dumps(result, indent=2, ensure_ascii=False))
