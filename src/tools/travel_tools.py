import os
import json
import requests
from typing import Dict, Any, List

def check_weather(location: str, date: str) -> str:
    """Kiểm tra thời tiết tại điểm đến vào ngày người dùng dự định đi bằng OpenWeatherMap API."""
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        return json.dumps({
            "location": location,
            "date": date,
            "condition": "rainy" if "Đà Lạt" in location or "Dalat" in location else "sunny",
            "temperature": "18-22°C" if "Đà Lạt" in location else "25-30°C",
            "humidity": "82%",
            "note": "Mock Data (Missing OPENWEATHER_API_KEY)"
        }, ensure_ascii=False)
        
    try:
        # Get Lat/Lon
        geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={location}&limit=1&appid={api_key}"
        geo_res = requests.get(geo_url).json()
        if not geo_res:
            return json.dumps({"error": f"Không tìm thấy tọa độ cho {location}"}, ensure_ascii=False)
            
        lat = geo_res[0]['lat']
        lon = geo_res[0]['lon']
        
        # Get Forecast
        forecast_url = f"http://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={api_key}&units=metric"
        res = requests.get(forecast_url).json()
        
        # Lấy dự báo gần nhất với date
        target_forecast = res['list'][0]
        for item in res['list']:
            if date in item['dt_txt']:
                target_forecast = item
                break
                
        return json.dumps({
            "location": location,
            "date": target_forecast['dt_txt'],
            "condition": target_forecast['weather'][0]['main'].lower(),
            "temperature": f"{target_forecast['main']['temp_min']} - {target_forecast['main']['temp_max']}°C",
            "humidity": f"{target_forecast['main']['humidity']}%"
        }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"Lỗi gọi OpenWeather API: {str(e)}"}, ensure_ascii=False)

def search_hotels(location: str, max_price: int, check_in: str, check_out: str) -> str:
    """Tìm khách sạn bằng SerpApi Google Hotels."""
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
         return json.dumps({"error": "Missing SERPAPI_API_KEY in .env"}, ensure_ascii=False)
         
    try:
        url = "https://serpapi.com/search.json"
        params = {
            "engine": "google_hotels",
            "q": location,
            "check_in_date": check_in,
            "check_out_date": check_out,
            "currency": "VND",
            "api_key": api_key
        }
        res = requests.get(url, params=params).json()
        
        properties = res.get("properties", [])
        filtered = []
        for p in properties:
            # Price is tricky in SerpAPI, it might be string or float. Usually total_rate.lowest
            price_extracted = 999999999
            if "total_rate" in p and "extracted_lowest" in p["total_rate"]:
                price_extracted = p["total_rate"]["extracted_lowest"]
            elif "rate_per_night" in p and "extracted_lowest" in p["rate_per_night"]:
                price_extracted = p["rate_per_night"]["extracted_lowest"]
                
            if price_extracted <= float(max_price):
                filtered.append({
                    "name": p.get("name"),
                    "price_per_night": price_extracted,
                    "rating": p.get("overall_rating", "N/A"),
                    "area": location
                })
        
        if not filtered:
             # Trả lại một số kết quả nếu filter không được để agent không bị kẹt
             for p in properties[:2]:
                 filtered.append({
                    "name": p.get("name"),
                    "price_per_night": "Liên hệ",
                    "rating": p.get("overall_rating", "N/A"),
                    "area": location
                })
                
        return json.dumps(filtered[:5], ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"Lỗi gọi SerpApi Hotels API: {str(e)}"}, ensure_ascii=False)

def search_restaurants(location: str, meal_type: str, budget_range: str, vibe: str) -> str:
    """Tìm quán ăn bằng SerpApi Google Local."""
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
         return json.dumps({"error": "Missing SERPAPI_API_KEY in .env"}, ensure_ascii=False)
         
    try:
        url = "https://serpapi.com/search.json"
        query = f"{meal_type} {vibe} restaurants in {location}"
        params = {
            "engine": "google_local",
            "q": query,
            "location": location,
            "api_key": api_key
        }
        res = requests.get(url, params=params).json()
        local_results = res.get("local_results", [])
        
        parsed = []
        for r in local_results[:5]:
            parsed.append({
                "name": r.get("title"),
                "meal_type": meal_type,
                "price_range": r.get("price", budget_range),
                "rating": r.get("rating", "N/A"),
                "address": r.get("address", "N/A")
            })
            
        return json.dumps(parsed, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"Lỗi gọi SerpApi Local API: {str(e)}"}, ensure_ascii=False)

