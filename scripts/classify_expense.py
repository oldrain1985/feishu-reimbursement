#!/usr/bin/env python3
"""
智能分类引擎
根据识别内容自动判断：
- 报销公司
- 费用大类
- 费用明细
- 单据类型
"""

# 关键词映射
COMPANY_KEYWORDS = {
    "天津市科达斯实业有限公司": ["科达斯", "科达斯实业"],
    "其他公司": []  # 默认
}

# 费用大类 - 关键词映射
EXPENSE_CATEGORY_KEYWORDS = {
    "差旅费": ["机票", "酒店", "火车", "高铁", "动车", "出租车", "网约车", "滴滴", "住宿", "差旅"],
    "招待费": ["餐饮", "餐费", "宴请", "招待", "饭店", "餐厅", "酒楼", "咖啡", "茶"],
    "办公费": ["办公", "文具", "打印", "复印", "纸张", "笔", "文件夹", "办公用品"],
    "采购费": ["采购", "购买", "商品", "物品", "材料", "设备", "器材"],
    "通讯费": ["通讯", "话费", "手机", "电话", "网络", "宽带", "流量"],
    "汽车相关费用": ["加油", "停车", "洗车", "维修", "保养", "保险", "过路", "过桥", "车牌"],
    "生产相关费用": ["生产", "加工", "制造", "工厂", "车间", "原材料", "半成品"],
}

# 费用明细 - 关键词映射
EXPENSE_DETAIL_KEYWORDS = {
    "机票": ["机票", "航空", "航班", "机场建设", "燃油附加"],
    "酒店": ["酒店", "住宿", "宾馆", "旅馆", "客栈", "民宿"],
    "餐饮": ["餐饮", "餐费", "饭", "菜", "饮料", "食品", "咖啡", "茶"],
    "办公物品": ["办公", "文具", "打印", "纸张", "笔", "文件夹", "硒鼓", "墨盒"],
    "服务费": ["服务", "咨询", "代理", "中介", "手续费"],
    "交通": ["出租车", "网约车", "滴滴", "地铁", "公交", "火车", "高铁", "动车", "轮船"],
    "通讯": ["话费", "手机", "电话", "网络", "宽带", "流量", "短信"],
}

# 单据类型映射
DOCUMENT_TYPE_MAPPING = {
    "invoice": "发票",
    "payment": "支付宝截图",  # 默认支付宝
    "transfer": "微信截图",   # 默认微信
    "receipt": "收据",
}


def detect_company(merchant: str, buyer_name: str = None) -> str:
    """
    检测报销公司
    
    Args:
        merchant: 商户名称
        buyer_name: 购买方名称（发票上有）
    
    Returns:
        公司名称
    """
    # 优先使用购买方名称
    if buyer_name:
        if "科达斯" in buyer_name or "科达斯实业" in buyer_name:
            return "天津市科达斯实业有限公司"
        return buyer_name
    
    # 从商户名称推断（如果是内部消费）
    for company, keywords in COMPANY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in merchant:
                return company
    
    return "天津市科达斯实业有限公司"  # 默认


def detect_expense_category(merchant: str, item_name: str = None, notes: str = None) -> str:
    """
    检测费用大类
    
    Args:
        merchant: 商户名称
        item_name: 商品/服务名称
        notes: 备注信息
    
    Returns:
        费用大类
    """
    # 合并所有文本用于匹配
    text = f"{merchant} {item_name or ''} {notes or ''}"
    
    # 统计匹配的关键词
    category_scores = {}
    for category, keywords in EXPENSE_CATEGORY_KEYWORDS.items():
        score = 0
        for keyword in keywords:
            if keyword in text:
                score += 1
        if score > 0:
            category_scores[category] = score
    
    # 返回得分最高的
    if category_scores:
        return max(category_scores, key=category_scores.get)
    
    # 默认判断
    merchant_lower = merchant.lower()
    if any(k in merchant_lower for k in ["餐", "饭", "酒", "咖啡"]):
        return "招待费"
    elif any(k in merchant_lower for k in ["酒店", "宾馆", "住宿"]):
        return "差旅费"
    elif any(k in merchant_lower for k in ["办公", "文具", "打印"]):
        return "办公费"
    elif any(k in merchant_lower for k in ["加油", "停车", "洗车"]):
        return "汽车相关费用"
    
    return "其他"


def detect_expense_detail(merchant: str, item_name: str = None, notes: str = None) -> str:
    """
    检测费用明细
    
    Args:
        merchant: 商户名称
        item_name: 商品/服务名称
        notes: 备注信息
    
    Returns:
        费用明细
    """
    text = f"{merchant} {item_name or ''} {notes or ''}"
    
    # 统计匹配的关键词
    detail_scores = {}
    for detail, keywords in EXPENSE_DETAIL_KEYWORDS.items():
        score = 0
        for keyword in keywords:
            if keyword in text:
                score += 1
        if score > 0:
            detail_scores[detail] = score
    
    # 返回得分最高的
    if detail_scores:
        return max(detail_scores, key=detail_scores.get)
    
    # 默认判断
    merchant_lower = merchant.lower()
    if any(k in merchant_lower for k in ["餐", "饭", "酒"]):
        return "餐饮"
    elif any(k in merchant_lower for k in ["酒店", "宾馆"]):
        return "酒店"
    elif any(k in merchant_lower for k in ["办公", "文具"]):
        return "办公物品"
    elif any(k in merchant_lower for k in ["加油", "停车"]):
        return "交通"
    
    return "其他"


def detect_document_type(image_type: str, raw_text: str = None) -> str:
    """
    检测单据类型
    
    Args:
        image_type: 图片类型（invoice/payment/transfer/receipt）
        raw_text: 识别的原始文本
    
    Returns:
        单据类型
    """
    # 基础映射
    doc_type = DOCUMENT_TYPE_MAPPING.get(image_type, "其他")
    
    # 如果是支付类型，尝试从文本中判断是支付宝还是微信
    if image_type == "payment" and raw_text:
        if "支付宝" in raw_text or "ALIPAY" in raw_text.upper():
            return "支付宝截图"
        elif "微信" in raw_text or "WECHAT" in raw_text.upper() or "微信支付" in raw_text:
            return "微信截图"
    
    return doc_type


def classify_expense(recognition_result: dict) -> dict:
    """
    智能分类报销项目
    
    Args:
        recognition_result: 识别结果字典
    
    Returns:
        分类结果
    """
    # 提取信息
    details = recognition_result.get("details", {})
    merchant = recognition_result.get("merchant", "")
    buyer_name = details.get("buyer_name", "")
    item_name = details.get("item_name", details.get("项目名称", ""))
    notes = recognition_result.get("notes", "")
    raw_text = recognition_result.get("raw_text", "")
    image_type = recognition_result.get("type", "")
    
    # 智能分类
    result = {
        "报销公司": detect_company(merchant, buyer_name),
        "费用大类": detect_expense_category(merchant, item_name, notes),
        "费用明细": detect_expense_detail(merchant, item_name, notes),
        "单据类型": detect_document_type(image_type, raw_text)
    }
    
    return result


if __name__ == "__main__":
    # 测试
    test_data = {
        "type": "invoice",
        "merchant": "天津市陆零零小串餐饮管理有限公司",
        "details": {
            "buyer_name": "天津市科达斯实业有限公司",
            "item_name": "*餐饮服务*餐费"
        },
        "raw_text": "电子发票 餐饮服务 餐费"
    }
    
    result = classify_expense(test_data)
    print("分类结果:")
    for k, v in result.items():
        print(f"  {k}: {v}")
