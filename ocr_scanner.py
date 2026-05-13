import base64
import requests
import os

def extract_text_from_image(image_file):
    """
    Extracts text from a receipt image using Zhipu's vision capabilities.
    """
    api_key = os.environ.get("ZHIPU_API_KEY")
    if not api_key:
        return "Error: Zhipu API Key not found. Please set ZHIPU_API_KEY."
        
    try:
        # Read the image bytes directly
        image_bytes = image_file.read()
        base64_image = base64.b64encode(image_bytes).decode('utf-8')
        
        mime_type = getattr(image_file, 'type', 'image/jpeg')
        prompt = "Extract all text from this receipt image. Return the raw text exactly as seen."
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        data = {
            "model": "glm-4v",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_image}"
                            }
                        }
                    ]
                }
            ]
        }
        
        response = requests.post("https://open.bigmodel.cn/api/paas/v4/chat/completions", headers=headers, json=data, timeout=30)
        if response.status_code == 200:
            result = response.json()
            return result['choices'][0]['message']['content']
        else:
            return f"Error extracting text with Zhipu (GLM-4V): {response.status_code} - {response.text}"
            
    except Exception as e:
        return f"Error extracting text with Zhipu (GLM-4V): {e}"

def parse_receipt_data(text):
    """
    Basic heuristic-based parser to find Total Amount and Date.
    The AI Chatbot API is better equipped for parsing messy OCR text.
    """
    # This remains largely the same as a fallback, but Gemini's raw text 
    # is usually much cleaner than EasyOCR.
    import re
    text = text.lower()
    
    amount = 0.0
    date_str = ""
    
    # Very basic regex for finding rupee amounts (e.g., ₹15.99, 15.99)
    total_pattern = r'total[\s\S]*?[\$₹]?(\d+\.\d{2})'
    match_total = re.search(total_pattern, text)
    if match_total:
        try:
            amount = float(match_total.group(1))
        except ValueError:
            pass

    if amount == 0.0:
        prices = re.findall(r'[\$₹]?(\d+\.\d{2})', text)
        if prices:
            try:
                valid_prices = [float(p) for p in prices]
                amount = max(valid_prices)
            except ValueError:
                pass
                
    date_pattern = r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})'
    match_date = re.search(date_pattern, text)
    if match_date:
        date_str = match_date.group(1)

    return {
        "raw_text": text,
        "amount": amount,
        "date": date_str
    }
