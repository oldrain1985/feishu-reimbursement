# ⚠️ 163 邮箱配置问题说明

## 📧 当前状态

**邮箱：** zhouruofp1985@163.com  
**连接测试：** ✅ SSL 连接成功，✅ 登录成功  
**问题：** ❌ 无法选择 INBOX（收件箱）

---

## 🔍 问题原因

163 邮箱返回错误：
```
SELECT Unsafe Login. Please contact kefu@188.com for help
```

这是 163 邮箱的**安全限制**，可能原因：
1. 新开启的 IMAP 服务需要等待生效（24 小时）
2. 需要联系客服解除限制
3. 授权码权限受限

---

## ✅ 已验证的配置

```bash
✅ SSL 连接成功：imap.163.com:993
✅ 登录成功：授权码正确
✅ 文件夹列表成功：可以看到 INBOX、已发送、草稿箱等
❌ INBOX 选择失败：163 安全限制
```

---

## 🛠️ 解决方案

### 方案 1：等待 24 小时（推荐）

新开启的 IMAP 服务可能需要等待 24 小时才能完全生效。

**操作：**
- 等待 24 小时后再次测试
- 期间不要重复尝试登录（可能触发风控）

**测试命令：**
```bash
cd ~/.openclaw/workspace/skills/feishu-reimbursement
python3 scripts/email_monitor.py
```

---

### 方案 2：联系 163 客服

**联系方式：**
- 客服邮箱：kefu@188.com
- 客服电话：95163210

**说明内容：**
```
主题：IMAP 无法选择 INBOX 收件箱

您好，我开启了 IMAP 服务并获取了授权码，
可以成功登录但无法选择 INBOX 收件箱，
错误信息：SELECT Unsafe Login

邮箱账号：zhouruofp1985@163.com
请求解除限制，谢谢。
```

---

### 方案 3：使用 QQ 邮箱（推荐替代）

QQ 邮箱的 IMAP 服务更稳定，推荐用于报销助手。

**配置步骤：**
1. 登录 QQ 邮箱
2. 设置 → 账户 → 开启 IMAP/SMTP 服务
3. 生成授权码
4. 配置环境变量：

```bash
export EMAIL_ADDRESS="your_qq@qq.com"
export EMAIL_PASSWORD="qq_auth_code"
export EMAIL_IMAP_SERVER="imap.qq.com"
```

---

### 方案 4：使用 Gmail（如果可用）

Gmail 的 IMAP 服务非常稳定。

**配置：**
```bash
export EMAIL_ADDRESS="your@gmail.com"
export EMAIL_PASSWORD="gmail_app_password"
export EMAIL_IMAP_SERVER="imap.gmail.com"
```

---

## 📋 当前配置状态

环境变量已配置（`~/.bashrc`）：
```bash
EMAIL_ADDRESS="zhouruofp1985@163.com"
EMAIL_PASSWORD="YHriBdNqJ2MtwiFP"  # 授权码已保存
EMAIL_IMAP_SERVER="imap.163.com"
EMAIL_IMAP_PORT="993"
EMAIL_USE_SSL="true"
```

**状态：** ⏳ 等待 163 邮箱限制解除

---

## 🔄 下一步建议

### 立即可以做的：

1. **手动转发发票邮件**
   - 收到发票邮件后
   - 手动下载附件
   - 发送给我识别并写入飞书

2. **配置 QQ 邮箱备用**
   - 如果有 QQ 邮箱，可以配置为备用
   - QQ 邮箱 IMAP 服务更稳定

### 24 小时后：

1. **重新测试 163 邮箱**
   ```bash
   cd ~/.openclaw/workspace/skills/feishu-reimbursement
   python3 scripts/email_monitor.py
   ```

2. **如果仍然失败，联系客服**
   - 发送邮件至 kefu@188.com
   - 或拨打 95163210

---

## 📞 163 客服信息

**联系方式：**
- 客服邮箱：kefu@188.com
- 客服电话：95163210
- 服务时间：9:00-18:00

**问题描述模板：**
```
您好，我的 163 邮箱开启了 IMAP 服务，
使用授权码可以登录但无法选择 INBOX 收件箱，
错误：SELECT Unsafe Login

账号：zhouruofp1985@163.com
请求帮助解除限制。
```

---

## 📊 报销助手其他功能正常

邮箱自动检测只是其中一个功能，以下功能仍然可用：

✅ **飞书机器人接收图片** - 直接发送发票图片给我  
✅ **智能识别** - 阿里百炼 Qwen-VL 识别  
✅ **智能分类** - 自动判断费用大类/明细  
✅ **重复检测** - 避免重复报销  
✅ **飞书多维表格** - 已写入 12 张票据  

---

## 🎯 推荐方案

**短期：** 继续使用飞书机器人发送发票图片  
**中期：** 等待 163 邮箱限制解除（24 小时）  
**长期：** 考虑配置 QQ 邮箱或 Gmail 作为备用

---

**有任何问题随时告诉我！** 🚀
