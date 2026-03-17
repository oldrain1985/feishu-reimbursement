# 📧 邮箱自动检测配置指南

## ✅ 功能说明

报销助手现在可以：
1. **自动监控指定邮箱** - 定期检查新邮件
2. **识别发票邮件** - 自动判断邮件是否包含发票
3. **下载附件** - 自动下载发票图片/PDF
4. **OCR 识别** - 调用阿里百炼识别发票信息
5. **智能分类** - 自动判断费用大类/明细
6. **写入飞书** - 自动写入多维表格
7. **去重** - 避免重复处理同一封邮件

---

## 🔧 配置步骤

### 步骤 1：获取邮箱授权码

#### QQ 邮箱
1. 登录 QQ 邮箱网页版
2. 设置 → 账户
3. 找到"POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV 服务"
4. 开启"IMAP/SMTP 服务"
5. 点击"生成授权码"
6. 按提示发送短信验证
7. 复制生成的授权码（16 位字母）

#### 163 邮箱
1. 登录 163 邮箱网页版
2. 设置 → POP3/SMTP/IMAP
3. 开启"IMAP/SMTP 服务"
4. 点击"客户端授权密码"
5. 设置授权码（需要手机验证）

#### Gmail
1. 登录 Google 账户
2. 安全性 → 两步验证（必须先开启）
3. 应用专用密码
4. 生成应用专用密码

#### Outlook/Hotmail
1. 登录 Microsoft 账户
2. 安全性 → 高级安全选项
3. 创建新密码（应用密码）

---

### 步骤 2：配置环境变量

编辑 `~/.bashrc` 或 `~/.zshrc`：

```bash
# 邮箱配置
export EMAIL_ADDRESS="your_email@qq.com"           # 你的邮箱地址
export EMAIL_PASSWORD="your_auth_code"             # 授权码（不是登录密码！）
export EMAIL_IMAP_SERVER="imap.qq.com"             # IMAP 服务器
export EMAIL_IMAP_PORT="993"                       # IMAP 端口（SSL）
export EMAIL_USE_SSL="true"                        # 是否使用 SSL

# 常用邮箱服务器配置：
# QQ 邮箱：    imap.qq.com:993
# 163 邮箱：   imap.163.com:993
# Gmail:      imap.gmail.com:993
# Outlook:    outlook.office365.com:993

# 报销助手配置（已有）
export DASHSCOPE_API_KEY="sk-eb0a2889e11b42268ef0a6869b8613dd"
export FEISHU_APP_ID="cli_a925649eb9b15cc2"
export FEISHU_APP_SECRET="fMwWuDxnYkUu7zhYsX1fWcKoNrF7cyhz"
export BITABLE_APP_TOKEN="JN4CbZX0jaXRIjsBPBLcjMkNnog"
export BITABLE_TABLE_ID="tblbjzVa4ehgVGpK"
```

使配置生效：
```bash
source ~/.bashrc  # 或 source ~/.zshrc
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

1️⃣ 连接邮箱：your_email@qq.com
   服务器：imap.qq.com:993
   ✅ 登录成功

2️⃣ 找到 50 封邮件（最近 7 天）

📧 发票邮件：电子发票 - 餐饮费
   发件人：某某餐厅 <invoice@restaurant.com>
   日期：Wed, 11 Mar 2026 10:00:00 +0800

   📎 下载附件...
  📎 下载附件：invoice.jpg
   ✅ 下载 1 个附件

   🔍 识别：/tmp/feishu-reimbursement-email/123_invoice.jpg
   ✅ 识别成功：¥280.0
   📝 写入飞书...
   ✅ 写入成功：recvdyXXXXXX

============================================================
✅ 检查完成！
   总邮件数：50
   已处理：45
   新增发票：1 张
============================================================
```

---

### 步骤 4：配置定时任务（自动检查）

#### 方法 1：Cron（推荐）

```bash
crontab -e
```

添加以下行：

```bash
# 每 30 分钟检查一次邮箱
*/30 * * * * cd /home/oldrain1985/.openclaw/workspace/skills/feishu-reimbursement && /usr/bin/python3 scripts/email_monitor.py >> /tmp/email_monitor.log 2>&1
```

#### 方法 2：systemd 定时任务

创建服务文件 `/etc/systemd/system/feishu-email-monitor.service`：

```ini
[Unit]
Description=Feishu Email Invoice Monitor
After=network.target

[Service]
Type=oneshot
User=oldrain1985
Environment="EMAIL_ADDRESS=your_email@qq.com"
Environment="EMAIL_PASSWORD=your_auth_code"
Environment="EMAIL_IMAP_SERVER=imap.qq.com"
Environment="DASHSCOPE_API_KEY=sk-xxx"
Environment="FEISHU_APP_ID=cli_xxx"
Environment="FEISHU_APP_SECRET=xxx"
Environment="BITABLE_APP_TOKEN=JN4CbZX0jaXRIjsBPBLcjMkNnog"
Environment="BITABLE_TABLE_ID=tblbjzVa4ehgVGpK"
ExecStart=/usr/bin/python3 /home/oldrain1985/.openclaw/workspace/skills/feishu-reimbursement/scripts/email_monitor.py
```

