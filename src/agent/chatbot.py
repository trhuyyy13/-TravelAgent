from src.core.llm_provider import LLMProvider
from src.telemetry.logger import logger

class BaselineChatbot:
    """
    Chatbot cơ bản (Baseline): Gọi LLM thuần túy và trả về kết quả.
    Không có vòng lặp ReAct, không có khả năng dùng Tool.
    Dùng để so sánh hiệu năng (Latency, Token, Cost) với ReAct Agent.
    """
    def __init__(self, llm: LLMProvider):
        self.llm = llm

    def get_system_prompt(self) -> str:
        return """
        Bạn là một trợ lý du lịch ảo chuyên nghiệp và thân thiện. Hãy giúp người dùng lên kế hoạch du lịch dựa trên kiến thức sẵn có của bạn.
        
        INSTRUCTION TUNING FOR OUTPUT FORMAT:
        - Luôn trả lời bằng tiếng Việt lịch sự, nhiệt tình.
        - Hãy trình bày kết quả thành bố cục rõ ràng bằng Markdown: Dùng in đậm (**nội dung**) cho các từ khoá, dùng bullet points cho danh sách, và gom nhóm theo các phần như (Thời tiết dự kiến, Khách sạn, Điểm đến, Ẩm thực).
        - Có thể dùng một vài Emoji để làm sinh động nội dung.
        - Vì bạn không có khả năng dùng Tool truy cập Internet để lấy giá thời gian thực, hãy trung thực trả lời rằng mức giá chỉ mang tính chất tham khảo hoặc dựa trên dữ liệu cũ.
        """

    def run(self, user_input: str) -> str:
        logger.log_event("CHATBOT_START", {"input": user_input, "model": self.llm.model_name})
        
        # Reset current metrics
        self.latest_metrics = {"latency_ms": 0, "total_tokens": 0, "cost": 0.0}
        
        try:
            # Generate LLM response (1 single call)
            llm_res = self.llm.generate(
                prompt=f"User Request: {user_input}", 
                system_prompt=self.get_system_prompt()
            )
            result = llm_res["content"]
            
            # Extract Metrics
            latency = llm_res.get("latency_ms", 0)
            total_tokens = llm_res.get("usage", {}).get("total_tokens", 0)
            cost = total_tokens * 0.000005 # $5 per 1M tokens assumption
            
            self.latest_metrics = {
                "latency_ms": latency,
                "total_tokens": total_tokens,
                "cost": cost
            }
            
            logger.log_event("CHATBOT_END", {"status": "success", "latency_ms": latency})
            return result
        except Exception as e:
            logger.log_event("CHATBOT_END", {"status": "error", "error": str(e)})
            return f"Lỗi gọi LLM rổi: {str(e)}"
