#!/usr/bin/env python3
"""
生成月度报销单脚本
从多维表格读取数据，生成汇总报表和 PDF
"""

import argparse
import json
import os
import sys
from datetime import datetime
from calendar import monthrange
from pathlib import Path

try:
    import requests
except ImportError:
    print("错误：请先安装 requests: pip install requests")
    sys.exit(1)

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    print("警告：reportlab 未安装，PDF 生成功能不可用。安装：pip install reportlab")


# 飞书 API 基础 URL
FEISHU_API_BASE = "https://open.feishu.cn/open-apis"

# 类型映射
TYPE_MAPPING = {
    "invoice": "发票",
    "payment": "支付截图",
    "transfer": "转账截图",
    "receipt": "收据"
}


def get_tenant_access_token(app_id: str, app_secret: str) -> str:
    """获取飞书应用 access token"""
    url = f"{FEISHU_API_BASE}/auth/v3/tenant_access_token/internal"
    payload = {"app_id": app_id, "app_secret": app_secret}
    response = requests.post(url, json=payload)
    result = response.json()
    if result.get("code") != 0:
        raise Exception(f"获取 token 失败：{result}")
    return result["tenant_access_token"]


def get_bitable_records(token: str, app_token: str, table_id: str, start_date: str, end_date: str) -> list:
    """获取指定日期范围内的记录"""
    url = f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables/{table_id}/records"
    
    headers = {"Authorization": f"Bearer {token}"}
    params = {
        "page_size": 500,
        "filter": json.dumps({
            "condition": {
                "AND": [
                    {
                        "field_name": "transaction_date",
                        "operator": "is_within",
                        "value": {"start": start_date, "end": end_date}
                    },
                    {
                        "field_name": "status",
                        "operator": "is",
                        "value": "已确认"
                    }
                ]
            }
        })
    }
    
    all_records = []
    page_token = None
    
    while True:
        if page_token:
            params["page_token"] = page_token
        
        response = requests.get(url, headers=headers, params=params)
        result = response.json()
        
        if result.get("code") != 0:
            raise Exception(f"查询记录失败：{result}")
        
        all_records.extend(result.get("data", {}).get("items", []))
        page_token = result.get("data", {}).get("page_token")
        
        if not page_token:
            break
    
    return all_records


def calculate_summary(records: list) -> dict:
    """计算各类别汇总"""
    summary = {
        "invoice": {"count": 0, "total": 0.0, "records": []},
        "payment": {"count": 0, "total": 0.0, "records": []},
        "transfer": {"count": 0, "total": 0.0, "records": []},
        "receipt": {"count": 0, "total": 0.0, "records": []}
    }
    
    type_reverse_map = {v: k for k, v in TYPE_MAPPING.items()}
    
    for record in records:
        fields = record.get("fields", {})
        type_name = fields.get("image_type", "")
        type_key = type_reverse_map.get(type_name, "receipt")
        
        amount = float(fields.get("amount", 0))
        
        summary[type_key]["count"] += 1
        summary[type_key]["total"] += amount
        summary[type_key]["records"].append({
            "date": fields.get("transaction_date", ""),
            "merchant": fields.get("merchant", ""),
            "amount": amount,
            "notes": fields.get("notes", "")
        })
    
    return summary


