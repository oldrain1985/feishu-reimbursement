#!/usr/bin/env python3
"""
凭证检索与打印脚本（增强版）
优先使用飞书云盘"原始凭证"附件，无附件时使用本地凭证文件
"""

import argparse
import json
import os
import sys
import tempfile
import shutil
from datetime import datetime
from pathlib import Path

try:
    import requests
except ImportError:
    print("错误：请先安装 requests: pip install requests")
    sys.exit(1)

# 导入凭证管理
try:
    from voucher_manager import find_voucher_by_id, print_voucher, list_vouchers
except ImportError:
    print("错误：找不到 voucher_manager 模块")
    sys.exit(1)


# 飞书 API 基础 URL
FEISHU_API_BASE = "https://open.feishu.cn/open-apis"


def get_tenant_access_token(app_id: str, app_secret: str) -> str:
    """获取飞书应用 access token"""
    url = f"{FEISHU_API_BASE}/auth/v3/tenant_access_token/internal"
    payload = {"app_id": app_id, "app_secret": app_secret}
    response = requests.post(url, json=payload)
    result = response.json()
    if result.get("code") != 0:
        raise Exception(f"获取 token 失败：{result}")
    return result["tenant_access_token"]


def search_records(
    app_token: str,
    table_id: str,
    token: str,
    filters: dict = None,
    limit: int = 50
) -> dict:
    """搜索多维表格记录（本地过滤）"""
    try:
        # 飞书 filter API 兼容性差，直接获取所有记录后本地过滤
        # 注意：必须获取足够多的记录才能找到匹配的
        url = f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables/{table_id}/records"
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        params = {"page_size": 500}  # 最大 500，确保获取足够记录
        
        all_records = []
        page_token = None
        
        # 分页获取所有记录
        while True:
            if page_token:
                params["page_token"] = page_token
            
            response = requests.get(url, headers=headers, params=params)
            result = response.json()
            
            if result.get("code") != 0:
                return {"error": f"查询失败：{result}"}
            
            items = result.get("data", {}).get("items", [])
            all_records.extend(items)
            
            page_token = result.get("data", {}).get("page_token")
            if not page_token:
                break
        
        # 本地过滤
        records = all_records
        if filters:
            filtered = []
            for record in records:
                fields = record.get("fields", {})
                match = True
                for field_name, field_value in filters.items():
                    rec_value = str(fields.get(field_name, ""))
                    if field_value.endswith("*"):
                        if not rec_value.startswith(field_value[:-1]):
                            match = False
                            break
                    else:
                        if rec_value != field_value:
                            match = False
                            break
                if match:
                    filtered.append(record)
            records = filtered
        
        # 应用 limit
        if limit and len(records) > limit:
            records = records[:limit]
        
        return {
            "success": True,
            "records": records,
            "total": len(records),
            "all_total": len(all_records)
        }
    
    except Exception as e:
        return {"error": f"查询异常：{str(e)}"}


def get_record_by_voucher_id(
    app_token: str,
    table_id: str,
    voucher_id: str,
    token: str = None,
    app_id: str = None,
    app_secret: str = None
) -> dict:
    """根据凭证 ID 获取记录详情"""
    if not token:
        if not app_id or not app_secret:
            return {"error": "需要提供 token 或 app_id+app_secret"}
        token = get_tenant_access_token(app_id, app_secret)
    
    result = search_records(
        app_token=app_token,
        table_id=table_id,
        token=token,
        filters={"凭证 ID": voucher_id},
        limit=1
    )
    
    if "error" in result:
        return result
    
    if result.get("total", 0) == 0:
        return {
            "found": False,
            "error": f"未找到凭证 ID 为 {voucher_id} 的记录"
        }
    
    record = result["records"][0]
    fields = record.get("fields", {})
    
    return {
        "found": True,
        "record_id": record.get("id"),
        "fields": fields,
        "voucher_id": fields.get("凭证 ID"),
        "local_path": fields.get("本地路径"),
        "original_voucher": fields.get("原始凭证"),
        "amount": fields.get("金额"),
        "merchant": fields.get("商户"),
        "transaction_date": fields.get("交易日期"),
        "document_type": fields.get("单据类型")
    }


