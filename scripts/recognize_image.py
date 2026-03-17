#!/usr/bin/env python3
"""
发票/凭证图片识别脚本
使用阿里百炼 Qwen-VL 进行 OCR 和语义识别
"""

import argparse
import base64
import json
import os
import sys
from pathlib import Path

try:
    import dashscope
except ImportError:
    print("错误：请先安装 dashscope: pip install dashscope")
    sys.exit(1)


# 分类定义
IMAGE_TYPES = {
    "invoice": "发票",
    "payment": "支付截图",
    "transfer": "转账截图",
    "receipt": "收据"
}


def encode_image_to_base64(image_path: str) -> str:
    """将图片编码为 base64"""
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def recognize_image(image_path: str, api_key: str = None) -> dict:
    """
    识别图片内容
    
    Args:
        image_path: 图片路径
        api_key: 阿里百炼 API Key，优先使用环境变量 DASHSCOPE_API_KEY
    
    Returns:
        识别结果字典
    """
    if not os.path.exists(image_path):
        return {"error": f"图片文件不存在：{image_path}"}
    
    # 设置 API Key
    if api_key:
        dashscope.api_key = api_key
    elif os.getenv("DASHSCOPE_API_KEY"):
        dashscope.api_key = os.getenv("DASHSCOPE_API_KEY")
    else:
        return {"error": "未设置 DASHSCOPE_API_KEY"}
    
    # 构建提示词
    prompt = """请仔细分析这张图片，完成以下任务：

1. 判断图片类型（四选一）：
   - 发票：有"发票代码"、"发票号码"、"国家税务总局监制"、红色发票章等特征
   - 支付截图：微信/支付宝"支付成功"页面，有绿色✓图标
   - 转账截图："转账成功"、"已收款"、银行转账回单
   - 收据：其他商业凭证，如小商店收据、手写收条等

2. 根据类型提取对应字段：
   - 发票：发票代码、发票号码、开票日期、金额（不含税）、税额、价税合计、销售方名称、销售方税号
   - 支付截图：支付金额、支付时间、商户名称、订单号、支付方式
   - 转账截图：转账金额、转账时间、收款人、付款人、转账备注
   - 收据：收据金额、收据日期、收款方、付款方、收款事由

3. 输出严格的 JSON 格式，不要任何其他文字：

{
  "type": "invoice|payment|transfer|receipt",
  "type_name": "发票 | 支付截图 | 转账截图 | 收据",
  "confidence": 0.0-1.0 之间的数字，表示识别置信度，
  "amount": 数字类型的主金额，
  "date": "YYYY-MM-DD 格式的日期",
  "merchant": "商户/销售方/收款方名称",
  "details": {
    // 根据 type 不同填充不同字段
  },
  "raw_text": "识别到的所有可见文字，用换行符分隔"
}

如果图片模糊无法识别，返回：
{
  "error": "图片质量过低，无法识别",
  "suggestion": "请重新拍摄清晰图片"
}"""

    try:
        # 调用 Qwen-VL
        response = dashscope.MultiModalConversation.call(
            model="qwen-vl-max",
            messages=[{
                "role": "user",
                "content": [
                    {"image": image_path},
                    {"text": prompt}
                ]
            }],
            api_key=dashscope.api_key
        )
        
        if response.status_code != 200:
            return {
                "error": f"API 调用失败：{response.code} - {response.message}"
            }
        
        # 解析响应
        result_text = response.output.choices[0].message.content[0]["text"]
        
        # 提取 JSON（处理可能的 markdown 包裹）
        result_text = result_text.strip()
        if result_text.startswith("```json"):
            result_text = result_text[7:]
        if result_text.endswith("```"):
            result_text = result_text[:-3]
        result_text = result_text.strip()
        
        result = json.loads(result_text)
        
        # 验证结果
        if "type" not in result or result["type"] not in IMAGE_TYPES:
            return {
                "error": "识别结果格式错误",
                "raw_response": result_text
            }
        
        # 添加类型中文名
        result["type_name"] = IMAGE_TYPES.get(result["type"], "未知")
        
        return result
        
    except json.JSONDecodeError as e:
        return {
            "error": f"JSON 解析失败：{str(e)}",
            "raw_response": result_text if 'result_text' in dir() else "N/A"
        }
    except Exception as e:
        return {"error": f"识别异常：{str(e)}"}


def main():
    parser = argparse.ArgumentParser(description="识别发票/凭证图片")
    parser.add_argument("--image", "-i", required=True, help="图片文件路径")
    parser.add_argument("--api-key", "-k", help="阿里百炼 API Key（可选，默认使用环境变量）")
    parser.add_argument("--output", "-o", help="输出文件路径（可选，默认输出到 stdout）")
    parser.add_argument("--pretty", "-p", action="store_true", help="美化输出 JSON")
    
    args = parser.parse_args()
    
    # 执行识别
    result = recognize_image(args.image, args.api_key)
    
    # 输出结果
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2 if args.pretty else None)
        print(f"结果已保存到：{args.output}")
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    
    # 如果有错误，返回非零退出码
    if "error" in result:
        sys.exit(1)


if __name__ == "__main__":
    main()
