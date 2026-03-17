#!/usr/bin/env python3
"""
简化版发票识别 - 直接使用 HTTP 调用阿里百炼 API
只需要 requests 库
"""

import argparse
import base64
import json
import os
import sys

try:
    import requests
except ImportError:
    print("错误：请先安装 requests: pip install requests")
    sys.exit(1)


def encode_image_to_base64(image_path: str) -> str:
    """将图片编码为 base64"""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def recognize_with_qwen_vl(image_path: str, api_key: str) -> dict:
    """
    使用 Qwen-VL 识别发票
    直接调用阿里百炼 API
    """
    # 编码图片
    image_base64 = encode_image_to_base64(image_path)
    
    # 构建提示词
    prompt = """请仔细分析这张发票图片，提取以下信息并以严格的 JSON 格式输出：

需要提取的字段：
- invoice_type: 发票类型（增值税电子普通发票/增值税普通发票/增值税专用发票等）
- invoice_code: 发票代码（10-12 位数字）
- invoice_number: 发票号码（8 位数字）
- issue_date: 开票日期（YYYY-MM-DD 格式）
- amount_without_tax: 金额/不含税金额（数字）
- tax_amount: 税额（数字）
- total_amount: 价税合计/总金额（数字）
- seller_name: 销售方名称
- seller_tax_id: 销售方纳税人识别号
- buyer_name: 购买方名称
- buyer_tax_id: 购买方纳税人识别号
- items: 商品明细列表，每项包含 name（名称）, amount（金额）

输出格式（严格 JSON，不要任何其他文字）：
{
  "type": "invoice",
  "type_name": "发票",
  "confidence": 0.95,
  "amount": 总金额数字，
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
    "buyer_tax_id": "...",
    "items": []
  },
  "raw_text": "识别到的所有文字"
}"""

    # 阿里百炼 API
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
    
    headers = {
        "Authorization": f"Bearer {api_key}",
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
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        result = response.json()
        
        if response.status_code != 200:
            return {
                "error": f"API 调用失败：{response.status_code}",
                "details": result
            }
        
        # 解析响应
        output = result.get("output", {})
        choices = output.get("choices", [])
        
        if not choices:
            return {"error": "API 返回空结果", "raw_response": result}
        
        content = choices[0].get("message", {}).get("content", [])
        if not content:
            return {"error": "API 返回空内容", "raw_response": result}
        
        response_text = content[0].get("text", "")
        
        # 提取 JSON（处理可能的 markdown 包裹）
        response_text = response_text.strip()
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()
        
        parsed = json.loads(response_text)
        return parsed
        
    except requests.exceptions.RequestException as e:
        return {"error": f"网络请求失败：{str(e)}"}
    except json.JSONDecodeError as e:
        return {"error": f"JSON 解析失败：{str(e)}", "raw_response": response_text if 'response_text' in dir() else "N/A"}


def main():
    parser = argparse.ArgumentParser(description="识别发票（简化版）")
    parser.add_argument("--image", "-i", required=True, help="图片路径")
    parser.add_argument("--api-key", "-k", required=True, help="阿里百炼 API Key")
    parser.add_argument("--output", "-o", help="输出文件路径")
    parser.add_argument("--pretty", "-p", action="store_true", help="美化输出")
    
    args = parser.parse_args()
    
    if not os.path.exists(args.image):
        print(json.dumps({"error": f"图片文件不存在：{args.image}"}, ensure_ascii=False))
        sys.exit(1)
    
    result = recognize_with_qwen_vl(args.image, args.api_key)
    
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2 if args.pretty else None)
        print(f"结果已保存到：{args.output}")
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    
    if "error" in result:
        sys.exit(1)


if __name__ == "__main__":
    main()
