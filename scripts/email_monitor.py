#!/usr/bin/env python3
"""
邮箱发票自动检测脚本
支持：
- IMAP 协议（QQ 邮箱、163 邮箱、Gmail、Outlook 等）
- 自动下载发票附件
- 调用 OCR 识别
- 写入飞书多维表格
- 标记已处理邮件
"""

import imaplib
import email
import os
import sys
import json
import base64
import re
from datetime import datetime, timedelta
from pathlib import Path
from email.header import decode_header

try:
    import requests
except ImportError:
    print("错误：请先安装 requests: pip install requests")
    sys.exit(1)

# 配置（从环境变量或配置文件读取）
EMAIL_CONFIG = {
    "imap_server": os.getenv("EMAIL_IMAP_SERVER", "imap.qq.com"),  # QQ 邮箱：imap.qq.com, 163: imap.163.com, Gmail: imap.gmail.com
    "imap_port": int(os.getenv("EMAIL_IMAP_PORT", "993")),
    "email_address": os.getenv("EMAIL_ADDRESS", ""),
    "password": os.getenv("EMAIL_PASSWORD", ""),  # 使用授权码，不是登录密码
    "use_ssl": os.getenv("EMAIL_USE_SSL", "true").lower() == "true",
}

# 飞书配置
FEISHU_CONFIG = {
    "app_id": os.getenv("FEISHU_APP_ID", "cli_a925649eb9b15cc2"),
    "app_secret": os.getenv("FEISHU_APP_SECRET", "fMwWuDxnYkUu7zhYsX1fWcKoNrF7cyhz"),
    "app_token": os.getenv("BITABLE_APP_TOKEN", "JN4CbZX0jaXRIjsBPBLcjMkNnog"),
    "table_id": os.getenv("BITABLE_TABLE_ID", "tblbjzVa4ehgVGpK"),
}

# 阿里百炼配置
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")

# 临时目录
TEMP_DIR = Path("/tmp/feishu-reimbursement-email")
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# 状态文件（记录已处理的邮件）
STATE_FILE = Path(__file__).parent / "email_state.json"


def load_state():
    """加载已处理邮件状态"""
    if STATE_FILE.exists():
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"processed_emails": []}


def save_state(state):
    """保存已处理邮件状态"""
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def decode_mime_words(s):
    """解码 MIME 编码的字符串"""
    if not s:
        return ""
    decoded = []
    for word, encoding in decode_header(s):
        if isinstance(word, bytes):
            decoded.append(word.decode(encoding or "utf-8", errors="ignore"))
        else:
            decoded.append(word)
    return "".join(decoded)


def get_tenant_access_token():
    """获取飞书应用 token"""
    token_url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    token_result = requests.post(token_url, json={
        "app_id": FEISHU_CONFIG["app_id"],
        "app_secret": FEISHU_CONFIG["app_secret"]
    }).json()
    return token_result["tenant_access_token"]


def extract_email_addresses(text):
    """从文本中提取邮箱地址"""
    pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    return re.findall(pattern, text)


def check_email_for_invoice(msg):
    """
    检查邮件是否包含发票相关信息
    
    Returns:
        {"is_invoice": bool, "subject": str, "from": str, "date": str}
    """
    subject = decode_mime_words(msg.get("Subject", ""))
    from_ = decode_mime_words(msg.get("From", ""))
    date_str = msg.get("Date", "")
    
    # 发票关键词
    invoice_keywords = [
        "发票", "电子发票", "增值税", "账单", "收据",
        "invoice", "receipt", "e-invoice", "fapiao"
    ]
    
    # 检查主题和发件人
    text_to_check = f"{subject} {from_}".lower()
    
    is_invoice = any(keyword in text_to_check for keyword in invoice_keywords)
    
    return {
        "is_invoice": is_invoice,
        "subject": subject,
        "from": from_,
        "date": date_str
    }


