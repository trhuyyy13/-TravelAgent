# 🧠 Giải Phẫu Chi Tiết: Luồng Suy Nghĩ Của Trí Tuệ Nhân Tạo (ReAct)

Tài liệu này là cẩm nang giải thích cực kỳ chi tiết, từng-bước-một về cách mà ứng dụng AI của chúng ta hoạt động. Nó giúp bạn hiểu được sức mạnh thực sự của **ReAct Agent** khác biệt như thế nào so với các Chatbot truyền thống thông thường (như ChatGPT).

---

## 💡 1. Khái niệm cốt lõi: Chatbot vs ReAct Agent

Để hiểu tại sao chúng ta tạo ra hệ thống này, trước tiên hãy nhìn vào hạn chế của một Chatbot thông thường.

### A. Đối với Chatbot Truyền thống (Như ChatGPT rỗng)
Nếu bạn hỏi: *"Thời tiết Sapa ngày mai thế nào? Có khách sạn nào rẻ không?"*
*   **Cách hoạt động**: Nó sẽ gửi nguyên câu hỏi đó lên trên máy chủ OpenAI.
*   **Hạn chế chí mạng**: AI chỉ có "trí nhớ" (Data) được huấn luyện từ nhiều năm trước. Nó hoàn toàn **KHÔNG BIẾT** ngày mai mưa hay nắng, và **KHÔNG BIẾT** khách sạn nào đang giảm giá hôm nay.
*   **Kết quả**: Nó sẽ bịa ra một kết quả mông lung: *"Rất tiếc tôi là AI ngôn ngữ nên không có dữ liệu thực tế, nhưng Sapa có nhiều khách sạn đẹp..."*

### B. Đối với ReAct Agent (Khuếch đại sức mạnh bằng Tools)
Agent không chỉ là một cái "miệng" để nói chuyện, nó có cả "đôi tay" (Tools) và "bộ não" (Reasoning).
Thay vì trả lời ngay, Agent sẽ tự động **nhận thức sự thiếu hụt thông tin**, và tự đi ra Internet tìm dữ liệu cho đến khi đủ tự tin mới trả lời bạn.

---

## ⚙️ 2. Luồng Chạy Chi Tiết Của ReAct Agent (Từng Bước Một)

Luồng hoạt động dưới đây là 1 chuỗi vòng lặp có tên là **Reasoning Loop** (Vòng lặp suy luận) trong thư mục `src/agent/agent.py`.

```mermaid
sequenceDiagram
    participant User
    participant App (Streamlit)
    participant ReAct (agent.py)
    participant Tool (travel_tools.py)
    participant LLM (OpenAI GPT-4o)

    User->>App: "Hôm nay Sapa thời tiết sao? Tìm thêm phòng 500k"
    App->>ReAct: Gửi User Request
    
    rect rgb(235, 245, 255)
    Note over ReAct,LLM: VÒNG LẶP SỐ 1
    ReAct->>LLM: Hỏi LLM: "Tôi có User Request này, và tôi có Tool thời tiết nghen."
    LLM-->>ReAct: THOUGHT: Phải check thời tiết trước. <br/>ACTION: check_weather(location=Sapa, date=today)
    ReAct->>Tool: Này file Python, chạy Tool `check_weather` đi!
    Tool-->>ReAct: OBSERVATION: {'temp': '15°C', 'Mưa rào'}
    end
    
    rect rgb(255, 245, 235)
    Note over ReAct,LLM: VÒNG LẶP SỐ 2
    ReAct->>LLM: Gửi lại Vòng 1: Đã có kết quả mưa 15°C rồi, làm gì tiếp?
    LLM-->>ReAct: THOUGHT: Thời tiết ok rồi, giờ đi tìm khách sạn Sapa.<br/>ACTION: search_hotels(limit=500000)
    ReAct->>Tool: Chạy giùm Tool `search_hotels`!
    Tool-->>ReAct: OBSERVATION: [{'name': 'Khách sạn A', 'price': 450000}]
    end
    
    rect rgb(235, 255, 235)
    Note over ReAct,LLM: VÒNG LẶP KẾT THÚC
    ReAct->>LLM: Gửi lại 2 vòng trước: Đã có đủ Thời tiết + Khách sạn rồi!
    LLM-->>ReAct: THOUGHT: Đã có đủ Evidence (căn cứ).<br/>FINAL ANSWER: Soạn thảo câu trả lời lộng lẫy bằng Markdown...
    end
    
    ReAct-->>App: Trả Final Answer cho màn hình
    App-->>User: Kết quả cuối cùng (In đậm, Emojis, Bảng giá gốc)
```

