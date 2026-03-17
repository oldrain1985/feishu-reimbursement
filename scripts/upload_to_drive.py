#!/usr/bin/env python3
"""
飞书云盘上传脚本
上传图片到飞书云盘，获取 file_token 用于关联到多维表格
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


def upload_file(file_path: str, parent_type: str = "folder", parent_id: str = None, token: str = None, app_id: str = None, app_secret: str = None) -> dict:
    """
    上传文件到飞书云盘
    
    Args:
        file_path: 本地文件路径
        parent_type: 父级类型 (folder/root)
        parent_id: 父级 ID（根目录可省略）
        token: 飞书 access token
        app_id: 飞书应用 ID
        app_secret: 飞书应用密钥
    
    Returns:
        上传结果，包含 file_token
    """
    # 获取 token
    if not token:
        if not app_id or not app_secret:
            return {"error": "需要提供 token 或 app_id+app_secret"}
        token = get_tenant_access_token(app_id, app_secret)
    
    try:
        # 检查文件是否存在
        if not os.path.exists(file_path):
            return {"error": f"文件不存在：{file_path}"}
        
        # 获取文件名和大小
        file_name = os.path.basename(file_path)
        file_size = os.path.getsize(file_path)
        
        # 第一步：创建上传任务
        create_url = f"{FEISHU_API_BASE}/drive/v1/medias/upload_request"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        # 确定文件类型
        ext = os.path.splitext(file_name)[1].lower()
        mime_type_map = {
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".png": "image/png",
            ".gif": "image/gif",
            ".webp": "image/webp",
            ".pdf": "application/pdf",
        }
        mime_type = mime_type_map.get(ext, "application/octet-stream")
        
        create_payload = {
            "file_name": file_name,
            "parent_type": parent_type,
            "parent_id": parent_id if parent_id else "root",
            "size": file_size,
            "content_type": mime_type
        }
        
        response = requests.post(create_url, headers=headers, json=create_payload)
        result = response.json()
        
        if result.get("code") != 0:
            return {"error": f"创建上传任务失败：{result}"}
        
        upload_id = result["data"]["upload_id"]
        file_token = result["data"]["file_token"]
        
        # 第二步：上传文件内容
        upload_url = f"{FEISHU_API_BASE}/drive/v1/medias/upload"
        upload_headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/octet-stream"
        }
        
        # 读取文件内容
        with open(file_path, "rb") as f:
            file_content = f.read()
        
        # 上传文件
        upload_params = {
            "upload_id": upload_id
        }
        
        response = requests.put(upload_url, headers=upload_headers, params=upload_params, data=file_content)
        result = response.json()
        
        if result.get("code") != 0:
            return {"error": f"上传文件失败：{result}"}
        
        # 上传成功
        return {
            "success": True,
            "file_token": file_token,
            "file_name": file_name,
            "file_size": file_size,
            "mime_type": mime_type,
            "upload_id": upload_id
        }
        
    except Exception as e:
        return {"error": f"上传异常：{str(e)}"}


def main():
    parser = argparse.ArgumentParser(description="上传文件到飞书云盘")
    parser.add_argument("--file", "-f", required=True, help="本地文件路径")
    parser.add_argument("--parent-id", help="父级文件夹 ID（默认根目录）")
    parser.add_argument("--token", help="飞书 access token")
    parser.add_argument("--app-id", help="飞书应用 ID")
    parser.add_argument("--app-secret", help="飞书应用密钥")
    parser.add_argument("--pretty", "-p", action="store_true", help="美化输出")
    
    args = parser.parse_args()
    
    # 上传文件
    result = upload_file(
        file_path=args.file,
        parent_id=args.parent_id,
        token=args.token,
        app_id=args.app_id,
        app_secret=args.app_secret
    )
    
    # 输出结果
    print(json.dumps(result, ensure_ascii=False, indent=2 if args.pretty else None))
    
    if "error" in result:
        sys.exit(1)


if __name__ == "__main__":
    main()
