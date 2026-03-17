# 📧 邮箱自动检测功能

## ✅ 已添加

报销助手现在支持**自动监控邮箱**，当收到发票邮件时自动处理！

---

## 🎯 功能特点

### 1. 自动监控
- 支持所有 IMAP 邮箱（QQ、163、Gmail、Outlook 等）
- 可配置检查频率（默认每 30 分钟）
- 自动跳过已处理的邮件

### 2. 智能识别
- 自动判断邮件是否包含发票
- 识别关键词：发票、电子发票、invoice、receipt 等
- 支持多附件邮件

### 3. 自动处理
- 下载发票附件（图片/PDF）
- 调用阿里百炼 OCR 识别
- 智能分类（费用大类/明细）
- 写入飞书多维表格

### 4. 状态管理
- 记录已处理邮件 ID
- 避免重复处理
- 可重置状态重新处理

---

## 🔧 快速配置

### 1. 获取邮箱授权码

**QQ 邮箱示例：**
1. 登录 QQ 邮箱网页版
2. 设置 → 账户
3. 开启"IMAP/SMTP 服务"
4. 生成授权码（16 位字母）

### 2. 设置环境变量

```bash
# 添加到 ~/.bashrc
export EMAIL_ADDRESS="your_email@qq.com"
export EMAIL_PASSWORD="your_auth_code"      # 授权码，不是登录密码！
export EMAIL_IMAP_SERVER="imap.qq.com"
export EMAIL_IMAP_PORT="993"
export DASHSCOPE_API_KEY="sk-eb0a2889e11b42268ef0a6869b8613dd"
```

### 3. 测试

```bash
cd ~/.openclaw/workspace/skills/feishu-reimbursement
python3 scripts/email_monitor.py
```

### 4. 配置定时任务

```bash
crontab -e
# 添加：每 30 分钟检查一次
*/30 * * * * cd /home/oldrain1985/.openclaw/workspace/skills/feishu-reimbursement && python3 scripts/email_monitor.py
```

---

## 📊 工作流程

```
定时任务触发 (每 30 分钟)
    ↓
连接邮箱 IMAP
    ↓
搜索最近 7 天的邮件
    ↓
检查每封邮件
    │
    ├─ 是发票邮件？
    │   ├─ 是 → 下载附件
    │   │       ↓
    │   │   OCR 识别
    │   │       ↓
    │   │   智能分类
    │   │       ↓
    │   │   写入飞书
    │   │       ↓
    │   │   标记已处理
    │   │
    │   └─ 否 → 跳过
    │
    └─ 已处理过？→ 跳过

保存状态
```

---

## 📋 支持的邮箱

| 邮箱 | IMAP 服务器 | 端口 |
|------|------------|------|
| QQ 邮箱 | imap.qq.com | 993 |
| 163 邮箱 | imap.163.com | 993 |
| 126 邮箱 | imap.126.com | 993 |
| Gmail | imap.gmail.com | 993 |
| Outlook | outlook.office365.com | 993 |

---

## 📁 新增文件

| 文件 | 说明 |
|------|------|
| `scripts/email_monitor.py` | 邮箱监控主脚本 |
| `EMAIL_SETUP.md` | 详细配置指南 |
| `scripts/email_state.json` | 已处理邮件状态（自动生成） |

---

## 🎯 使用场景

### 场景 1：电子发票邮箱

很多电商平台（京东、天猫、美团）会自动发送电子发票到邮箱。

**配置后：**
- 自动下载发票附件
- 自动识别并写入飞书
- 无需手动保存和上传

### 场景 2：出差酒店发票

酒店通常会发送确认邮件和电子发票。

**配置后：**
- 自动识别酒店发票
- 分类为"差旅费 - 酒店"
- 自动记录到报销单

### 场景 3：打车/网约车发票

滴滴、美团打车等会发送电子发票到邮箱。

**配置后：**
- 自动识别打车发票
- 分类为"差旅费 - 交通"
- 自动累计交通费

---

## ⚠️ 注意事项

### 1. 使用授权码
- **不要使用登录密码**
- 授权码可以在邮箱设置中随时重置
- 建议创建专用邮箱用于报销

### 2. 隐私保护
- 只处理包含发票关键词的邮件
- 不读取邮件正文内容
- 只下载附件

### 3. 性能优化
- 默认检查最近 7 天的邮件
- 记录已处理邮件 ID，避免重复
- 建议每 30 分钟检查一次（不要太频繁）

### 4. 临时文件
- 附件下载到 `/tmp/feishu-reimbursement-email/`
- 建议定期清理（每周）

---

## 🐛 常见问题

### Q: 登录失败？
**A:** 确认使用授权码（不是登录密码），检查 IMAP 服务是否开启。

### Q: 找不到附件？
**A:** 有些邮箱把图片显示为 inline 而不是 attachment，需要在代码中调整。

### Q: 重复处理邮件？
**A:** 检查 `scripts/email_state.json` 是否存在，不要删除。

### Q: 识别准确率低？
**A:** 确保附件是清晰的图片，PDF 可能需要先转为图片。

---

## 📖 详细文档

完整配置指南见：`EMAIL_SETUP.md`

---

## 🚀 立即启用

```bash
# 1. 配置环境变量
echo 'export EMAIL_ADDRESS="your_email@qq.com"' >> ~/.bashrc
echo 'export EMAIL_PASSWORD="your_auth_code"' >> ~/.bashrc
echo 'export EMAIL_IMAP_SERVER="imap.qq.com"' >> ~/.bashrc
source ~/.bashrc

# 2. 测试
python3 scripts/email_monitor.py

# 3. 配置定时任务
crontab -e
# 添加：*/30 * * * * cd ~/.openclaw/workspace/skills/feishu-reimbursement && python3 scripts/email_monitor.py
```

**完成！系统会自动检测邮箱中的发票！** 🎉
