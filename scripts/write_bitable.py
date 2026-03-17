#!/usr/bin/env python3
"""
写入飞书多维表格脚本
将识别结果写入报销记录表
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:
    print("错误：请先安装 requests: pip install requests")
    sys.exit(1)


# 飞书 API 基础 URL
FEISHU_API_BASE = "https://open.feishu.cn/open-apis"

# 图片类型映射
TYPE_MAPPING = {
    "invoice": "发票",
    "payment": "支付截图",
    "transfer": "转账截图",
    "receipt": "收据"
}


def get_tenant_access_token(app_id: str, app_secret: str) -> str:
    """获取飞书应用 access token"""
    url = f"{FEISHU_API_BASE}/auth/v3/tenant_access_token/internal"
    payload = {
        "app_id": app_id,
        "app_secret": app_secret
    }
    
    response = requests.post(url, json=payload)
    result = response.json()
    
    if result.get("code") != 0:
        raise Exception(f"获取 token 失败：{result}")
    
    return result["tenant_access_token"]


def upload_image_to_feishu(token: str, image_path: str) -> dict:
    """上传图片到飞书云文档"""
    url = f"{FEISHU_API_BASE}/drive/v1/medias/upload"
    
    with open(image_path, "rb") as f:
        files = {"file": f}
        data = {"file_type": "image"}
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.post(url, headers=headers, files=files, data=data)
        result = response.json()
    
    if result.get("code") != 0:
        raise Exception(f"上传图片失败：{result}")
    
    return result["data"]


def create_bitable_record(token: str, app_token: str, table_id: str, fields: dict) -> dict:
    """创建多维表格记录"""
    url = f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables/{table_id}/records"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    payload = {"fields": fields}
    
    response = requests.post(url, headers=headers, json=payload)
    result = response.json()
    
    if result.get("code") != 0:
        raise Exception(f"创建记录失败：{result}")
    
    return result["data"]


def check_duplicate(app_token: str, table_id: str, fields: dict) -> dict:
    """检查是否重复"""
    from check_duplicate import check_duplicate_smart
    
    record_data = {
        "图片类型": fields.get("image_type"),
        "金额": fields.get("amount"),
        "交易日期": fields.get("transaction_date"),
        "商户": fields.get("merchant"),
        "发票代码": fields.get("invoice_code"),
        "发票号码": fields.get("invoice_number"),
    }
    
    return check_duplicate_smart(app_token, table_id, record_data)


def write_record(
    recognition_result: dict,
    app_token: str,
    table_id: str,
    token: str = None,
    app_id: str = None,
    app_secret: str = None,
    image_path: str = None,
    check_dup: bool = True  # 是否检查重复
) -> dict:
    """
    将识别结果写入多维表格
    
    Args:
        recognition_result: 识别结果字典
        app_token: 多维表格应用 token
        table_id: 表格 ID
        token: 飞书 access token（可选，与 app_id/app_secret 二选一）
        app_id: 飞书应用 ID（可选）
        app_secret: 飞书应用密钥（可选）
        image_path: 原始图片路径（可选，用于上传附件）
        check_dup: 是否检查重复（默认 True）
    
    Returns:
        创建结果
    """
    # 获取 token
    if not token:
        if not app_id or not app_secret:
            return {"error": "需要提供 token 或 app_id+app_secret"}
        token = get_tenant_access_token(app_id, app_secret)
    
    try:
        # 构建字段
        fields = {
            "image_type": TYPE_MAPPING.get(recognition_result.get("type"), "收据"),
            "amount": float(recognition_result.get("amount", 0)),
            "transaction_date": recognition_result.get("date", datetime.now().strftime("%Y-%m-%d")),
            "merchant": recognition_result.get("merchant", ""),
            "status": "待确认",  # 默认待确认
            "notes": f"自动识别 (置信度：{recognition_result.get('confidence', 0):.2f})"
        }
        
        # 根据类型添加特定字段
        details = recognition_result.get("details", {})
        
        if recognition_result.get("type") == "invoice":
            fields["tax_amount"] = float(details.get("tax_amount", 0))
            fields["invoice_code"] = details.get("invoice_code", "")
            fields["invoice_number"] = details.get("invoice_number", "")
        
        if recognition_result.get("type") in ["payment", "transfer"]:
            fields["order_id"] = details.get("order_id", details.get("transfer_id", ""))
        
        if recognition_result.get("type") == "transfer":
            fields["payer"] = details.get("payer", "")
            fields["payee"] = details.get("payee", "")
        
        # 检查重复（如果启用）
        if check_dup:
            dup_result = check_duplicate(app_token, table_id, fields)
            if dup_result.get("is_duplicate"):
                return {
                    "is_duplicate": True,
                    "reason": dup_result.get("reason"),
                    "existing_record": dup_result.get("existing_record") or dup_result.get("similar_records", [])
                }
        
        # 上传原始图片（如果有）
        if image_path and os.path.exists(image_path):
            try:
                upload_result = upload_image_to_feishu(token, image_path)
                fields["original_image"] = [upload_result["file_token"]]
            except Exception as e:
                fields["notes"] += f" | 图片上传失败：{str(e)}"
        
        # 创建记录
        record_result = create_bitable_record(token, app_token, table_id, fields)
        
        return {
            "success": True,
            "record_id": record_result.get("record_id"),
            "fields": fields
        }
        
    except Exception as e:
        return {"error": f"写入失败：{str(e)}"}


def main():
    parser = argparse.ArgumentParser(description="写入报销记录到飞书多维表格")
    parser.add_argument("--app-token", "-a", required=True, help="多维表格应用 token")
    parser.add_argument("--table-id", "-t", required=True, help="表格 ID")
    parser.add_argument("--data", "-d", required=True, help="识别结果 JSON 字符串或文件路径")
    parser.add_argument("--image", "-i", help="原始图片路径（用于上传附件）")
    parser.add_argument("--token", help="飞书 access token（可选）")
    parser.add_argument("--app-id", help="飞书应用 ID（与 app-secret 二选一）")
    parser.add_argument("--app-secret", help="飞书应用密钥（与 app-id 二选一）")
    parser.add_argument("--pretty", "-p", action="store_true", help="美化输出 JSON")
    
    args = parser.parse_args()
    
    # 解析数据
    try:
        if os.path.exists(args.data):
            with open(args.data, "r", encoding="utf-8") as f:
                recognition_result = json.load(f)
        else:
            recognition_result = json.loads(args.data)
    except json.JSONDecodeError as e:
        print(json.dumps({"error": f"JSON 解析失败：{str(e)}"}, ensure_ascii=False))
        sys.exit(1)
    
    # 检查是否有错误
    if "error" in recognition_result:
        print(json.dumps(recognition_result, ensure_ascii=False, indent=2 if args.pretty else None))
        sys.exit(1)
    
    # 写入记录
    result = write_record(
        recognition_result=recognition_result,
        app_token=args.app_token,
        table_id=args.table_id,
        token=args.token,
        app_id=args.app_id,
        app_secret=args.app_secret,
        image_path=args.image
    )
    
    # 输出结果
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    
    if "error" in result:
        sys.exit(1)


if __name__ == "__main__":
    main()
