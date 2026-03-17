#!/usr/bin/env python3
"""
飞书机器人事件处理器
接收飞书消息事件，处理图片并调用识别和写入脚本
"""

import argparse
import base64
import hashlib
import hmac
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

try:
    import requests
    from flask import Flask, request, jsonify
except ImportError:
    print("错误：请先安装依赖：pip install requests flask")
    sys.exit(1)

# 导入其他脚本的函数
from recognize_image import recognize_image
from write_bitable import write_record, get_tenant_access_token


app = Flask(__name__)

# 配置（从环境变量读取）
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
FEISHU_APP_ID = os.getenv("FEISHU_APP_ID", "")
FEISHU_APP_SECRET = os.getenv("FEISHU_APP_SECRET", "")
BITABLE_APP_TOKEN = os.getenv("BITABLE_APP_TOKEN", "")
BITABLE_TABLE_ID = os.getenv("BITABLE_TABLE_ID", "")
ENCRYPTION_KEY = os.getenv("FEISHU_ENCRYPTION_KEY", "")  # 可选，事件订阅加密


def verify_signature(timestamp: str, nonce: str, signature: str, body: bytes) -> bool:
    """验证飞书请求签名"""
    if not ENCRYPTION_KEY:
        return True  # 未配置加密密钥时跳过验证
    
    sign_str = timestamp + nonce + ENCRYPTION_KEY + body.decode('utf-8')
    expected_signature = hashlib.sha256(sign_str.encode('utf-8')).hexdigest()
    return hmac.compare_digest(signature, expected_signature)


def download_image_from_feishu(token: str, file_key: str) -> str:
    """从飞书下载图片到临时文件"""
    url = f"https://open.feishu.cn/open-apis/im/v1/messages/{file_key}/resources"
    
    headers = {"Authorization": f"Bearer {token}"}
    params = {"type": "image"}
    
    response = requests.get(url, headers=headers, params=params)
    
    if response.status_code != 200:
        raise Exception(f"下载图片失败：{response.status_code}")
    
    # 保存到临时文件
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
    temp_file.write(response.content)
    temp_file.close()
    
    return temp_file.name


def send_message(token: str, chat_id: str, content: dict, msg_type: str = "text") -> dict:
    """发送飞书消息"""
    url = "https://open.feishu.cn/open-apis/im/v1/messages"
    
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "receive_id": chat_id,
        "msg_type": msg_type,
        "content": json.dumps(content)
    }
    
    params = {"receive_id_type": "chat_id"}
    
    response = requests.post(url, headers=headers, params=params, json=payload)
    return response.json()


def process_image_message(event: dict) -> dict:
    """处理图片消息"""
    message = event.get("message", {})
    chat_id = message.get("chat_id")
    message_id = message.get("message_id")
    
    # 解析消息内容
    content = json.loads(message.get("content", "{}"))
    
    # 获取图片信息
    image_keys = []
    if "image_key" in content:
        image_keys.append(content["image_key"])
    
    # 飞书 v2 消息格式
    if "items" in content:
        for item in content["items"]:
            if item.get("type") == "image" and "image_key" in item:
                image_keys.append(item["image_key"])
    
    if not image_keys:
        return {"error": "消息中没有图片"}
    
    # 获取 token
    token = get_tenant_access_token(FEISHU_APP_ID, FEISHU_APP_SECRET)
    
    results = []
    
    for image_key in image_keys:
        try:
            # 下载图片
            image_path = download_image_from_feishu(token, image_key)
            
            # 识别图片
            recognition_result = recognize_image(image_path, DASHSCOPE_API_KEY)
            
            if "error" in recognition_result:
                results.append({
                    "image_key": image_key,
                    "status": "failed",
                    "error": recognition_result["error"]
                })
                continue
            
            # 写入多维表格
            write_result = write_record(
                recognition_result=recognition_result,
                app_token=BITABLE_APP_TOKEN,
                table_id=BITABLE_TABLE_ID,
                token=token,
                image_path=image_path
            )
            
            # 清理临时文件
            try:
                os.unlink(image_path)
            except:
                pass
            
            results.append({
                "image_key": image_key,
                "status": "success",
                "type": recognition_result.get("type_name"),
                "amount": recognition_result.get("amount"),
                "record_id": write_result.get("record_id")
            })
            
        except Exception as e:
            results.append({
                "image_key": image_key,
                "status": "error",
                "error": str(e)
            })
    
    return {"results": results}


def format_reply(results: list) -> str:
    """格式化回复消息"""
    lines = []
    
    for r in results:
        if r["status"] == "success":
            lines.append(f"✅ 已识别：{r['type']}")
            lines.append(f"💰 金额：¥{r['amount']:.2f}")
            lines.append(f"📊 已记入报销记录表")
        elif r["status"] == "failed":
            lines.append(f"❌ 识别失败：{r.get('error', '未知错误')}")
        else:
            lines.append(f"⚠️ 错误：{r.get('error', '未知错误')}")
        lines.append("")
    
    return "\n".join(lines)


@app.route("/feishu/event", methods=["POST"])
def handle_event():
    """处理飞书事件订阅"""
    # 验证签名
    signature = request.headers.get("X-Lark-Signature", "")
    timestamp = request.headers.get("X-Lark-Request-Timestamp", "")
    nonce = request.headers.get("X-Lark-Request-Nonce", "")
    
    if not verify_signature(timestamp, nonce, signature, request.data):
        return jsonify({"error": "Invalid signature"}), 401
    
    # 解析事件
    event_data = request.json
    event_type = event_data.get("type")
    
    # URL 验证挑战
    if event_type == "url_verification":
        challenge = event_data.get("challenge")
        return jsonify({"challenge": challenge})
    
    # 消息接收事件
    if event_type == "im.message.receive_v1":
        event = event_data.get("event", {})
        message = event.get("message", {})
        
        # 只处理图片消息
        if message.get("message_type") != "image":
            return jsonify({"success": True})
        
        # 处理图片
        result = process_image_message(event)
        
        # 发送回复
        token = get_tenant_access_token(FEISHU_APP_ID, FEISHU_APP_SECRET)
        chat_id = message.get("chat_id")
        reply_text = format_reply(result.get("results", []))
        
        if reply_text:
            send_message(token, chat_id, {"text": reply_text}, "text")
        
        return jsonify({"success": True})
    
    return jsonify({"success": True})


@app.route("/health", methods=["GET"])
def health_check():
    """健康检查"""
    return jsonify({"status": "ok", "timestamp": datetime.now().isoformat()})


def main():
    parser = argparse.ArgumentParser(description="飞书报销机器人事件处理器")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址")
    parser.add_argument("--port", type=int, default=5000, help="监听端口")
    parser.add_argument("--debug", action="store_true", help="调试模式")
    
    args = parser.parse_args()
    
    # 检查必要配置
    required_vars = ["DASHSCOPE_API_KEY", "FEISHU_APP_ID", "FEISHU_APP_SECRET", "BITABLE_APP_TOKEN", "BITABLE_TABLE_ID"]
    missing = [var for var in required_vars if not os.getenv(var)]
    
    if missing:
        print(f"错误：缺少必要环境变量：{', '.join(missing)}")
        sys.exit(1)
    
    print(f"启动飞书报销机器人，监听 {args.host}:{args.port}")
    app.run(host=args.host, port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
