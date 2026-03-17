#!/usr/bin/env python3
"""
测试云盘上传功能
"""

import sys
import os

# 添加脚本目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scripts.upload_to_drive import upload_file

# 配置
APP_ID = "cli_a925649eb9b15cc2"
APP_SECRET = "fMwWuDxnYkUu7zhYsX1fWcKoNrF7cyhz"

# 创建测试图片（如果不存在）
test_image = "/tmp/test_invoice.jpg"
if not os.path.exists(test_image):
    print(f"⚠️  测试图片不存在：{test_image}")
    print("请先准备一张测试图片，或使用真实发票图片测试")
    print("\n使用方法:")
    print(f"python3 scripts/upload_to_drive.py --file /path/to/your/image.jpg --app-id {APP_ID} --app-secret {APP_SECRET} --pretty")
    sys.exit(1)

print("=" * 60)
print("📁 测试飞书云盘上传")
print("=" * 60)

print(f"\n1️⃣  上传文件：{test_image}")
print(f"   应用 ID: {APP_ID}")

result = upload_file(
    file_path=test_image,
    app_id=APP_ID,
    app_secret=APP_SECRET
)

if result.get("success"):
    print("\n✅ 上传成功！")
    print(f"   文件名：{result['file_name']}")
    print(f"   文件大小：{result['file_size']} bytes")
    print(f"   文件类型：{result['mime_type']}")
    print(f"   file_token: {result['file_token']}")
    print("\n📊 下一步：使用 file_token 写入多维表格")
    print(f"   python3 scripts/write_bitable_v2.py --app-token JN4CbZX0jaXRIjsBPBLcjMkNnog --table-id tblbjzVa4ehgVGpK --data '{{\"amount\":100}}' --app-id {APP_ID} --app-secret {APP_SECRET}")
else:
    print("\n❌ 上传失败！")
    print(f"   错误：{result.get('error', 'unknown')}")
    sys.exit(1)

print("\n" + "=" * 60)