def download_file_from_feishu(file_token: str, token: str, save_path: str) -> dict:
    """
    从飞书云盘下载文件
    
    Args:
        file_token: 飞书文件 token
        token: 飞书 access token
        save_path: 保存路径
    
    Returns:
        下载结果
    """
    try:
        # 获取临时下载 URL
        url = f"{FEISHU_API_BASE}/drive/v1/medias/{file_token}/download"
        headers = {"Authorization": f"Bearer {token}"}
        
        # 先获取下载链接
        resp = requests.get(url, headers=headers, allow_redirects=False)
        
        # 飞书返回 302 重定向到实际下载链接
        if resp.status_code == 302:
            download_url = resp.headers.get('Location')
        else:
            # 直接返回内容
            download_url = url
        
        # 下载文件
        resp = requests.get(download_url, headers=headers, stream=True)
        if resp.status_code == 200:
            with open(save_path, 'wb') as f:
                for chunk in resp.iter_content(chunk_size=8192):
                    f.write(chunk)
            return {
                "success": True,
                "file_path": save_path
            }
        else:
            return {
                "success": False,
                "error": f"下载失败：HTTP {resp.status_code}"
            }
    
    except Exception as e:
        return {
            "success": False,
            "error": f"下载异常：{str(e)}"
        }


def get_print_source(
    voucher_id: str,
    app_token: str = None,
    table_id: str = None,
    token: str = None,
    app_id: str = None,
    app_secret: str = None,
    prefer_source: str = "auto"
) -> dict:
    """
    获取打印源（智能选择）
    
    策略：
    - auto: 优先云盘附件，其次本地文件
    - cloud: 强制使用云盘
    - local: 强制使用本地
    
    Args:
        voucher_id: 凭证 ID
        app_token: 多维表格应用 token
        table_id: 表格 ID
        token: 飞书 access token
        app_id: 飞书应用 ID
        app_secret: 飞书应用密钥
        prefer_source: 源选择 (auto/cloud/local)
    
    Returns:
        {
            "source": "cloud" | "local",
            "file_path": "/path/to/file",
            "is_temp": True/False,
            "voucher_id": "RP...",
            "info": {...}
        }
    """
    result = {
        "voucher_id": voucher_id,
        "source": None,
        "file_path": None,
        "is_temp": False
    }
    
    # 获取记录详情
    record_result = get_record_by_voucher_id(
        app_token=app_token,
        table_id=table_id,
        voucher_id=voucher_id,
        token=token,
        app_id=app_id,
        app_secret=app_secret
    )
    
    if "error" in record_result or not record_result.get("found"):
        result["error"] = record_result.get("error", "记录未找到")
        return result
    
    fields = record_result.get("fields", {})
    result["info"] = {
        "金额": fields.get("金额"),
        "商户": fields.get("商户"),
        "单据类型": fields.get("单据类型")
    }
    
    # 根据偏好选择源
    use_cloud = (prefer_source == "auto" or prefer_source == "cloud")
    use_local = (prefer_source == "auto" or prefer_source == "local")
    
    if use_cloud:
        # 1. 优先检查"原始凭证"字段（飞书云盘附件）
        original_voucher = fields.get("原始凭证")
        if original_voucher and isinstance(original_voucher, list) and len(original_voucher) > 0:
            file_info = original_voucher[0]
            file_token = file_info.get("file_token")
            file_name = file_info.get("name", f"{voucher_id}.jpg")
            
            if file_token:
                # 下载到临时文件
                temp_dir = tempfile.mkdtemp(prefix="feishu_voucher_")
                temp_path = os.path.join(temp_dir, file_name)
                
                download_result = download_file_from_feishu(file_token, token, temp_path)
                
                if download_result.get("success"):
                    result["source"] = "cloud"
                    result["file_path"] = temp_path
                    result["is_temp"] = True
                    result["cloud_info"] = {
                        "file_token": file_token,
                        "file_name": file_name,
                        "temp_dir": temp_dir
                    }
                    return result
                else:
                    # 云盘下载失败，记录警告
                    result["warning"] = f"云盘下载失败：{download_result.get('error')}"
                    if prefer_source == "cloud":
                        result["error"] = "强制使用云盘但下载失败"
                        return result
    
    if use_local:
        # 2. 使用本地凭证文件
        local_result = find_voucher_by_id(voucher_id)
        
        if local_result.get("exists"):
            result["source"] = "local"
            result["file_path"] = local_result["local_path"]
            result["is_temp"] = False
            return result
        elif prefer_source == "local":
            result["error"] = "强制使用本地但文件未找到"
            return result
    
    # 3. 都找不到
    result["error"] = "未找到凭证文件（云盘和本地均无）"
    return result