### Giải nghĩa 4 thành phần đinh chốt trong Vòng Lặp:
Khi OpenAI (GPT-4o) xử lý Data của ReAct Agent, nó bị ép phải suy nghĩ lặp đi lặp lại qua 4 nhịp cơ bản sau:

1. **Thought (Suy diễn)**: AI tự "nói thầm" trong đầu xem nó cần phải làm gì. Nó chia bài toán lớn của bạn thành các Sub-tasks nhỏ.
   > *"User muốn tìm lịch trình Sapa. Khoan đã, mình không có data khách sạn và thời tiết hiện tại. Mình phải lên mạng kiếm thời tiết ngày hôm đó trước đã."*

2. **Action (Hành động)**: AI chỉ đích danh TÊN của Tool (Công cụ) mà nó muốn mượn để chạy. Giống như nó đang bảo: *"Ê Python, lấy cái Tool này xài cho tao"*. Đi kèm với đó là **Action_Input** (Cung cấp Vị Trí, Tiền, Ngày dưới dạng chuẩn code `JSON` để truyền vào biến cho code Python).
   > *Action: `search_hotels` | Action_Input: `{"location": "Sapa", "max_price": 500000}`*

3. **Observation (Kết quả của hành động)**: Máy tính ảo của bạn (Tức là hàm code Python trong `travel_tools.py`) sẽ bắt đầu chạy ra Internet gọi SerpApi và OpenWeather. Dữ liệu kéo về được gọi là **Quan sát thực tế** (Observation), sau đó bị ném ngược vô mặt của AI.
   > *"Ê AI, đây là danh sách data thật t kéo về được nek: [Khách sạn A - 450k], [Khách sạn B - 600k]"*

4. **Final Answer (Đáp án cuối)**:
   Sau N vòng lặp đắp dần dữ liệu thật lên, khi AI nhận thấy "Aha! Khách Sạn có rồi, Thời Tiết có rồi", nó sẽ nói *"Thought: I now know the final answer"*, rồi chuyển sang bước ráp nối văn vẻ **Final Answer** cực kỳ lộng lẫy để trả cho User người cuối cùng trên Website.

---

## 🔐 3. Vũ Khí Bí Mật: Kỹ Thuật Viết System Prompt 5 Bước

Để làm cho con LLM trở nên kỷ luật và chạy được vòng lặp ReAct, đoạn code `get_system_prompt()` trong `agent.py` của chúng ta đã ứng dụng **Framework 5 Lớp** từ khóa học Prompt Engineering chuẩn quốc tế:

1. **Identity**: Gắn thân phận *"Mày là một chuyên gia du lịch Việt Nam chuyên nghiệp"*. 
2. **Capabilities**: Mô tả toàn bộ chức năng của vũ khí *"Mày đang có trong tay 4 cái búa: Tool Thời tiết, Tool nhà hàng... Tham số truyền của các Tool là như vầy..."*.
3. **Instructions**: Huấn luyện não *"Chia nhỏ mục tiêu ra, gọi API từng cái một. Ghi đủ evidence rồi thì dừng lại"*.
4. **Constraints (Ràng buộc sinh tồn)**: Lời thề cấm vi phạm: *"TUYỆT ĐỐI không bịa đặt số liệu (Hallucinate) nếu API của mày đang bị lỗi (Do hết tiền, quá hạn quota). Bị lỗi thì nói bị lỗi, đừng bịa."*
5. **Output Format**: *"Trả ra định dạng theo chuẩn Thought -> Action -> Action_Input -> Observation"*. Bắt ép dòng LLM phải đóng khung JSON để Regex của code Python dễ bắt được lệnh điều khiển.

---
Và đó chính là toàn bộ nội tại đằng sau hệ thống phức tạp mà bạn đang chạy mượt mà ngay trên Giao diện Web! Chúc bạn làm Lab Report cực kỳ xuất sắc với nguồn tài liệu quý báu này.
