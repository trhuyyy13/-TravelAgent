import os
from dotenv import load_dotenv
from src.core.gemini_provider import GeminiProvider
from src.agent.agent import ReActAgent
from src.tools.travel_tools import TRAVEL_TOOLS, TOOL_FUNCTIONS

def main():
    # 1. Load môi trường (API Key)
    load_dotenv()
    
    # 2. Khởi tạo LLM Provider
    # Vì trong .env đang cấu hình DEFAULT_PROVIDER=google, ta dùng GeminiProvider
    llm = GeminiProvider(model_name="gemini-2.5-flash")
    
    # 3. Khởi tạo Agent với 4 tools du lịch đã thiết kế
    agent = ReActAgent(
        llm=llm,
        tools=TRAVEL_TOOLS,          # Specs cho LLM hiểu
        tool_functions=TOOL_FUNCTIONS,# Hàm Python để agent thực thi Action
        max_steps=10
    )
    
    # 4. Trải nghiệm thực tế Terminal
    print("=" * 60)
    print("✈️   HỆ THỐNG LÊN KẾ HOẠCH DU LỊCH TỰ ĐỘNG (REACT AGENT)  ✈️")
    print("=" * 60)
    print("(Nhập 'quit' hoặc 'exit' để thoát chương trình)\n")
    
    while True:
        user_request = input("\nBạn muốn đi đâu hôm nay (Ví dụ: Lên lịch đi Đà Nẵng 2 ngày)?\n👉 Nhập Prompt của bạn: ")
        
        if user_request.lower().strip() in ['quit', 'exit']:
            print("\n👋 Hẹn gặp lại bạn lần sau!")
            break
            
        if not user_request.strip():
            continue
            
        print("\n" + "-" * 50)
        print("🤖 Agent đang suy nghĩ và tra cứu dữ liệu (nhâm nhi cà phê đi nhé)...")
        print("-" * 50)
        
        # 5. Chạy vòng lặp ReAct
        final_answer = agent.run(user_request)
        
        print("\n" + "=" * 50)
        print("🎉 KẾT QUẢ CUỐI CÙNG DÀNH CHO BẠN:")
        print(final_answer)
        print("=" * 50)
        print("\n(Bạn có thể kiểm tra file JSON trong thư mục logs/ để xem chi tiết Agent đã tư duy ra sao.)")

if __name__ == "__main__":
    main()