def print_by_voucher_id(
    voucher_id: str,
    app_token: str = None,
    table_id: str = None,
    token: str = None,
    app_id: str = None,
    app_secret: str = None,
    copies: int = 1,
    show_info: bool = True,
    prefer_source: str = "auto"
) -> dict:
    """
    根据凭证 ID 打印（智能选择源）
    
    Args:
        voucher_id: 凭证 ID
        app_token: 多维表格应用 token
        table_id: 表格 ID
        token: 飞书 access token
        app_id: 飞书应用 ID
        app_secret: 飞书应用密钥
        copies: 打印份数
        show_info: 是否显示记录信息
        prefer_source: 源选择 (auto/cloud/local)
    
    Returns:
        打印结果
    """
    result = {
        "voucher_id": voucher_id,
        "copies": copies
    }
    
    # 获取打印源
    source_result = get_print_source(
        voucher_id=voucher_id,
        app_token=app_token,
        table_id=table_id,
        token=token,
        app_id=app_id,
        app_secret=app_secret,
        prefer_source=prefer_source
    )
    
    if "error" in source_result:
        result["success"] = False
        result["error"] = source_result["error"]
        return result
    
    if source_result.get("warning"):
        result["warning"] = source_result["warning"]
    
    result["source"] = source_result["source"]
    result["file_path"] = source_result["file_path"]
    
    if show_info and source_result.get("info"):
        result["record_info"] = source_result["info"]
    
    # 执行打印
    try:
        import platform
        import subprocess
        
        system = platform.system()
        
        if system == "Linux":
            cmd = ["lp", "-n", str(copies), source_result["file_path"]]
        elif system == "Darwin":
            cmd = ["lp", "-n", str(copies), source_result["file_path"]]
        elif system == "Windows":
            cmd = ["powershell", "-Command", f"Start-Process -FilePath '{source_result['file_path']}' -VerbName print"]
        else:
            result["success"] = False
            result["error"] = f"不支持的操作系统：{system}"
            return result
        
        subprocess.run(cmd, check=True, capture_output=True)
        
        result["success"] = True
        result["message"] = f"已发送打印任务：{voucher_id} ({copies}份) [源：{source_result['source']}]"
        
    except FileNotFoundError:
        result["success"] = False
        result["error"] = "未找到打印命令，请确保系统已配置打印机"
        result["file"] = source_result["file_path"]
    
    except subprocess.CalledProcessError as e:
        result["success"] = False
        result["error"] = f"打印失败：{e.stderr.decode() if e.stderr else str(e)}"
        result["file"] = source_result["file_path"]
    
    finally:
        # 清理临时文件
        if source_result.get("is_temp") and source_result.get("cloud_info"):
            try:
                temp_dir = source_result["cloud_info"]["temp_dir"]
                shutil.rmtree(temp_dir, ignore_errors=True)
            except:
                pass
    
    return result


def cleanup_temp_files():
    """清理临时文件目录"""
    import glob
    temp_dirs = glob.glob("/tmp/feishu_voucher_*")
    for d in temp_dirs:
        try:
            shutil.rmtree(d, ignore_errors=True)
        except:
            pass


