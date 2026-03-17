#!/usr/bin/env python3
"""
凭证标记生成器
生成唯一凭证 ID 并管理本地存储路径
格式：RP{YYYYMMDDHHMMSS}_{随机 4 位}
例：RP20260315151100_A7B3
"""

import os
import random
import string
from datetime import datetime
from pathlib import Path


# 基础存储路径
VOUCHER_ROOT = Path.home() / ".openclaw" / "workspace" / "reimbursement-vouchers"


def generate_voucher_id() -> str:
    """
    生成唯一凭证标记
    格式：RP{YYYYMMDDHHMMSS}_{随机 4 位}
    """
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"RP{timestamp}_{random_suffix}"


def get_storage_path(voucher_id: str) -> Path:
    """
    根据凭证 ID 生成分层存储路径
    例：RP20260315151100_A7B3 → ~/.openclaw/workspace/reimbursement-vouchers/2026/03/
    """
    # 从 ID 中提取年月：RP20260315151100_A7B3
    year = voucher_id[2:6]  # 2026
    month = voucher_id[6:8]  # 03
    
    storage_dir = VOUCHER_ROOT / year / month
    storage_dir.mkdir(parents=True, exist_ok=True)
    
    return storage_dir


def save_voucher_image(image_path: str, voucher_id: str = None) -> dict:
    """
    保存凭证图片到本地存储
    
    Args:
        image_path: 原始图片路径
        voucher_id: 凭证 ID（可选，不传则自动生成）
    
    Returns:
        {
            "success": True,
            "voucher_id": "RP20260315151100_A7B3",
            "local_path": "/home/user/.openclaw/workspace/reimbursement-vouchers/2026/03/RP20260315151100_A7B3.jpg",
            "relative_path": "2026/03/RP20260315151100_A7B3.jpg"
        }
    """
    try:
        # 生成或复用凭证 ID
        if not voucher_id:
            voucher_id = generate_voucher_id()
        
        # 获取存储目录
        storage_dir = get_storage_path(voucher_id)
        
        # 确定文件扩展名
        src_path = Path(image_path)
        extension = src_path.suffix.lower()
        if extension not in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
            extension = '.jpg'  # 默认
        
        # 目标文件路径
        filename = f"{voucher_id}{extension}"
        target_path = storage_dir / filename
        
        # 复制文件
        import shutil
        shutil.copy2(src_path, target_path)
        
        # 计算相对路径（用于存储到表格）
        relative_path = str(target_path.relative_to(VOUCHER_ROOT))
        
        return {
            "success": True,
            "voucher_id": voucher_id,
            "local_path": str(target_path.absolute()),
            "relative_path": relative_path,
            "filename": filename
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def find_voucher_by_id(voucher_id: str) -> dict:
    """
    根据凭证 ID 查找本地文件
    
    Args:
        voucher_id: 凭证 ID，如 RP20260315151100_A7B3
    
    Returns:
        {
            "found": True,
            "local_path": "/home/user/.../RP20260315151100_A7B3.jpg",
            "exists": True
        }
    """
    try:
        storage_dir = get_storage_path(voucher_id)
        
        # 查找匹配的文件（支持不同扩展名）
        for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
            file_path = storage_dir / f"{voucher_id}{ext}"
            if file_path.exists():
                return {
                    "found": True,
                    "local_path": str(file_path.absolute()),
                    "exists": True,
                    "filename": file_path.name
                }
        
        return {
            "found": True,  # 路径正确但文件不存在
            "exists": False,
            "expected_path": str(storage_dir / f"{voucher_id}*")
        }
        
    except Exception as e:
        return {
            "found": False,
            "error": str(e)
        }


def print_voucher(voucher_id: str, copies: int = 1) -> dict:
    """
    打印凭证（调用系统打印命令）
    
    Args:
        voucher_id: 凭证 ID
        copies: 打印份数
    
    Returns:
        打印结果
    """
    result = find_voucher_by_id(voucher_id)
    
    if not result.get("exists"):
        return {
            "success": False,
            "error": f"未找到凭证文件：{voucher_id}"
        }
    
    local_path = result["local_path"]
    
    # 检测操作系统并调用打印命令
    import platform
    import subprocess
    
    system = platform.system()
    
    try:
        if system == "Linux":
            # Linux 使用 lp 命令
            cmd = ["lp", "-n", str(copies), local_path]
        elif system == "Darwin":  # macOS
            cmd = ["lp", "-n", str(copies), local_path]
        elif system == "Windows":
            # Windows 使用 PowerShell
            cmd = ["powershell", "-Command", f"Start-Process -FilePath '{local_path}' -VerbName print"]
        else:
            return {
                "success": False,
                "error": f"不支持的操作系统：{system}"
            }
        
        subprocess.run(cmd, check=True, capture_output=True)
        
        return {
            "success": True,
            "message": f"已发送打印任务：{voucher_id} ({copies}份)",
            "file": local_path
        }
        
    except FileNotFoundError:
        return {
            "success": False,
            "error": "未找到打印命令，请确保系统已配置打印机",
            "file": local_path
        }
    except subprocess.CalledProcessError as e:
        return {
            "success": False,
            "error": f"打印失败：{e.stderr.decode() if e.stderr else str(e)}",
            "file": local_path
        }


def list_vouchers(year: str = None, month: str = None) -> list:
    """
    列出指定时间范围内的所有凭证
    
    Args:
        year: 年份（如 "2026"），不传则列出所有
        month: 月份（如 "03"），需与 year 一起使用
    
    Returns:
        凭证列表
    """
    vouchers = []
    
    if not VOUCHER_ROOT.exists():
        return vouchers
    
    # 确定搜索范围
    if year and month:
        search_dirs = [VOUCHER_ROOT / year / month]
    elif year:
        search_dirs = [VOUCHER_ROOT / year / m for m in os.listdir(VOUCHER_ROOT / year) if os.path.isdir(VOUCHER_ROOT / year / m)]
    else:
        # 遍历所有年份和月份
        search_dirs = []
        for y in os.listdir(VOUCHER_ROOT):
            year_dir = VOUCHER_ROOT / y
            if os.path.isdir(year_dir):
                for m in os.listdir(year_dir):
                    month_dir = year_dir / m
                    if os.path.isdir(month_dir):
                        search_dirs.append(month_dir)
    
    # 收集凭证
    for dir_path in search_dirs:
        if dir_path.exists():
            for file in dir_path.iterdir():
                if file.is_file() and file.suffix.lower() in ['.jpg', '.jpeg', '.png', '.gif', '.webp']:
                    voucher_id = file.stem  # 不含扩展名
                    vouchers.append({
                        "voucher_id": voucher_id,
                        "filename": file.name,
                        "path": str(file.absolute()),
                        "year": voucher_id[2:6],
                        "month": voucher_id[6:8],
                        "day": voucher_id[8:10],
                        "time": voucher_id[10:15]
                    })
    
    # 按时间排序
    vouchers.sort(key=lambda x: x["voucher_id"], reverse=True)
    
    return vouchers


# CLI 入口
if __name__ == "__main__":
    import argparse
    import json
    
    parser = argparse.ArgumentParser(description="凭证标记管理工具")
    subparsers = parser.add_subparsers(dest="command", help="命令")
    
    # generate 命令
    gen_parser = subparsers.add_parser("generate", help="生成新凭证 ID")
    gen_parser.add_argument("--image", "-i", help="图片路径（保存并返回 ID）")
    gen_parser.add_argument("--pretty", "-p", action="store_true", help="美化输出")
    
    # find 命令
    find_parser = subparsers.add_parser("find", help="查找凭证")
    find_parser.add_argument("--id", required=True, help="凭证 ID")
    find_parser.add_argument("--pretty", "-p", action="store_true", help="美化输出")
    
    # print 命令
    print_parser = subparsers.add_parser("print", help="打印凭证")
    print_parser.add_argument("--id", required=True, help="凭证 ID")
    print_parser.add_argument("--copies", "-n", type=int, default=1, help="打印份数")
    print_parser.add_argument("--pretty", "-p", action="store_true", help="美化输出")
    
    # list 命令
    list_parser = subparsers.add_parser("list", help="列出凭证")
    list_parser.add_argument("--year", "-y", help="年份")
    list_parser.add_argument("--month", "-m", help="月份")
    list_parser.add_argument("--pretty", "-p", action="store_true", help="美化输出")
    
    args = parser.parse_args()
    
    if args.command == "generate":
        if args.image:
            result = save_voucher_image(args.image)
        else:
            result = {"success": True, "voucher_id": generate_voucher_id()}
    
    elif args.command == "find":
        result = find_voucher_by_id(args.id)
    
    elif args.command == "print":
        result = print_voucher(args.id, args.copies)
    
    elif args.command == "list":
        result = list_vouchers(args.year, args.month)
    
    else:
        parser.print_help()
        sys.exit(0)
    
    # 输出
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    
    if "error" in result or result.get("success") == False:
        sys.exit(1)
