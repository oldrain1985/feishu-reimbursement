#!/usr/bin/env python3
"""
检查重复发票/报销记录
检测规则：
1. 相同发票代码 + 发票号码 = 重复发票
2. 相同金额 + 日期 + 商户 = 可能重复
"""

import requests
import json
from datetime import datetime, timedelta

APP_ID = "cli_a925649eb9b15cc2"
APP_SECRET = "fMwWuDxnYkUu7zhYsX1fWcKoNrF7cyhz"


def get_tenant_access_token():
    """获取飞书应用 token"""
    token_url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    token_result = requests.post(token_url, json={"app_id": APP_ID, "app_secret": APP_SECRET}).json()
    return token_result["tenant_access_token"]


def check_duplicate_invoice(app_token: str, table_id: str, invoice_code: str, invoice_number: str) -> dict:
    """
    检查发票是否重复
    
    Args:
        app_token: 多维表格应用 token
        table_id: 表格 ID
        invoice_code: 发票代码
        invoice_number: 发票号码
    
    Returns:
        {"is_duplicate": True/False, "existing_record": {...}}
    """
    tenant_token = get_tenant_access_token()
    headers = {"Authorization": f"Bearer {tenant_token}"}
    
    # 查询是否存在相同发票代码 + 发票号码的记录
    filter_url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records"
    
    # 构建筛选条件：发票代码 = X AND 发票号码 = Y
    filter_params = {
        "filter": json.dumps({
            "condition": {
                "AND": [
                    {
                        "field_name": "发票代码",
                        "operator": "is",
                        "value": invoice_code
                    },
                    {
                        "field_name": "发票号码",
                        "operator": "is",
                        "value": invoice_number
                    }
                ]
            }
        })
    }
    
    resp = requests.get(filter_url, headers=headers, params=filter_params)
    result = resp.json()
    
    if result.get("code") == 0:
        records = result.get("data", {}).get("items", [])
        if records:
            # 找到重复记录
            existing = records[0]["fields"]
            return {
                "is_duplicate": True,
                "reason": "发票代码和号码已存在",
                "existing_record": {
                    "record_id": records[0]["id"],
                    "amount": existing.get("金额"),
                    "date": existing.get("交易日期"),
                    "merchant": existing.get("商户"),
                    "status": existing.get("状态")
                }
            }
    
    return {"is_duplicate": False}


def check_duplicate_payment(app_token: str, table_id: str, amount: float, date: str, merchant: str) -> dict:
    """
    检查支付截图/转账截图是否可能重复
    
    Args:
        app_token: 多维表格应用 token
        table_id: 表格 ID
        amount: 金额
        date: 日期
        merchant: 商户
    
    Returns:
        {"is_duplicate": True/False, "similar_records": [...]}
    """
    tenant_token = get_tenant_access_token()
    headers = {"Authorization": f"Bearer {tenant_token}"}
    
    filter_url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{app_token}/tables/{table_id}/records"
    
    # 筛选：相同金额 + 相同日期 + 相似商户
    filter_params = {
        "filter": json.dumps({
            "condition": {
                "AND": [
                    {
                        "field_name": "金额",
                        "operator": "is",
                        "value": amount
                    },
                    {
                        "field_name": "交易日期",
                        "operator": "is",
                        "value": date
                    }
                ]
            }
        })
    }
    
    resp = requests.get(filter_url, headers=headers, params=filter_params)
    result = resp.json()
    
    if result.get("code") == 0:
        records = result.get("data", {}).get("items", [])
        similar = []
        
        for record in records:
            fields = record["fields"]
            existing_merchant = fields.get("商户", "")
            
            # 检查商户名称相似度
            if merchant in existing_merchant or existing_merchant in merchant:
                similar.append({
                    "record_id": record["id"],
                    "amount": fields.get("金额"),
                    "date": fields.get("交易日期"),
                    "merchant": fields.get("商户"),
                    "type": fields.get("图片类型"),
                    "status": fields.get("状态")
                })
        
        if similar:
            return {
                "is_duplicate": True,
                "reason": f"发现 {len(similar)} 条相似记录（相同金额、日期、商户）",
                "similar_records": similar
            }
    
    return {"is_duplicate": False}


def check_duplicate_smart(app_token: str, table_id: str, record_data: dict) -> dict:
    """
    智能重复检测 - 根据记录类型自动选择检测规则
    
    Args:
        app_token: 多维表格应用 token
        table_id: 表格 ID
        record_data: 待写入的记录数据
    
    Returns:
        重复检测结果
    """
    image_type = record_data.get("图片类型", "")
    
    # 发票：检查发票代码 + 号码
    if image_type == "发票" and record_data.get("发票代码") and record_data.get("发票号码"):
        return check_duplicate_invoice(
            app_token, table_id,
            record_data["发票代码"],
            record_data["发票号码"]
        )
    
    # 支付截图/转账截图/收据：检查金额 + 日期 + 商户
    elif image_type in ["支付截图", "转账截图", "收据"]:
        amount = record_data.get("金额")
        date = record_data.get("交易日期")
        merchant = record_data.get("商户")
        
        if amount and date and merchant:
            return check_duplicate_payment(app_token, table_id, amount, date, merchant)
    
    return {"is_duplicate": False}


if __name__ == "__main__":
    # 测试
    import sys
    
    if len(sys.argv) < 4:
        print("用法：python3 check_duplicate.py <app_token> <table_id> <invoice_code> <invoice_number>")
        sys.exit(1)
    
    app_token = sys.argv[1]
    table_id = sys.argv[2]
    invoice_code = sys.argv[3]
    invoice_number = sys.argv[4] if len(sys.argv) > 4 else ""
    
    if invoice_number:
        result = check_duplicate_invoice(app_token, table_id, invoice_code, invoice_number)
    else:
        result = check_duplicate_payment(app_token, table_id, float(invoice_code), "2025-01-24", "测试商户")
    
    print(json.dumps(result, indent=2, ensure_ascii=False))