# CLI 入口
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="凭证检索与打印工具（增强版）")
    subparsers = parser.add_subparsers(dest="command", help="命令")
    
    # search 命令
    search_parser = subparsers.add_parser("search", help="搜索记录")
    search_parser.add_argument("--app-token", "-a", required=True, help="多维表格应用 token")
    search_parser.add_argument("--table-id", "-t", required=True, help="表格 ID")
    search_parser.add_argument("--voucher-id", "-v", help="凭证 ID")
    search_parser.add_argument("--token", help="飞书 access token")
    search_parser.add_argument("--app-id", help="飞书应用 ID")
    search_parser.add_argument("--app-secret", help="飞书应用密钥")
    search_parser.add_argument("--limit", "-l", type=int, default=50, help="返回数量")
    search_parser.add_argument("--pretty", "-p", action="store_true", help="美化输出")
    
    # print 命令
    print_parser = subparsers.add_parser("print", help="打印凭证")
    print_parser.add_argument("--voucher-id", "-v", required=True, help="凭证 ID")
    print_parser.add_argument("--copies", "-n", type=int, default=1, help="打印份数")
    print_parser.add_argument("--app-token", "-a", help="多维表格应用 token")
    print_parser.add_argument("--table-id", "-t", help="表格 ID")
    print_parser.add_argument("--token", help="飞书 access token")
    print_parser.add_argument("--app-id", help="飞书应用 ID")
    print_parser.add_argument("--app-secret", help="飞书应用密钥")
    print_parser.add_argument("--no-info", action="store_true", help="不显示记录信息")
    print_parser.add_argument("--pretty", "-p", action="store_true", help="美化输出")
    print_parser.add_argument("--source", "-s", choices=["auto", "cloud", "local"], default="auto", help="源选择")
    
    # list 命令
    list_parser = subparsers.add_parser("list", help="列出带凭证的记录")
    list_parser.add_argument("--app-token", "-a", required=True, help="多维表格应用 token")
    list_parser.add_argument("--table-id", "-t", required=True, help="表格 ID")
    list_parser.add_argument("--token", help="飞书 access token")
    list_parser.add_argument("--app-id", help="飞书应用 ID")
    list_parser.add_argument("--app-secret", help="飞书应用密钥")
    list_parser.add_argument("--year", "-y", help="年份")
    list_parser.add_argument("--month", "-m", help="月份")
    list_parser.add_argument("--limit", "-l", type=int, default=100, help="返回数量")
    list_parser.add_argument("--pretty", "-p", action="store_true", help="美化输出")
    
    args = parser.parse_args()
    
    if args.command == "search":
        filters = {}
        if args.voucher_id:
            filters["凭证 ID"] = args.voucher_id
        
        token = args.token
        if not token and args.app_id and args.app_secret:
            token = get_tenant_access_token(args.app_id, args.app_secret)
        
        result = search_records(
            app_token=args.app_token,
            table_id=args.table_id,
            token=token,
            filters=filters if filters else None,
            limit=args.limit
        )
    
    elif args.command == "print":
        token = args.token
        if not token and args.app_id and args.app_secret:
            token = get_tenant_access_token(args.app_id, args.app_secret)
        
        result = print_by_voucher_id(
            voucher_id=args.voucher_id,
            app_token=args.app_token,
            table_id=args.table_id,
            token=token,
            app_id=args.app_id,
            app_secret=args.app_secret,
            copies=args.copies,
            show_info=not args.no_info,
            prefer_source=args.source
        )
    
    elif args.command == "list":
        token = args.token
        if not token and args.app_id and args.app_secret:
            token = get_tenant_access_token(args.app_id, args.app_secret)
        
        result = list_records_with_vouchers(
            app_token=args.app_token,
            table_id=args.table_id,
            token=token,
            year=args.year,
            month=args.month,
            limit=args.limit
        )
    
    else:
        parser.print_help()
        sys.exit(0)
    
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    
    if "error" in result or result.get("success") == False:
        sys.exit(1)
