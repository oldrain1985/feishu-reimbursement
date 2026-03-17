# 📁 云盘上传功能配置

## ✅ 功能说明

报销助手现在支持将原始凭证图片上传到飞书云盘，并自动关联到多维表格的"原始凭证"字段。

---

## 🔧 工作流程

```
用户发送图片
    ↓
飞书机器人接收
    ↓
Qwen-VL 识别
    ↓
智能分类
    ↓
上传到飞书云盘 ← 新增
    ↓
获取 file_token
    ↓
写入多维表格（关联云盘文件）
    ↓
回复确认消息
```

---

## 📋 新增脚本

| 脚本 | 功能 |
|------|------|
| `scripts/upload_to_drive.py` | 上传文件到飞书云盘 |
| `scripts/write_bitable_v2.py` | 已更新，支持云盘关联 |

---

## 🧪 测试云盘上传

### 方式 1：单独测试上传

```bash
cd ~/.openclaw/workspace/skills/feishu-reimbursement

python3 scripts/upload_to_drive.py \
  --file /path/to/test_image.jpg \
  --app-id "cli_a925649eb9b15cc2" \
  --app-secret "fMwWuDxnYkUu7zhYsX1fWcKoNrF7cyhz" \
  --pretty
```

**预期输出：**
```json
{
  "success": true,
  "file_token": "bascnXXXXXXXXXXXXXXXXX",
  "file_name": "test_image.jpg",
  "file_size": 123456,
  "mime_type": "image/jpeg"
}
```

### 方式 2：完整流程测试

```bash
# 1. 先识别图片
python3 scripts/recognize_v2.py \
  --image /path/to/invoice.jpg \
  --api-key "sk-eb0a2889e11b42268ef0a6869b8613dd" \
  --output /tmp/recognition_result.json

# 2. 写入表格（带云盘上传）
python3 scripts/write_bitable_v2.py \
  --app-token "JN4CbZX0jaXRIjsBPBLcjMkNnog" \
  --table-id "tblbjzVa4ehgVGpK" \
  --data /tmp/recognition_result.json \
  --image /path/to/invoice.jpg \
  --app-id "cli_a925649eb9b15cc2" \
  --app-secret "fMwWuDxnYkUu7zhYsX1fWcKoNrF7cyhz" \
  --pretty
```

**预期输出：**
```json
{
  "success": true,
  "record_id": "recXXXXXXXXXXXXX",
  "fields": {
    "单据类型": "发票",
    "金额": 280.0,
    "原始凭证": [
      {
        "file_token": "bascnXXXXXXXXXXXXXXXXX",
        "name": "invoice.jpg"
      }
    ]
  },
  "cloud_upload": {
    "success": true,
    "file_token": "bascnXXXXXXXXXXXXXXXXX"
  }
}
```

---

## 📊 多维表格字段

### "原始凭证"字段配置

**字段类型：** 附件  
**字段名：** `原始凭证`  
**说明：** 存储上传到云盘的原始凭证图片

**数据格式：**
```json
{
  "原始凭证": [
    {
      "file_token": "bascnXXXXXXXXXXXXXXXXX",
      "name": "invoice.jpg"
    }
  ]
}
```

---

## 🔍 验证步骤

### 1. 检查云盘文件

登录飞书，进入云盘，应该能看到上传的图片文件。

### 2. 检查表格关联

打开多维表格：
https://zcnfc8m7m09x.feishu.cn/base/JN4CbZX0jaXRIjsBPBLcjMkNnog?table=tblbjzVa4ehgVGpK

**检查点：**
- ✅ "原始凭证"列显示文件图标
- ✅ 点击可以预览图片
- ✅ 文件名正确

### 3. 检查权限

如果上传失败，检查：
- 飞书应用是否有 `drive:file` 和 `drive:file:upload` 权限
- 应用是否已发布并启用新版本

---

## ⚠️ 常见问题

### Q: 上传失败 "permission denied"
**A:** 
- 确认飞书应用已发布新版本
- 检查权限：`drive:file`、`drive:file:upload`
- 等待 5-10 分钟让权限生效

### Q: 上传成功但表格中没有显示
**A:**
- 检查多维表格是否有"原始凭证"字段
- 字段类型必须是"附件"
- 字段名必须完全匹配

### Q: 文件大小有限制吗？
**A:**
- 飞书单文件限制：最大 500MB
- 建议图片控制在 10MB 以内
- 过大的图片会影响识别速度

---

## 🎯 自动清理（可选）

建议定期清理临时文件：

```bash
# 每周清理一次临时图片
find /tmp/feishu-reimbursement -type f -mtime +7 -delete
```

---

## 📝 下一步

云盘上传功能已就绪！

**完整流程：**
1. ✅ 发送图片给飞书机器人
2. ✅ 自动识别 + 分类
3. ✅ 上传到云盘
4. ✅ 关联到表格"原始凭证"字段

**现在可以测试了！** 🚀