创建定时器 `/etc/systemd/system/feishu-email-monitor.timer`：

```ini
[Unit]
Description=Run Feishu Email Monitor every 30 minutes
Requires=feishu-email-monitor.service

[Timer]
OnBootSec=5min
OnUnitActiveSec=30min
Unit=feishu-email-monitor.service

[Install]
WantedBy=timers.target
```

启动：
```bash
sudo systemctl daemon-reload
sudo systemctl enable feishu-email-monitor.timer
sudo systemctl start feishu-email-monitor.timer
```

---

## 📋 支持的邮箱服务商

| 邮箱服务商 | IMAP 服务器 | 端口 | SSL |
|-----------|------------|------|-----|
| QQ 邮箱 | imap.qq.com | 993 | ✅ |
| 163 邮箱 | imap.163.com | 993 | ✅ |
| 126 邮箱 | imap.126.com | 993 | ✅ |
| Gmail | imap.gmail.com | 993 | ✅ |
| Outlook/Hotmail | outlook.office365.com | 993 | ✅ |
| Yahoo | imap.mail.yahoo.com | 993 | ✅ |
| 新浪邮箱 | imap.sina.com | 993 | ✅ |
| 搜狐邮箱 | imap.sohu.com | 993 | ✅ |

---

## 🔍 发票邮件识别规则

系统会自动识别包含以下关键词的邮件：

**中文关键词：**
- 发票
- 电子发票
- 增值税
- 账单
- 收据

**英文关键词：**
- invoice
- receipt
- e-invoice
- fapiao

---

## 📊 状态管理

**状态文件位置：** `scripts/email_state.json`

记录内容：
- 已处理的邮件 ID
- 最后检查时间
- 处理统计

**重置状态（重新处理所有邮件）：**
```bash
rm scripts/email_state.json
```

---

## 🗂️ 临时文件管理

**临时目录：** `/tmp/feishu-reimbursement-email/`

自动下载的发票附件会保存在这里，建议定期清理：

```bash
# 清理 7 天前的临时文件
find /tmp/feishu-reimbursement-email -type f -mtime +7 -delete
```

---

## ⚠️ 安全注意事项

1. **使用授权码，不是登录密码**
   - 授权码可以在邮箱设置中随时重置
   - 授权码权限受限，更安全

2. **权限最小化**
   - 建议创建专用邮箱用于报销
   - 不要使用主邮箱

3. **定期更换授权码**
   - 每 3-6 个月更换一次

4. **保护配置文件**
   ```bash
   chmod 600 ~/.bashrc  # 限制权限
   ```

---

## 🐛 故障排查

### 问题 1：登录失败
```
❌ 错误：[AUTHENTICATIONFAILED]
```
**解决：**
- 检查是否使用授权码（不是登录密码）
- 确认 IMAP 服务已开启
- 检查邮箱地址是否正确

### 问题 2：连接超时
```
❌ 错误：Connection timed out
```
**解决：**
- 检查 IMAP 服务器和端口
- 确认防火墙允许出站连接
- 尝试使用 SSL（端口 993）

### 问题 3：找不到附件
```
⚠️  无附件
```
**解决：**
- 检查邮件是否真的有附件
- 确认附件格式是图片（jpg/png）或 PDF
- 有些邮箱会把图片显示为 inline，不是 attachment

### 问题 4：识别失败
```
⚠️  识别失败：API 调用失败
```
**解决：**
- 检查 DASHSCOPE_API_KEY 是否正确
- 确认阿里百炼账户有余额
- 检查网络连接

---

## 📖 相关文件

| 文件 | 说明 |
|------|------|
| `scripts/email_monitor.py` | 邮箱监控主脚本 |
| `scripts/email_state.json` | 已处理邮件状态 |
| `EMAIL_SETUP.md` | 本文档 |
| `/tmp/feishu-reimbursement-email/` | 临时附件目录 |

---

## 🎯 完整工作流程

```
定时任务触发
    ↓
连接邮箱 IMAP
    ↓
搜索未读邮件
    ↓
判断是否发票邮件？
    ├─ 否 → 跳过
    │
    └─ 是 → 下载附件
            ↓
        调用 OCR 识别
            ↓
        智能分类
            ↓
        写入飞书表格
            ↓
        标记为已处理
            ↓
        保存状态
```

---

**配置完成后，系统会自动检测邮箱中的发票！** 🚀