def generate_pdf(summary: dict, year: int, month: int, output_path: str):
    """生成 PDF 报销单"""
    if not REPORTLAB_AVAILABLE:
        raise Exception("reportlab 未安装")
    
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )
    
    elements = []
    styles = getSampleStyleSheet()
    
    # 标题
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        alignment=TA_CENTER,
        spaceAfter=30
    )
    elements.append(Paragraph(f"{year}年{month}月报销单", title_style))
    elements.append(Spacer(1, 0.5*cm))
    
    # 汇总表格
    grand_total = sum(s["total"] for s in summary.values())
    total_count = sum(s["count"] for s in summary.values())
    
    summary_data = [
        ["类别", "记录数", "金额"],
        ["发票", summary["invoice"]["count"], f"¥{summary['invoice']['total']:.2f}"],
        ["支付截图", summary["payment"]["count"], f"¥{summary['payment']['total']:.2f}"],
        ["转账截图", summary["transfer"]["count"], f"¥{summary['transfer']['total']:.2f}"],
        ["收据", summary["receipt"]["count"], f"¥{summary['receipt']['total']:.2f}"],
        ["总计", total_count, f"¥{grand_total:.2f}"]
    ]
    
    summary_table = Table(summary_data, colWidths=[5*cm, 3*cm, 4*cm])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, -1), (-1, -1), colors.lightblue),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ROWBACKGROUNDS', (0, 1), (-1, -2), [colors.white, colors.lightgrey])
    ]))
    
    elements.append(summary_table)
    elements.append(Spacer(1, 1*cm))
    
    # 明细表格（每个类别）
    for type_key, type_name in TYPE_MAPPING.items():
        records = summary[type_key]["records"]
        if not records:
            continue
        
        elements.append(Paragraph(f"{type_name}明细", styles['Heading2']))
        elements.append(Spacer(1, 0.3*cm))
        
        detail_data = [["日期", "商户", "金额", "备注"]]
        for rec in records:
            detail_data.append([
                rec["date"],
                rec["merchant"][:20] + "..." if len(rec["merchant"]) > 20 else rec["merchant"],
                f"¥{rec['amount']:.2f}",
                rec["notes"][:30] + "..." if len(rec["notes"]) > 30 else rec["notes"]
            ])
        
        detail_table = Table(detail_data, colWidths=[3*cm, 5*cm, 2.5*cm, 4.5*cm])
        detail_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey]),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
            ('VALIGN', (0, 0), (-1, -1), 'TOP')
        ]))
        
        elements.append(detail_table)
        elements.append(Spacer(1, 0.5*cm))
    
    # 页脚
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=9,
        alignment=TA_CENTER,
        textColor=colors.grey
    )
    elements.append(Spacer(1, 1*cm))
    elements.append(Paragraph(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", footer_style))
    
    # 构建 PDF
    doc.build(elements)


def write_summary_to_bitable(token: str, app_token: str, summary_table_id: str, year: int, month: int, summary: dict, pdf_file_token: str = None):
    """将汇总写入月度汇总表"""
    url = f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables/{summary_table_id}/records"
    
    # 先检查是否已存在该月记录
    check_url = f"{url}"
    headers = {"Authorization": f"Bearer {token}"}
    
    grand_total = sum(s["total"] for s in summary.values())
    total_count = sum(s["count"] for s in summary.values())
    
    fields = {
        "month": f"{year}-{month:02d}-01",
        "invoice_total": summary["invoice"]["total"],
        "payment_total": summary["payment"]["total"],
        "transfer_total": summary["transfer"]["total"],
        "receipt_total": summary["receipt"]["total"],
        "grand_total": grand_total,
        "record_count": total_count
    }
    
    if pdf_file_token:
        fields["report_pdf"] = [pdf_file_token]
    
    payload = {"fields": fields}
    response = requests.post(url, headers=headers, json=payload)
    result = response.json()
    
    if result.get("code") != 0:
        raise Exception(f"写入汇总失败：{result}")
    
    return result["data"]


def generate_report(
    app_token: str,
    records_table_id: str,
    year: int,
    month: int,
    token: str = None,
    app_id: str = None,
    app_secret: str = None,
    summary_table_id: str = None,
    output_dir: str = "/tmp"
) -> dict:
    """生成月度报销报告"""
    # 获取 token
    if not token:
        if not app_id or not app_secret:
            return {"error": "需要提供 token 或 app_id+app_secret"}
        token = get_tenant_access_token(app_id, app_secret)
    
    try:
        # 计算日期范围
        _, last_day = monthrange(year, month)
        start_date = f"{year}-{month:02d}-01"
        end_date = f"{year}-{month:02d}-{last_day}"
        
        # 获取记录
        records = get_bitable_records(token, app_token, records_table_id, start_date, end_date)
        
        # 计算汇总
        summary = calculate_summary(records)
        
        # 生成 PDF
        pdf_path = os.path.join(output_dir, f"reimbursement_{year}_{month:02d}.pdf")
        generate_pdf(summary, year, month, pdf_path)
        
        result = {
            "success": True,
            "year": year,
            "month": month,
            "record_count": sum(s["count"] for s in summary.values()),
            "grand_total": sum(s["total"] for s in summary.values()),
            "summary": {k: {"count": v["count"], "total": v["total"]} for k, v in summary.items()},
            "pdf_path": pdf_path
        }
        
        # 写入汇总表格（如果提供了）
        if summary_table_id:
            # 上传 PDF 到飞书
            # TODO: 实现 PDF 上传
            write_summary_to_bitable(token, app_token, summary_table_id, year, month, summary)
            result["summary_written"] = True
        
        return result
        
    except Exception as e:
        return {"error": f"生成报告失败：{str(e)}"}


def main():
    parser = argparse.ArgumentParser(description="生成月度报销单")
    parser.add_argument("--app-token", "-a", required=True, help="多维表格应用 token")
    parser.add_argument("--table-id", "-t", required=True, help="报销记录表 ID")
    parser.add_argument("--year", "-y", type=int, required=True, help="年份")
    parser.add_argument("--month", "-m", type=int, required=True, help="月份")
    parser.add_argument("--summary-table", "-s", help="月度汇总表 ID（可选）")
    parser.add_argument("--output-dir", "-o", default="/tmp", help="PDF 输出目录")
    parser.add_argument("--token", help="飞书 access token（可选）")
    parser.add_argument("--app-id", help="飞书应用 ID（与 app-secret 二选一）")
    parser.add_argument("--app-secret", help="飞书应用密钥（与 app-id 二选一）")
    parser.add_argument("--auto", action="store_true", help="自动生成上月报告（忽略 year/month）")
    parser.add_argument("--pretty", "-p", action="store_true", help="美化输出 JSON")
    
    args = parser.parse_args()
    
    # 自动模式：生成上月报告
    if args.auto:
        today = datetime.now()
        if today.month == 1:
            args.year = today.year - 1
            args.month = 12
        else:
            args.year = today.year
            args.month = today.month - 1
    
    # 生成报告
    result = generate_report(
        app_token=args.app_token,
        records_table_id=args.table_id,
        year=args.year,
        month=args.month,
        token=args.token,
        app_id=args.app_id,
        app_secret=args.app_secret,
        summary_table_id=args.summary_table,
        output_dir=args.output_dir
    )
    
    # 输出结果
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    
    if "error" in result:
        sys.exit(1)


if __name__ == "__main__":
    main()
