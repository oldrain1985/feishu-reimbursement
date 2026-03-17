# 邮箱配置 - 报销助手

## 📧 当前配置

**邮箱地址：** zhouruofp1985@163.com  
**邮箱服务商：** 163 邮箱  
**IMAP 服务器：** imap.163.com:993 (SSL)

---

## ⚠️ 需要完成的操作

### 步骤 1：开启 163 邮箱 IMAP 服务

1. **登录 163 邮箱网页版**
   - 访问：https://mail.163.com/
   - 登录账号：zhouruofp1985

2. **开启 IMAP 服务**
   - 点击顶部"设置"
   - 选择"POP3/SMTP/IMAP"
   - 找到"IMAP/SMTP 服务"
   - 点击"开启"

3. **获取授权码**
   - 点击"客户端授权密码"
   - 点击"设置授权码"
   - 按提示发送短信验证
   - 设置授权码（字母 + 数字组合，至少 8 位）
   - **复制授权码**（只显示一次！）

---

### 步骤 2：配置环境变量

将以下内容添加到 `~/.bashrc`：

```bash
# 163 邮箱配置
export EMAIL_ADDRESS="zhouruofp1985@163.com"
export EMAIL_PASSWORD="YOUR_AUTH_CODE"      # 替换为你的授权码
export EMAIL_IMAP_SERVER="imap.163.com"
export EMAIL_IMAP_PORT="993"
export EMAIL_USE_SSL="true"

# 报销助手配置
export DASHSCOPE_API_KEY="sk-eb0a2889e11b42268ef0a6869b8613dd"
export FEISHU_APP_ID="cli_a925649eb9b15cc2"
export FEISHU_APP_SECRET="fMwWuDxnYkUu7zhYsX1fWcKoNrF7cyhz"
export BITABLE_APP_TOKEN="JN4CbZX0jaXRIjsBPBLcjMkNnog"
export BITABLE_TABLE_ID="tblbjzVa4ehgVGpK"
```

**使配置生效：**
```bash
source ~/.bashrc
```

---

### 步骤 3：测试邮箱连接

```bash
cd ~/.openclaw/workspace/skills/feishu-reimbursement
python3 scripts/email_monitor.py
```

**预期输出：**
```
============================================================
📧 邮箱发票自动检测
============================================================

1️⃣ 连接邮箱：zhouruofp1985@163.com
   服务器：imap.163.com:993
   ✅ 登录成功

2️⃣ 找到 XX 封邮件（最近 7 天）

📧 发票邮件：电子发票 - 餐饮费
   发件人：某某餐厅 <invoice@restaurant.com>
   
   📎 下载附件...
  📎 下载附件：invoice.jpg
   ✅ 下载 1 个附件

   🔍 识别：/tmp/feishu-reimbursement-email/xxx_invoice.jpg
   ✅ 识别成功：¥280.0
   📝 写入飞书...
   ✅ 写入成功：recvdyXXXXXX

============================================================
✅ 检查完成！
   新增发票：X 张
============================================================
```

---

### 步骤 4：配置定时任务（自动检查）

```bash
crontab -e
```

添加以下行：

```bash
# 每 30 分钟检查一次 163 邮箱的发票
*/30 * * * * cd /home/oldrain1985/.openclaw/workspace/skills/feishu-reimbursement && /usr/bin/python3 scripts/email_monitor.py >> /tmp/email_monitor_zhouruo.log 2>&1
```

**保存并退出**

---

## 🔍 发票邮件识别规则

系统会自动识别包含以下关键词的邮件：

**中文：** 发票、电子发票、增值税、账单、收据  
**英文：** invoice、receipt、e-invoice、fapiao

---

## 📊 状态管理

**状态文件位置：** `~/.openclaw/workspace/skills/feishu-reimbursement/scripts/email_state.json`

记录内容：
- 已处理的邮件 ID
- 最后检查时间

**重置状态（重新处理所有邮件）：**
```bash
rm ~/.openclaw/workspace/skills/feishu-reimbursement/scripts/email_state.json
```

---

## 🗂️ 临时文件

**附件下载目录：** `/tmp/feishu-reimbursement-email/`

建议每周清理一次：
```bash
find /tmp/feishu-reimbursement-email -type f -mtime +7 -delete
```

---

## ⚠️ 安全提示

1. **授权码不是登录密码**
   - 授权码可以在 163 邮箱设置中随时重置
   - 授权码权限受限，更安全

2. **建议专用邮箱**
   - 此邮箱专门用于接收发票
   - 不要用于其他用途

3. **定期更换授权码**
   - 每 3-6 个月更换一次

4. **保护配置文件**
   ```bash
   chmod 600 ~/.bashrc
   ```

---

## 🐛 常见问题

### Q: 登录失败？
**A:** 
- 确认使用授权码（不是登录密码）
- 确认 IMAP 服务已开启
- 检查邮箱地址是否正确

### Q: 找不到附件？
**A:** 
- 检查邮件是否真的有附件
- 确认附件格式是图片（jpg/png）或 PDF
- 有些邮箱会把图片显示为 inline

### Q: 识别失败？
**A:** 
- 检查 DASHSCOPE_API_KEY 是否正确
- 确认阿里百炼账户有余额
- 检查网络连接

---

## 📞 获取帮助

遇到问题时：
1. 查看日志：`tail /tmp/email_monitor_zhouruo.log`
2. 检查状态：`cat scripts/email_state.json`
3. 重置状态：`rm scripts/email_state.json`

---

**配置完成后，系统会自动监控 zhouruofp1985@163.com 邮箱中的发票！** 🚀
