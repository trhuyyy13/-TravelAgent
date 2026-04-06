# ✈️ AI Travel Agent: Chatbot vs ReAct Agent

Dự án này là phiên bản thực hành Lab xuất sắc nhất để nghiên cứu và so sánh sự khác biệt giữa hai mô hình Trí tuệ Nhân tạo:
1. **Chatbot Cơ bản (1-shot)**: Giao tiếp với LLM theo cách truyền thống (GPT-4o), dựa hoàn toàn vào dữ liệu có sẵn để trả lời, không thể truy cập Internet.
2. **ReAct Agent (Multi-step)**: Một AI tư duy có khả năng tự động hiểu yêu cầu người dùng, phân tách mục tiêu và sử dụng công cụ (Tool Use) để trực tiếp gọi API thật lấy dữ liệu khách sạn, thời tiết thực tế từ Google Maps và OpenWeatherMap trước khi tổng hợp kết quả.

Hệ thống được thiết kế dưới dạng **Giao diện Web** bằng Streamlit trực quan, thân thiện.

---

## 🚀 1. Hướng dẫn cài đặt trọn bộ

### Bước 1: Clone mã nguồn & Cài thư viện
Mở Terminal, đi tới thư mục dự án và cài đặt toàn bộ thư viện cần thiết:
```bash
pip3 install -r requirements.txt
pip3 install streamlit openai
```

### Bước 2: Thiết lập khóa API (Environment Variables)
Sao chép cấu trúc dưới đây và điền vào file **`.env`** nằm ở thư mục gốc của dự án:
```env
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxx
SERPAPI_API_KEY=881aeff2bxxx...xxx
OPENWEATHER_API_KEY=7c0d3...xxx
```
*(Nếu bạn dùng Local thay vì OpenAI, hãy đảm bảo đổi sang Gemini/Local trong mã nguồn tương ứng).*

---

## 🏃 2. Hướng dẫn chạy Ứng dụng

Chỉ cần đúng một dòng lệnh để hô biến toàn bộ Server Backend và UI Frontend chạy lên:
```bash
python3 -m streamlit run app.py
```

Lúc này, trình duyệt của bạn sẽ tự động bật lên 1 tab mang tên **Travel AI: Chatbot vs Agent** (nếu không tự bật, bạn vào địa chỉ `http://localhost:8501`).

### Hướng dẫn sử dụng trên Giao diện Web:
1. Ở Sidebar bên trái, hãy **kiểm tra dấu Tích Xanh (✅)** để nhìn xem 3 loại API Keys đã nạp thành công chưa.
2. Chuyển đổi qua lại giữa 2 chế độ: `Chatbot Cơ bản` và `ReAct Agent`.
3. Gõ một câu prompt thử nghiệm, ví dụ: 
   👉 *"Lên lịch đi Hà Nội 2 ngày 1 đêm vào ngày 7/4/2026. Tìm giúp tôi phòng khách sạn khoảng 500k và chỗ ăn tối ấm cúng."*
4. Đợi AI tự phân tích (với Agent thì có thể tốn vài chục giây để nó gọi Tools), kết quả Markdown siêu xịn sẽ render trực tiếp lên màn hình!

---

## 📁 3. Kiến trúc dự án
- `app.py`: Trái tim giao diện Streamlit.
- `src/agent/agent.py`: Logic của vòng lặp ReAct, phân tích `Thought -> Action -> Observation`. Prompt Kỹ thuật siêu việt nằm ở đây.
- `src/agent/chatbot.py`: Logic Chatbot thuần túy so sánh.
- `src/tools/travel_tools.py`: Bàn tay giao tiếp với Internet. Tích hợp Python `requests` gọi trực tiếp OpenWeather và SerpApi.
- `src/core/openai_provider.py`: Class tương tác an toàn với API của OpenAI.
- `logs/`: Báo cáo chi tiết quá trình AI suy nghĩ thế nào (JSON Dump). Dùng để làm báo cáo minh chứng A/B testing vô cùng đắt giá!

---
*Chúc bạn có màn trình diễn xuất sắc khi test và báo cáo hệ thống Agent này!*
# -TravelAgent
