# 故障排查指南

## 常见问题

### 1. 识别准确率低

**症状：** 识别结果错误、金额不对、类型判断错误

**可能原因：**
- 图片模糊或光线不足
- 图片角度倾斜
- 截图包含太多无关内容
- 特殊字体或手写体

**解决方案：**
```bash
# 检查图片质量
file image.jpg
identify -verbose image.jpg  # ImageMagick

# 建议拍摄要求：
# - 分辨率至少 1080x1920
# - 光线充足，无反光
# - 正对拍摄，避免倾斜
# - 完整包含凭证内容
```

**优化提示词：** 修改 `recognize_image.py` 中的 prompt，增加特定类型的识别规则

---

### 2. 多维表格写入失败

**症状：** 报错 "创建记录失败"、"字段不存在"

**排查步骤：**

1. **检查 app_token 和 table_id**
```bash
# 正确的 app_token 格式：bascnXXXXXXXXX
# 正确的 table_id 格式：tblXXXXXXXXX

# 从飞书多维表格 URL 获取：
# https://bytedance.feishu.cn/base/bascnXXX?table=tblXXX
#                                    ↑         ↑
#                                app_token  table_id
```

2. **检查字段名匹配**
```bash
# 确保多维表格中的字段名与脚本中一致
# 字段名是英文，显示名称可以是中文

# 检查字段配置
curl -X GET "https://open.feishu.cn/open-apis/bitable/v1/apps/bascnXXX/tables/tblXXX" \
  -H "Authorization: Bearer $TOKEN"
```

3. **检查权限**
- 飞书应用需要 `bitable:app` 权限
- 多维表格需要分享给应用或设为公开

---

### 3. 机器人收不到消息

**症状：** 发送图片后机器人无响应

**排查步骤：**

1. **检查事件订阅配置**
```
飞书开放平台 → 应用功能 → 事件订阅
- 订阅地址：https://your-domain.com/feishu/event
- 订阅事件：im.message.receive_v1
```

2. **检查权限配置**
```
飞书开放平台 → 权限管理
- im:message（发送和接收消息）
- im:chat（群聊权限）
```

3. **检查服务器连通性**
```bash
# 测试服务器是否可访问
curl -X POST https://your-domain.com/feishu/event \
  -H "Content-Type: application/json" \
  -d '{"type":"url_verification","challenge":"test"}'

# 应该返回：{"challenge":"test"}
```

4. **检查日志**
```bash
# 查看应用日志
tail -f /var/log/feishu-bot.log

# 常见错误：
# - 401 Unauthorized：token 过期或错误
# - 403 Forbidden：权限不足
# - 500 Internal：代码错误
```

---

### 4. API 调用失败

**症状：** "获取 token 失败"、"API 调用失败"

**排查：**

1. **检查应用凭证**
```bash
# 飞书开放平台 → 应用信息
# App ID: cli_xxxxxxxxxxxx
# App Secret: xxxxxxxxxxxxxxxxxxxx
```

2. **测试 token 获取**
```bash
curl -X POST "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal" \
  -H "Content-Type: application/json" \
  -d '{
    "app_id": "cli_xxx",
    "app_secret": "xxx"
  }'

# 成功响应：
# {"code":0,"tenant_access_token":"t-xxx","expire":7200}
```

3. **检查 token 有效期**
- tenant_access_token 有效期 2 小时
- 需要定期刷新或缓存

---

### 5. PDF 生成失败

**症状：** "reportlab 未安装"、"生成 PDF 失败"

**解决：**
```bash
# 安装 reportlab
pip install reportlab

# 测试安装
python3 -c "from reportlab.lib import colors; print('OK')"
```

**字体问题（中文显示为方框）：**
```python
# 修改 generate_monthly_report.py，注册中文字体
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(TTFont('SimSun', '/path/to/simsun.ttf'))
# 然后在样式中使用 SimSun 字体
```

---

### 6. 图片上传失败

**症状：** "上传图片失败"、"file_token 获取失败"

**排查：**
1. 检查飞书应用是否有 `drive:file` 权限
2. 检查图片大小（飞书限制 100MB）
3. 检查图片格式（支持 jpg、png、gif 等）

```bash
# 手动测试上传
curl -X POST "https://open.feishu.cn/open-apis/drive/v1/medias/upload" \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@image.jpg" \
  -F "file_type=image"
```

---

## 调试技巧

### 启用详细日志

修改 `feishu_bot_handler.py`：
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 测试单个图片识别

```bash
# 本地测试
python3 scripts/recognize_image.py \
  --image test_invoice.jpg \
  --pretty

# 检查输出 JSON
```

### 模拟飞书事件

```bash
# 创建测试事件文件
cat > test_event.json << 'EOF'
{
  "type": "im.message.receive_v1",
  "event": {
    "message": {
      "message_id": "om_test",
      "chat_id": "oc_test",
      "message_type": "image",
      "content": "{\"image_key\":\"img_test\"}"
    }
  }
}
EOF

# 发送测试请求
curl -X POST http://localhost:5000/feishu/event \
  -H "Content-Type: application/json" \
  -d @test_event.json
```

---

## 性能优化

### 1. 并发处理

当收到多张图片时，使用并发识别：
```python
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=5) as executor:
    results = list(executor.map(process_single_image, image_keys))
```

### 2. 缓存 Token

避免频繁获取 token：
```python
from functools import lru_cache
from datetime import datetime, timedelta

@lru_cache(maxsize=1)
def get_cached_token(app_id, app_secret):
    token, expiry = fetch_token(app_id, app_secret)
    return token, expiry

# 定期检查过期
```

### 3. 批量写入

多条记录批量写入多维表格：
```python
# 使用 batch_create 接口
url = f"{FEISHU_API_BASE}/bitable/v1/apps/{app_token}/tables/{table_id}/records/batch_create"
```

---

## 联系支持

如遇到无法解决的问题：
- 飞书开放平台文档：https://open.feishu.cn/document
- 阿里百炼文档：https://help.aliyun.com/product/42154.html
- 本技能 GitHub Issues（如有）
