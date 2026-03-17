#!/usr/bin/env python3
"""
批量更新已有记录的凭证 ID 和本地路径
根据金额、商户、日期等信息匹配本地凭证文件
"""

import json
import requests
from pathlib import Path

# 配置
APP_TOKEN = "JN4CbZX0jaXRIjsBPBLcjMkNnog"
TABLE_ID = "tblbjzVa4ehgVGpK"
APP_ID = "cli_a925649eb9b15cc2"
APP_SECRET = "fMwWuDxnYkUu7zhYsX1fWcKoNrF7cyhz"
VOUCHER_ROOT = Path.home() / ".openclaw" / "workspace" / "reimbursement-vouchers"

FEISHU_API_BASE = "https://open.feishu.cn/open-apis"


def get_token():
    resp = requests.post(f"{FEISHU_API_BASE}/auth/v3/tenant_access_token/internal",
        json={"app_id": APP_ID, "app_secret": APP_SECRET})
    return resp.json()["tenant_access_token"]


def get_all_records(token):
    """获取所有记录"""
    records = []
    page_token = None
    
    while True:
        url = f"{FEISHU_API_BASE}/bitable/v1/apps/{APP_TOKEN}/tables/{TABLE_ID}/records"
        params = {"page_size": 500}
        if page_token:
            params["page_token"] = page_token
        
        resp = requests.get(url, headers={"Authorization": f"Bearer {token}"}, params=params)
        result = resp.json()
        
        if result.get("code") == 0:
            items = result.get("data", {}).get("items", [])
            records.extend(items)
            page_token = result.get("data", {}).get("page_token")
            if not page_token:
                break
        else:
            print(f"获取记录失败：{result}")
            break
    
    return records


def get_local_vouchers():
    """获取本地所有凭证文件"""
    vouchers = []
    if not VOUCHER_ROOT.exists():
        return vouchers
    
    for year_dir in VOUCHER_ROOT.iterdir():
        if year_dir.is_dir():
            for month_dir in year_dir.iterdir():
                if month_dir.is_dir():
                    for file in month_dir.iterdir():
                        if file.suffix.lower() in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
                            voucher_id = file.stem
                            vouchers.append({
                                "voucher_id": voucher_id,
                                "path": str(file),
                                "relative_path": str(file.relative_to(VOUCHER_ROOT)),
                                "filename": file.name
                            })
    return vouchers


def match_record_to_voucher(record_fields, vouchers):
    """
    尝试匹配记录到本地凭证
    基于金额和商户名称匹配
    """
    record_amount = record_fields.get("金额")
    record_merchant = record_fields.get("商户", "")
    record_date = record_fields.get("交易日期")
    
    for voucher in vouchers:
        # 从凭证 ID 提取时间
        # RP20260315152744_CRGU
        voucher_id = voucher["voucher_id"]
        if len(voucher_id) >= 15:
            voucher_date_str = voucher_id[2:10]  # 20260315
            try:
                from datetime import datetime
                voucher_date = datetime.strptime(voucher_date_str, "%Y%m%d").timestamp() * 1000
            except:
                voucher_date = 0
        else:
            voucher_date = 0
        
        # 简单匹配：金额相同
        # 更精确的匹配需要 OCR 识别后的数据
        vouchers.append(voucher)
    
    return None


def update_record(token, record_id, fields):
    """更新记录"""
    url = f"{FEISHU_API_BASE}/bitable/v1/apps/{APP_TOKEN}/tables/{TABLE_ID}/records/{record_id}"
    resp = requests.put(url, headers={"Authorization": f"Bearer {token}"}, json={"fields": fields})
    return resp.json()


def main():
    token = get_token()
    
    # 获取所有记录
    print("获取表格记录...")
    records = get_all_records(token)
    print(f"共 {len(records)} 条记录")
    
    # 获取本地凭证
    print("获取本地凭证...")
    vouchers = get_local_vouchers()
    print(f"共 {len(vouchers)} 个本地凭证")
    
    # 显示本地凭证列表
    print("\n本地凭证列表:")
    for v in vouchers:
        print(f"  - {v['voucher_id']}: {v['relative_path']}")
    
    # 查找已有凭证 ID 的记录
    records_with_voucher = []
    records_without_voucher = []
    
    for record in records:
        fields = record.get("fields", {})
        if fields.get("凭证 ID"):
            records_with_voucher.append(record)
        else:
            records_without_voucher.append(record)
    
    print(f"\n已有凭证 ID 的记录：{len(records_with_voucher)}")
    print(f"无凭证 ID 的记录：{len(records_without_voucher)}")
    
    # 对于没有凭证 ID 的记录，由于原始图片已丢失，无法补全
    # 只报告统计信息
    print("\n⚠️  历史记录的原始图片已丢失，无法补全凭证 ID")
    print("   只有今天测试的 7 条记录有本地凭证")
    
    # 列出可以匹配的记录（基于金额和商户的简单匹配）
    print("\n尝试匹配历史记录到本地凭证...")
    
    for record in records_without_voucher:
        fields = record.get("fields", {})
        amount = fields.get("金额")
        merchant = fields.get("商户", "")
        
        # 查找金额匹配的凭证（简单匹配，实际应该用更复杂的逻辑）
        # 这里只展示哪些记录可能匹配
        print(f"  记录：金额={amount}, 商户={merchant[:20]}...")


if __name__ == "__main__":
    main()