def download_attachments(msg, save_dir: Path) -> list:
    """
    下载邮件附件
    
    Returns:
        附件文件路径列表
    """
    attachments = []
    
    def walk_parts(parts):
        for part in parts:
            if part.is_multipart():
                walk_parts(part.get_payload())
            else:
                content_disposition = part.get("Content-Disposition")
                if content_disposition and ("attachment" in content_disposition.lower() or "inline" in content_disposition.lower()):
                    filename = part.get_filename()
                    if filename:
                        filename = decode_mime_words(filename)
                        
                        # 只处理图片格式
                        if any(filename.lower().endswith(ext) for ext in [".jpg", ".jpeg", ".png", ".gif", ".pdf"]):
                            # 解码文件名（防止中文乱码）
                            filename = re.sub(r'[^\w\u4e00-\u9fff\.\-]', '_', filename)
                            
                            filepath = save_dir / f"{datetime.now().timestamp()}_{filename}"
                            
                            try:
                                data = part.get_payload(decode=True)
                                if data:
                                    with open(filepath, "wb") as f:
                                        f.write(data)
                                    attachments.append(str(filepath))
                                    print(f"  📎 下载附件：{filename}")
                            except Exception as e:
                                print(f"  ⚠️  下载失败：{filename} - {e}")
    
    if msg.is_multipart():
        walk_parts(msg.get_payload())
    else:
        # 单部分邮件
        content_disposition = msg.get("Content-Disposition")
        if content_disposition and "attachment" in content_disposition.lower():
            filename = msg.get_filename()
            if filename:
                filename = decode_mime_words(filename)
                filepath = save_dir / filename
                data = msg.get_payload(decode=True)
                if data:
                    with open(filepath, "wb") as f:
                        f.write(data)
                    attachments.append(str(filepath))
    
    return attachments


def recognize_invoice(image_path: str) -> dict:
    """调用阿里百炼识别发票"""
    if not DASHSCOPE_API_KEY:
        return {"error": "未配置 DASHSCOPE_API_KEY"}
    
    # 编码图片
    with open(image_path, "rb") as f:
        image_base64 = base64.b64encode(f.read()).decode("utf-8")
    
    # 调用 API
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation"
    headers = {"Authorization": f"Bearer {DASHSCOPE_API_KEY}", "Content-Type": "application/json"}
    
    prompt = """请分析这张发票/支付截图，提取 JSON 格式：
{
  "type": "invoice|payment|transfer|receipt",
  "amount": 数字，
  "date": "YYYY-MM-DD",
  "merchant": "商户名称",
  "details": {
    "invoice_code": "发票代码",
    "invoice_number": "发票号码",
    "issue_date": "开票日期",
    "total_amount": 总金额，
    "tax_amount": 税额，
    "seller_name": "销售方",
    "buyer_name": "购买方",
    "item_name": "商品名称"
  }
}"""
    
    payload = {
        "model": "qwen-vl-max",
        "input": {
            "messages": [{
                "role": "user",
                "content": [
                    {"image": f"data:image/jpeg;base64,{image_base64}"},
                    {"text": prompt}
                ]
            }]
        }
    }
    
    try:
        response = requests.post(url, headers=headers, json=payload, timeout=60)
        result = response.json()
        
        if response.status_code == 200:
            content = result["output"]["choices"][0]["message"]["content"][0]["text"]
            content = content.strip().strip("```json").strip("```").strip()
            return json.loads(content)
        else:
            return {"error": f"API 调用失败：{response.status_code}"}
    except Exception as e:
        return {"error": f"识别失败：{str(e)}"}


def write_to_bitable(recognition_result: dict, email_info: dict) -> dict:
    """写入飞书多维表格"""
    tenant_token = get_tenant_access_token()
    headers = {"Authorization": f"Bearer {tenant_token}", "Content-Type": "application/json"}
    
    # 智能分类
    from classify_expense import classify_expense
    classification = classify_expense(recognition_result)
    
    # 转换日期
    date_str = recognition_result.get("date", datetime.now().strftime("%Y-%m-%d"))
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        timestamp_ms = int(dt.timestamp() * 1000)
    except:
        timestamp_ms = int(datetime.now().timestamp() * 1000)
    
    details = recognition_result.get("details", {})
    
    fields = {
        "单据类型": classification["单据类型"],
        "金额": float(recognition_result.get("amount", 0)),
        "交易日期": timestamp_ms,
        "商户": recognition_result.get("merchant", ""),
        "报销公司": classification["报销公司"],
        "费用大类": classification["费用大类"],
        "费用明细": classification["费用明细"],
        "状态": "待确认",
        "备注": f"邮箱自动识别 - {email_info.get('subject', '')} - {email_info.get('from', '')}",
    }
    
    # 发票字段
    if details.get("invoice_code"):
        fields["发票代码"] = details["invoice_code"]
    if details.get("invoice_number"):
        fields["发票号码"] = details["invoice_number"]
    if details.get("tax_amount"):
        fields["税额"] = float(details["tax_amount"])
    
    # 写入
    write_url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{FEISHU_CONFIG['app_token']}/tables/{FEISHU_CONFIG['table_id']}/records"
    
    response = requests.post(write_url, headers=headers, json={"fields": fields})
    return response.json()


