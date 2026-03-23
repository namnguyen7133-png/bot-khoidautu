import feedparser
import google.generativeai as genai
import json
import time
import os
from datetime import datetime
import re

# --- CẤU HÌNH ---
API_KEY = "AIzaSyBnhds2o1htUt6dKHTp0xsBJ13pWeAFniM"  # THAY BẰNG API KEY CỦA BẠN

genai.configure(api_key=API_KEY)
MODEL_NAME = "gemini-2.5-flash-lite"

RSS_SOURCES = {
    "vnexpress": "https://vnexpress.net/rss/kinh-doanh.rss",
    "cafef": "https://cafef.vn/doanhnghiep.rss"
}

def load_formulas():
    try:
        with open('formula.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except:
        return {}

def load_portfolio():
    if os.path.isfile('portfolio.json'):
        with open('portfolio.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "tai_san": {"tien_mat": 0, "may_tinh": 6000000},
        "thu_nhap_thang": 0,
        "chi_phi_thang": 10000000,
        "lich_su": []
    }

def save_portfolio(portfolio):
    with open('portfolio.json', 'w', encoding='utf-8') as f:
        json.dump(portfolio, f, ensure_ascii=False, indent=2)

def get_news():
    all_news = []
    for name, url in RSS_SOURCES.items():
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries[:2]:
                all_news.append({
                    "title": entry.title,
                    "summary": entry.summary[:400] if hasattr(entry, 'summary') else "",
                    "source": name
                })
            time.sleep(1)
        except:
            continue
    return all_news

def extract_decision(analysis_text):
    """Trích xuất quyết định từ kết quả AI"""
    decision = "HỌC HỎI"
    amount = 0
    
    # Tìm QUYẾT ĐỊNH trong text
    if "QUYẾT ĐỊNH:" in analysis_text:
        lines = analysis_text.split("\n")
        for line in lines:
            if "QUYẾT ĐỊNH:" in line:
                # Lấy nội dung sau dấu :
                parts = line.split(":", 1)
                if len(parts) > 1:
                    decision_text = parts[1].strip()
                    # Lấy từ đầu tiên (TẠO DOANH THU/ĐẦU TƯ/HỌC HỎI)
                    for d in ["TẠO DOANH THU", "ĐẦU TƯ", "HỌC HỎI", "TIẾT KIỆM"]:
                        if d in decision_text:
                            decision = d
                            break
            
            # Tìm số tiền nếu có
            if "SỐ TIỀN:" in line:
                numbers = re.findall(r'[\d,]+', line)
                if numbers:
                    amount = int(numbers[0].replace(',', ''))
    
    return decision, amount

def run_bot():
    print("=" * 70)
    print("🌟 BOT TƯ VẤN ĐẦU TƯ - PHIÊN BẢN NÂNG CẤP")
    print("=" * 70)
    
    formulas = load_formulas()
    portfolio = load_portfolio()
    
    tien_mat = portfolio['tai_san']['tien_mat']
    thieu_hut = portfolio['chi_phi_thang'] - portfolio['thu_nhap_thang']
    
    print(f"\n💰 Tiền mặt: {tien_mat:,.0f} VND")
    print(f"💻 Máy tính: 6,000,000 VND")
    print(f"⚠️ Mỗi tháng thiếu: {thieu_hut:,.0f} VND")
    print(f"📚 Công thức: {len(formulas)} nhóm\n")
    
    print("📰 Lấy tin tức thị trường...")
    news_list = get_news()
    print(f"✅ Đã lấy {len(news_list)} tin\n")
    
    model = genai.GenerativeModel(MODEL_NAME)
    
    for i, news in enumerate(news_list, 1):
        print("=" * 70)
        print(f"📌 TIN {i}: {news['title']}")
        print(f"📎 Nguồn: {news['source']}")
        print("=" * 70)
        
        # Prompt nâng cao với công thức
        prompt = f"""Bạn là chuyên gia tài chính. Phân tích tin tức cho người khởi nghiệp:

THÔNG TIN:
- Tiền mặt: {tien_mat:,.0f} VND
- Thiếu mỗi tháng: {thieu_hut:,.0f} VND
- Mục tiêu: Xây nhà dát vàng

CÔNG THỨC (áp dụng nếu phù hợp):
{json.dumps(formulas, ensure_ascii=False, indent=2)}

TIN TỨC:
{news['title']}
{news['summary']}

Hãy trả lời CHÍNH XÁC theo format này (KHÔNG thêm gì ngoài):

QUYẾT ĐỊNH: [TẠO DOANH THU hoặc ĐẦU TƯ hoặc HỌC HỎI hoặc TIẾT KIỆM]
SỐ TIỀN: [số VND, nếu không thì ghi 0]
LÝ DO: [1 câu ngắn gọn]

PHÂN TÍCH: [2-3 câu]

HÀNH ĐỘNG: [2 việc cụ thể]"""
        
        try:
            response = model.generate_content(prompt)
            analysis = response.text
            print(analysis)
            
            # Trích xuất quyết định
            decision, amount = extract_decision(analysis)
            
            # Nếu quyết định tạo doanh thu, cập nhật portfolio
            if decision == "TẠO DOANH THU" and amount > 0:
                portfolio['tai_san']['tien_mat'] += amount
                portfolio['thu_nhap_thang'] += amount / 30
                print(f"\n💰 ĐÃ CẬP NHẬT: +{amount:,.0f} VND")
                save_portfolio(portfolio)
            
            # Lưu lịch sử
            portfolio['lich_su'].append({
                "thoi_gian": datetime.now().isoformat(),
                "tin": news['title'][:80],
                "quyet_dinh": decision,
                "so_tien": amount
            })
            save_portfolio(portfolio)
            
        except Exception as e:
            print(f"❌ Lỗi: {e}")
        
        print()
        time.sleep(2)
    
    # Tổng kết
    portfolio = load_portfolio()
    print("=" * 70)
    print("📈 TỔNG KẾT")
    print("=" * 70)
    print(f"💰 Tiền mặt hiện tại: {portfolio['tai_san']['tien_mat']:,.0f} VND")
    print(f"📊 Thu nhập tháng: {portfolio['thu_nhap_thang']:,.0f} VND")
    
    can_thang = portfolio['chi_phi_thang'] - portfolio['thu_nhap_thang']
    if can_thang > 0:
        print(f"🎯 Cần tạo thêm: {can_thang:,.0f} VND/tháng để hòa vốn")
    
    print(f"\n📝 Đã phân tích {len(news_list)} tin")
    print(f"💾 Xem chi tiết trong portfolio.json")
    print("\n🎯 NHẮC NHỞ: Mỗi đồng hôm nay là viên gạch cho nhà dát vàng của 3 con gái!")
    print("=" * 70)

if __name__ == "__main__":
    run_bot()