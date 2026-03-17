#!/usr/bin/env python3
"""
写入飞书多维表格脚本（增强版）
支持智能分类字段：报销公司、费用大类、费用明细、单据类型
支持云盘上传：将原始图片上传到云盘并关联到表格
"""

import argparse
import json
import os
import sys
from datetime import datetime

try:
    import requests
except ImportError:
    print("错误：请先安装 requests: pip install requests")
    sys.exit(1)

# 导入重复检测
try:
    from check_duplicate import check_duplicate_smart
except ImportError:
    def check_duplicate_smart(*args, **kwargs):
        return {"is_duplicate": False}

# 导入分类引擎
try:
    from classify_expense import classify_expense
except ImportError:
    def classify_expense(*args, **kwargs):
        return {}

# 导入云盘上传
try:
    from upload_to_drive import upload_file
except ImportError:
    def upload_file(*args, **kwargs):
        return {"error": "upload_to_drive module not found"}

# 导入凭证管理
try:
    from voucher_manager import save_voucher_image
except ImportError:
    def save_voucher_image(*args, **kwargs):
        return {"error": "voucher_manager module not found"}


# 飞书 API 基础 URL
FEISHU_API_BASE = "https://open.feishu.cn/open-apis"

# 图片类型映射（更新版）
TYPE_MAPPING = {
    "invoice": "发票",
    "payment": "支付宝截图",
    "transfer": "微信截图",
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


def write_record(
    recognition_result: dict,
    app_token: str,
    table_id: str,
    token: str = None,
    app_id: str = None,
    app_secret: str = None,
    image_path: str = None,
    check_dup: bool = True,
    upload_to_cloud: bool = True,
    save_local_voucher: bool = True
) -> dict:
    """
    将识别结果写入多维表格（增强版）
    
    Args:
        recognition_result: 识别结果字典（包含 classification）
        app_token: 多维表格应用 token
        table_id: 表格 ID
        token: 飞书 access token
        app_id: 飞书应用 ID
        app_secret: 飞书应用密钥
        image_path: 原始图片路径
        check_dup: 是否检查重复
        upload_to_cloud: 是否上传到云盘
    
    Returns:
        创建结果
    """
    # 获取 token
    if not token:
        if not app_id or not app_secret:
            return {"error": "需要提供 token 或 app_id+app_secret"}
        token = get_tenant_access_token(app_id, app_secret)
    
    try:
        # 基础字段
        details = recognition_result.get("details", {})
        classification = recognition_result.get("classification", {})
        
        # 转换日期为 Unix 时间戳（毫秒）
        date_str = recognition_result.get("date", datetime.now().strftime("%Y-%m-%d"))
        try:
            from datetime import datetime as dt
            date_obj = dt.strptime(date_str, "%Y-%m-%d")
            timestamp_ms = int(date_obj.timestamp() * 1000)
        except:
            timestamp_ms = int(datetime.now().timestamp() * 1000)
        
        # 保存本地凭证（如果启用）
        voucher_info = {}
        if save_local_voucher and image_path and os.path.exists(image_path):
            voucher_result = save_voucher_image(image_path)
            if voucher_result.get("success"):
                voucher_info = voucher_result
            else:
                # 保存失败不影响主流程
                print(f"警告：凭证保存失败 - {voucher_result.get('error')}", file=sys.stderr)
        
        fields = {
            # 原有字段
            "单据类型": classification.get("单据类型") or TYPE_MAPPING.get(recognition_result.get("type"), "收据"),
            "金额": float(recognition_result.get("amount", 0)),
            "交易日期": timestamp_ms,
            "商户": recognition_result.get("merchant", ""),
            "状态": "待确认",
            "备注": f"自动识别 (置信度：{recognition_result.get('confidence', 0):.2f})",
            
            # 新增智能分类字段
            "报销公司": classification.get("报销公司", "天津市科达斯实业有限公司"),
            "费用大类": classification.get("费用大类", "其他"),
            "费用明细": classification.get("费用明细", "其他"),
        }
        
        # 凭证标记字段（写入独立字段）
        if voucher_info.get("voucher_id"):
            fields["凭证 ID"] = voucher_info.get("voucher_id")
            fields["本地路径"] = voucher_info.get("relative_path")
        
        # 发票特有字段
        if recognition_result.get("type") == "invoice":
            fields["发票代码"] = details.get("invoice_code", "")
            fields["发票号码"] = details.get("invoice_number", "")
            fields["税额"] = float(details.get("tax_amount", 0))
        
        # 支付截图特有字段 - 写入备注（表格可能没有这些字段）
        if recognition_result.get("type") in ["payment", "transfer"]:
            order_id = details.get("order_id", "")
            payee = details.get("payee", "")
            extra_info = []
            if order_id:
                extra_info.append(f"订单号：{order_id}")
            if payee:
                extra_info.append(f"收款人：{payee}")
            if extra_info:
                fields["备注"] = fields.get("备注", "") + " | " + ", ".join(extra_info)
        
        # 上传到云盘并关联到"原始凭证"字段
        if upload_to_cloud and image_path and os.path.exists(image_path):
            upload_result = upload_file(
                file_path=image_path,
                token=token,
                app_id=None,  # 已传入 token
                app_secret=None
            )
            
            if upload_result.get("success"):
                file_token = upload_result["file_token"]
                file_name = upload_result["file_name"]
                # 飞书多维表格附件字段格式
                fields["原始凭证"] = [
                    {
                        "file_token": file_token,
                        "name": file_name
                    }
                ]
                # 同时保存文件信息到返回结果
                if not upload_to_cloud:
                    upload_to_cloud_result = upload_result
            else:
                # 上传失败不影响主流程，只记录警告
                fields["备注"] += f" | 云盘上传失败：{upload_result.get('error', 'unknown')}"
        
        # 检查重复（如果启用）
        if check_dup:
            record_data = {
                "图片类型": fields["单据类型"],
                "金额": fields["金额"],
                "交易日期": fields["交易日期"],
                "商户": fields["商户"],
                "发票代码": fields.get("发票代码", ""),
                "发票号码": fields.get("发票号码", ""),
            }
            
            dup_result = check_duplicate_smart(app_token, table_id, record_data)
            if dup_result.get("is_duplicate"):
                return {
                    "is_duplicate": True,
                    "reason": dup_result.get("reason"),
                    "existing_record": dup_result.get("existing_record") or dup_result.get("similar_records", [])
                }
        
        # 写入记录
        create_url = f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables/{table_id}/records"
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        
        response = requests.post(create_url, headers=headers, json={"fields": fields})
        result = response.json()
        
        if result.get("code") == 0:
            record_id = result["data"]["record"]["id"]
            return {
                "success": True,
                "record_id": record_id,
                "fields": fields,
                "classification": classification,
                "cloud_upload": upload_result if 'upload_result' in locals() and upload_result else None,
                "local_voucher": voucher_info if save_local_voucher and voucher_info else None
            }
        else:
            return {"error": f"写入失败：{result}"}
        
    except Exception as e:
        return {"error": f"写入异常：{str(e)}"}


def main():
    parser = argparse.ArgumentParser(description="写入报销记录（增强版）")
    parser.add_argument("--app-token", "-a", required=True, help="多维表格应用 token")
    parser.add_argument("--table-id", "-t", required=True, help="表格 ID")
    parser.add_argument("--data", "-d", required=True, help="识别结果 JSON 字符串或文件路径")
    parser.add_argument("--image", "-i", help="原始图片路径")
    parser.add_argument("--token", help="飞书 access token")
    parser.add_argument("--app-id", help="飞书应用 ID")
    parser.add_argument("--app-secret", help="飞书应用密钥")
    parser.add_argument("--no-dup-check", action="store_true", help="跳过重复检测")
    parser.add_argument("--pretty", "-p", action="store_true", help="美化输出")
    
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
        image_path=args.image,
        check_dup=not args.no_dup_check
    )
    
    # 输出结果
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    
    if "error" in result or result.get("is_duplicate"):
        sys.exit(1)


if __name__ == "__main__":
    main()