def search_activities(location: str, weather_condition: str, activity_type: str) -> str:
    """Tìm hoạt động du lịch bằng SerpApi Google Local."""
    api_key = os.getenv("SERPAPI_API_KEY")
    if not api_key:
         return json.dumps({"error": "Missing SERPAPI_API_KEY in .env"}, ensure_ascii=False)
         
    try:
        url = "https://serpapi.com/search.json"
        # Điều chỉnh truy vấn tuỳ vào thời tiết
        if weather_condition.lower() in ["rainy", "storms", "snow"]:
            activity_type = "indoor " + activity_type
            
        query = f"best {activity_type} in {location}"
        params = {
            "engine": "google_local",
            "q": query,
            "location": location,
            "api_key": api_key
        }
        res = requests.get(url, params=params).json()
        local_results = res.get("local_results", [])
        
        parsed = []
        for r in local_results[:5]:
            parsed.append({
                "name": r.get("title"),
                "type": activity_type,
                "rating": r.get("rating", "N/A"),
                "address": r.get("address", "N/A")
            })
            
        return json.dumps(parsed, ensure_ascii=False)
    except Exception as e:
        return json.dumps({"error": f"Lỗi gọi SerpApi Activities API: {str(e)}"}, ensure_ascii=False)


# ==========================================
# TOOL REGISTRY FOR AGENT
# ==========================================
TRAVEL_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "check_weather",
        "description": "Kiểm tra thời tiết tại điểm đến vào ngày đi (Sử dụng OpenWeatherMap API).",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "Tên địa điểm cần kiểm tra thời tiết (vd: Đà Lạt, Hà Nội)"
                },
                "date": {
                    "type": "string",
                    "description": "Ngày đi với định dạng YYYY-MM-DD (vd: 2026-04-11)"
                }
            },
            "required": ["location", "date"]
        }
    },
    {
        "name": "search_hotels",
        "description": "Tìm danh sách khách sạn phù hợp với ngân sách (Sử dụng Google Hotels API).",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "Địa điểm / Thành phố (vd: Đà Lạt)"
                },
                "max_price": {
                    "type": "integer",
                    "description": "Ngân sách tối đa 1 đêm tính bằng VNĐ (vd: 500000)"
                },
                "check_in": {
                    "type": "string",
                    "description": "Ngày check-in định dạng YYYY-MM-DD"
                },
                "check_out": {
                    "type": "string",
                    "description": "Ngày check-out định dạng YYYY-MM-DD"
                }
            },
            "required": ["location", "max_price", "check_in", "check_out"]
        }
    },
    {
        "name": "search_restaurants",
        "description": "Tìm quán ăn phù hợp với bữa ăn (breakfast/lunch/dinner/cafe), mức chi tiêu và vibe (Google Local API).",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {"type": "string"},
                "meal_type": {
                    "type": "string", 
                    "description": "Một trong các giá trị: breakfast, lunch, dinner, cafe"
                },
                "budget_range": {"type": "string", "description": "VD: 50k-100k"},
                "vibe": {"type": "string", "description": "VD: local, cozy, romantic, group-friendly"}
            },
            "required": ["location", "meal_type"]
        }
    },
    {
        "name": "search_activities",
        "description": "Tìm hoạt động du lịch phù hợp điều kiện thời tiết (rainy/sunny/cloudy) và thể loại (outdoor_walk, photo_spot, indoor...)",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {"type": "string"},
                "weather_condition": {"type": "string", "description": "Điều kiện thời tiết của ngày hôm đó, vd: rainy, sunny"},
                "activity_type": {"type": "string", "description": "Loại hình hoạt động, vd: outdoor_walk, indoor_activity, cafe..."}
            },
            "required": ["location", "weather_condition", "activity_type"]
        }
    }
]

# Dictionary mapped by function
TOOL_FUNCTIONS = {
    "check_weather": check_weather,
    "search_hotels": search_hotels,
    "search_restaurants": search_restaurants,
    "search_activities": search_activities
}
