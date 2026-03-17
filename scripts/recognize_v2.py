#!/usr/bin/env python3
"""
发票/凭证图片识别脚本（增强版）
使用阿里百炼 Qwen-VL 进行 OCR 和语义识别
支持：发票、微信支付截图、支付宝支付截图、收据
"""

import argparse
import base64
import json
import os
import sys
from pathlib import Path

try:
    import requests
except ImportError:
    print("错误：请先安装 requests: pip install requests")
    sys.exit(1)

# 导入分类引擎
from classify_expense import classify_expense


def encode_image_to_base64(image_path: str) -> str:
    """将图片编码为 base64"""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def recognize_with_qwen_vl(image_path: str, api_key: str) -> dict:
    """
    使用 Qwen-VL 识别图片
    直接调用阿里百炼 API
    """
    # 编码图片
    image_base64 = encode_image_to_base64(image_path)
    
    # 构建增强提示词
    prompt = """请仔细分析这张图片，提取所有报销相关信息。

图片可能是：发票、微信支付截图、支付宝支付截图、收据。

请提取以下信息：
1. 判断图片类型：发票/支付截图/转账截图/收据
2. 提取关键信息：
   - 发票：发票代码、发票号码、开票日期、金额、税额、销售方、购买方、商品明细
   - 支付截图：支付金额、支付时间、商户名称、订单号、支付方式（微信/支付宝）
   - 转账截图：转账金额、转账时间、收款人、付款人
   - 收据：收据金额、日期、收款方、付款方、收款事由

3. 输出严格的 JSON 格式：
{
  "type": "invoice|payment|transfer|receipt",
  "type_name": "发票 | 支付截图 | 转账截图 | 收据",
  "confidence": 0.0-1.0,
  "amount": 数字，
  "date": "YYYY-MM-DD",
  "merchant": "商户/销售方名称",
  "details": {
    "invoice_code": "发票代码（如有）",
    "invoice_number": "发票号码（如有）",
    "issue_date": "开票日期",
    "amount_without_tax": 不含税金额，
    "tax_amount": 税额，
    "total_amount": 价税合计，
    "seller_name": "销售方",
    "seller_tax_id": "销售方税号",
    "buyer_name": "购买方",
    "buyer_tax_id": "购买方税号",
    "item_name": "商品/服务名称",
    "order_id": "订单号",
    "payment_method": "支付方式",
    "payer": "付款人",
    "payee": "收款人"
  },
  "raw_text": "识别到的所有文字"
}

如果图片模糊无法识别，返回：
{"error": "图片质量过低，无法识别"}"""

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
        
        # 添加智能分类
        classification = classify_expense(parsed)
        parsed["classification"] = classification
        
        return parsed
        
    except requests.exceptions.RequestException as e:
        return {"error": f"网络请求失败：{str(e)}"}
    except json.JSONDecodeError as e:
        return {"error": f"JSON 解析失败：{str(e)}", "raw_response": response_text if 'response_text' in dir() else "N/A"}


def main():
    parser = argparse.ArgumentParser(description="识别发票/凭证图片（增强版）")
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