def monitor_email():
    """监控邮箱并处理发票"""
    print("="*60)
    print("📧 邮箱发票自动检测")
    print("="*60)
    
    # 检查配置
    if not EMAIL_CONFIG["email_address"] or not EMAIL_CONFIG["password"]:
        print("\n❌ 未配置邮箱信息")
        print("\n请设置环境变量：")
        print("  export EMAIL_ADDRESS='your@email.com'")
        print("  export EMAIL_PASSWORD='your_password_or_auth_code'")
        print("  export EMAIL_IMAP_SERVER='imap.qq.com'  # 或其他")
        print("  export DASHSCOPE_API_KEY='sk-xxx'")
        return
    
    # 加载状态
    state = load_state()
    processed_ids = state.get("processed_emails", [])
    
    print(f"\n1️⃣ 连接邮箱：{EMAIL_CONFIG['email_address']}")
    print(f"   服务器：{EMAIL_CONFIG['imap_server']}:{EMAIL_CONFIG['imap_port']}")
    
    try:
        # 连接 IMAP
        if EMAIL_CONFIG["use_ssl"]:
            mail = imaplib.IMAP4_SSL(EMAIL_CONFIG["imap_server"], EMAIL_CONFIG["imap_port"])
        else:
            mail = imaplib.IMAP4(EMAIL_CONFIG["imap_server"], EMAIL_CONFIG["imap_port"])
        
        # 登录
        mail.login(EMAIL_CONFIG["email_address"], EMAIL_CONFIG["password"])
        print(f"   ✅ 登录成功")
        
        # 选择收件箱
        status, mailbox = mail.select("INBOX")
        if status != "OK":
            print(f"   ❌ 选择收件箱失败：{mailbox}")
            return
        print(f"   ✅ 收件箱已选择")
        
        # 搜索未读邮件（最近 7 天）
        since_date = (datetime.now() - timedelta(days=7)).strftime("%d-%b-%Y")
        status, messages = mail.search(None, f'(SINCE "{since_date}")')
        
        if status != "OK":
            print(f"   ❌ 搜索失败")
            return
        
        email_ids = messages[0].split()
        print(f"\n2️⃣ 找到 {len(email_ids)} 封邮件（最近 7 天）")
        
        # 处理每封邮件
        processed_count = 0
        invoice_count = 0
        
        for e_id in email_ids:
            email_id = e_id.decode()
            
            # 跳过已处理的
            if email_id in processed_ids:
                processed_count += 1
                continue
            
            # 获取邮件
            status, msg_data = mail.fetch(e_id, "(RFC822)")
            if status != "OK":
                continue
            
            # 解析邮件
            msg = email.message_from_bytes(msg_data[0][1])
            
            # 检查是否发票邮件
            email_info = check_email_for_invoice(msg)
            
            if email_info["is_invoice"]:
                print(f"\n📧 发票邮件：{email_info['subject']}")
                print(f"   发件人：{email_info['from']}")
                print(f"   日期：{email_info['date']}")
                
                # 下载附件
                print(f"\n   📎 下载附件...")
                save_dir = TEMP_DIR / email_id
                save_dir.mkdir(parents=True, exist_ok=True)
                attachments = download_attachments(msg, save_dir)
                
                if attachments:
                    print(f"   ✅ 下载 {len(attachments)} 个附件")
                    
                    # 识别每个附件
                    for attachment in attachments:
                        print(f"\n   🔍 识别：{attachment}")
                        recognition = recognize_invoice(attachment)
                        
                        if "error" not in recognition:
                            print(f"   ✅ 识别成功：¥{recognition.get('amount')}")
                            
                            # 写入飞书
                            print(f"   📝 写入飞书...")
                            write_result = write_to_bitable(recognition, email_info)
                            
                            if write_result.get("code") == 0:
                                record_id = write_result["data"]["record"]["id"]
                                print(f"   ✅ 写入成功：{record_id}")
                                invoice_count += 1
                            else:
                                print(f"   ❌ 写入失败：{write_result}")
                        else:
                            print(f"   ⚠️  识别失败：{recognition['error']}")
                else:
                    print(f"   ⚠️  无附件")
                
                # 标记为已处理
                processed_ids.append(email_id)
        
        # 保存状态
        state["processed_emails"] = processed_ids[-1000:]  # 只保留最近 1000 条
        state["last_check"] = datetime.now().isoformat()
        save_state(state)
        
        print(f"\n" + "="*60)
        print(f"✅ 检查完成！")
        print(f"   总邮件数：{len(email_ids)}")
        print(f"   已处理：{processed_count}")
        print(f"   新增发票：{invoice_count} 张")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ 错误：{e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            mail.close()
            mail.logout()
        except:
            pass


if __name__ == "__main__":
    monitor_email()
