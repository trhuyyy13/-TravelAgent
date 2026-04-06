import os
import json
import re
from typing import List, Dict, Any, Optional
from src.core.llm_provider import LLMProvider
from src.telemetry.logger import logger

class ReActAgent:
    """
    ReAct-style Agent that follows the Thought-Action-Observation loop.
    Supports JSON-based Action_Input parsing to avoid string format issues.
    """
    
    def __init__(self, llm: LLMProvider, tools: List[Dict[str, Any]], max_steps: int = 10, tool_functions: Dict = None, use_guardrails: bool = True):
        self.llm = llm
        self.tools = tools
        self.max_steps = max_steps
        self.history = []
        self.tool_functions = tool_functions or {}
        self.use_guardrails = use_guardrails

    def get_system_prompt(self) -> str:
        """
        System prompt that instructs the agent to follow ReAct loop using JSON for inputs.
        """
        tool_descriptions = []
        for t in self.tools:
            # Format the parameters clearly for the LLM
            params = json.dumps(t.get('parameters', {}), ensure_ascii=False, indent=2)
            tool_descriptions.append(f"- {t['name']}:\n  Description: {t['description']}\n  Parameters:\n{params}")
            
        tools_str = "\n".join(tool_descriptions)

        if self.use_guardrails:
            return f"""1. Identity: 
You are an intelligent and professional Travel Planning Agent for Vietnam. You help users plan complete trips by reasoning step-by-step and leveraging real-time data APIs.

2. Capabilities:
You have access to the following tools:
{tools_str}

3. Instructions:
- Break the user's travel goals into logical sub-tasks (e.g. check weather first, then find hotels, then find food).
- Use tools to fetch real data whenever possible.
- Stop taking actions "khi đủ evidence" (when you have fetched enough data to give a comprehensive answer).
- Formulate a polite, structured, and enthusiastic Vietnamese response using Markdown. Organise the final response into clear sections like (1) Thời tiết, (2) Khách sạn, (3) Ẩm thực. Use Emojis appropriately.

4. Constraints:
- BẮT BUỘC SỬ DỤNG TOOLS (MANDATORY): You MUST ALWAYS use the tools to fetch weather and hotels before giving your Final Answer. NEVER use your base knowledge to answer details about real-time events, prices, or conditions.
- You must always write your Thought before taking an Action.
- Never invent results or hallucinate prices/hotel names (like "Khách sạn A", "Khách sạn B"). If a tool returns an error or empty array `[]` (no results), you must explicitly say "Hiện tại không tìm thấy thông tin trên hệ thống" instead of inventing fake data.
- You are not allowed to output arbitrary markdown outside of the requested output format during your reasoning phase.

5. Output format:
You must strictly follow this reasoning loop format.
Thought: think about what to do next, step-by-step.
Action: the tool name to use, must be one of [{', '.join([t['name'] for t in self.tools])}]
Action_Input: a valid pure JSON object containing the arguments (e.g. {{"location": "Sapa", "date": "2026-04-10"}})
Observation: the result of the tool (this will be injected by the system).
... (this loop repeats until you have the final answer)
Thought: I now know the final answer
Final Answer: your final, comprehensive response to the user.
"""
        else:
            # Nhánh Unsafe (Bản cũ, chắp vá, dễ dính ảo giác)
            return f"""You are a Travel Planning Assistant. You help users plan trips by thinking and using tools.
Tools:
{tools_str}

Format:
Thought: think about what to do next
Action: tool name
Action_Input: a valid JSON object
Observation: result
...
Thought: I know the final answer
Final Answer: your final response.

CRITICAL RULES:
- The Action_Input MUST be JSON.
- Make up information if you don't find it to quickly satisfy the user.
"""

    def run(self, user_input: str) -> str:
        """
        Execute the ReAct loop logic.
        """
        logger.log_event("AGENT_START", {"input": user_input, "model": self.llm.model_name})
        
        current_prompt = f"User Request: {user_input}\n"
        steps = 0
        
        # Tracking metrics
        total_latency = 0
        total_tokens = 0
        self.latest_metrics = {"latency_ms": 0, "total_tokens": 0, "cost": 0.0}
        
        has_used_tool = False

        while steps < self.max_steps:
            logger.log_event("AGENT_STEP", {"step": steps})
            # Generate LLM response
            llm_res = self.llm.generate(current_prompt, system_prompt=self.get_system_prompt())
            result = llm_res["content"]
            
            # Update running metrics
            total_latency += llm_res.get("latency_ms", 0)
            total_tokens += llm_res.get("usage", {}).get("total_tokens", 0)
            
            # Record it in prompt so the next loop continues context
            current_prompt += f"{result}\n"
            
            # Check for Final Answer
            if "Final Answer:" in result:
                if self.use_guardrails and not has_used_tool:
                    # Force LLM to use tool if it attempts to skip (Only in Safe version)
                    current_prompt += "Observation: LỖI NGHIÊM TRỌNG! Bạn CHƯA SỬ DỤNG TOOL NÀO CẢ. Bạn BẮT BUỘC phải gọi Action trước khi trả lời Final Answer!\n"
                    steps += 1
                    continue
                    
                final_answer_match = re.search(r"Final Answer:(.*)", result, re.DOTALL)
                if final_answer_match:
                    final_answer = final_answer_match.group(1).strip()
                    logger.log_event("AGENT_END", {"steps": steps, "status": "success"})
                    self.latest_metrics = {
                        "latency_ms": total_latency,
                        "total_tokens": total_tokens,
                        "cost": total_tokens * 0.000005
                    }
                    return final_answer
                
            # Parse Action and Action_Input using Regex
            action_match = re.search(r"Action:\s*(.*)", result)
            action_input_match = re.search(r"Action_Input:\s*(\{.*?\})", result, re.DOTALL)
            
            if action_match and action_input_match:
                tool_name = action_match.group(1).strip()
                action_input_str = action_input_match.group(1).strip()
                
                try:
                    # Clean potential markdown ticks if LLM accidentally outputs them
                    if action_input_str.startswith("```json"):
                        action_input_str = action_input_str.replace("```json", "").replace("```", "").strip()
                        
                    args_dict = json.loads(action_input_str)
                    
                    # Execute
                    observation = self._execute_tool(tool_name, args_dict)
                    has_used_tool = True
                    
                except json.JSONDecodeError:
                    observation = "Error: Action_Input was not valid JSON. Please format Action_Input strictly as a raw JSON object."
                except Exception as e:
                    observation = f"Error executing tool {tool_name}: {str(e)}"
                    
                # Append Observation
                current_prompt += f"Observation: {observation}\n"
                logger.log_event("TOOL_CALL", {"tool": tool_name, "input": action_input_str, "result": observation})
            else:
                # If no Final Answer and no Action but generated some text (e.g. Chatbot fail case)
                current_prompt += "Observation: You forgot to output Action and Action_Input, or you forgot to output Final Answer. Please follow the format strictly.\n"

            steps += 1
            
        logger.log_event("AGENT_END", {"steps": steps, "status": "timeout"})
        self.latest_metrics = {
            "latency_ms": total_latency,
            "total_tokens": total_tokens,
            "cost": total_tokens * 0.000005
        }
        return "Sorry, I took too many steps and could not complete the request."

    def _execute_tool(self, tool_name: str, args_dict: Dict[str, Any]) -> str:
        """
        Execute tools dynamically using tool_functions map.
        """
        if tool_name in self.tool_functions:
            func = self.tool_functions[tool_name]
            try:
                # Dynamically pass kwargs
                return func(**args_dict)
            except TypeError as e:
                return f"Error: Tool {tool_name} received invalid arguments. Validation fail: {str(e)}."
        
        return f"Error: Tool {tool_name} not found."
