import os
import json
import time
import random
import requests
from unittest.mock import MagicMock



def call_zhipu_with_retry(model, contents, max_retries=5):
    """
    Calls Zhipu AI API with exponential backoff.
    """
    api_key = os.environ.get("ZHIPU_API_KEY")
    if not api_key:
        return None
        
    url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    data = {
        "model": model, 
        "messages": [{"role": "user", "content": contents}],
    }
    
    for attempt in range(max_retries):
        try:
            response = requests.post(url, headers=headers, json=data, timeout=30)
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content']
            elif response.status_code == 429:
                if attempt < max_retries - 1:
                    wait_time = min(60, (2 ** (attempt + 2)) + random.random())
                    print(f"Zhipu Rate limit hit (429). Retrying in {wait_time:.2f}s... (Attempt {attempt + 1}/{max_retries})")
                    time.sleep(wait_time)
                    continue
                else:
                    raise Exception("Zhipu API Quota Exhausted. Please try again later.")
            elif response.status_code == 401:
                raise Exception("Invalid Zhipu API Key. Please check your settings.")
            elif response.status_code == 403:
                raise Exception("Zhipu API Limit Exceeded (403). Please manage your keys and credits.")
            else:
                raise Exception(f"Zhipu API Error: {response.status_code} - {response.text}")
        except requests.exceptions.RequestException as e:
            if attempt < max_retries - 1:
                wait_time = min(60, (2 ** (attempt + 2)) + random.random())
                time.sleep(wait_time)
                continue
            else:
                raise Exception(f"Failed to connect to Zhipu API: {e}")
            
    return None

def call_llm(prompt, is_json=False):
    """
    Helper to call Zhipu AI.
    """
    try:
        text_response = call_zhipu_with_retry(model="glm-4", contents=prompt)
        if not text_response:
             raise Exception("Zhipu API returned empty response.")
    except Exception as e:
         raise e
         
    if is_json:
        result_text = text_response.strip()
        if result_text.startswith("```json"):
            result_text = result_text[7:]
        elif result_text.startswith("```"):
            result_text = result_text[3:]
        if result_text.endswith("```"):
            result_text = result_text[:-3]
        
        # Try to parse securely
        try:
            return json.loads(result_text.strip())
        except json.JSONDecodeError as e:
            print(f"Failed to parse JSON response: {result_text}")
            raise Exception("Failed to parse valid JSON from AI response.")
            
    return text_response.strip()


def parse_expense_with_ai(text):
    """
    Uses the configured AI Provider to extract amount, category, and date from messy text.
    """
    prompt = f"""
    You are an intelligent expense parsing assistant.
    Extract the total expense amount, a suitable category, and the date from the following text.
    If date is not found, leave it empty.
    For category, pick one of: Food, Transport, Utilities, Entertainment, Shopping, Health, Other.
    Return ONLY a valid JSON object with the keys 'amount' (as a number), 'category' (as a string), 'date' (as a string YYYY-MM-DD or empty), and 'description' (a brief 2-3 word summary).

    Text: "{text}"
    """
    try:
        return call_llm(prompt, is_json=True)
    except Exception as e:
        print(f"Error parsing with AI: {e}")
        return None

def get_financial_advice(expenses_df):
    """
    Analyzes an expenses dataframe and provides personalized financial advice.
    """
    if expenses_df.empty:
        return "You have no expenses logged yet. Start adding expenses to get insights!"
        
    summary = expenses_df.groupby('category')['amount'].sum().to_dict()
    total = expenses_df['amount'].sum()
    
    prompt = f"""
    You are a professional, helpful financial advisor.
    Here is a summary of my recent expenses by category:
    {json.dumps(summary)}
    Total spent: ₹{total:.2f}.
    
    Please provide a brief, actionable 3-bullet-point analysis and advice on how I can save money or improve my budgeting based on these numbers.
    Do not use markdown headers, just bullet points.
    """
    
    try:
         return call_llm(prompt, is_json=False)
    except Exception as e:
         return f"Sorry, I couldn't generate advice right now. Error: {e}"

def chat_with_assistant(user_message, expenses_context_df=None):
    """
    General chatbot interface for financial questions, aware of the user's data.
    """
    context = ""
    if expenses_context_df is not None and not expenses_context_df.empty:
        summary = expenses_context_df.groupby('category')['amount'].sum().to_dict()
        total = expenses_context_df['amount'].sum()
        context = f"Context: User's total spending is ₹{total:.2f}. Category breakdown: {summary}. "

    prompt = f"""
    You are a smart personal finance AI assistant. Answer the user's question concisely.
    {context}
    
    User: {user_message}
    AI:"""

    try:
         return call_llm(prompt, is_json=False)
    except Exception as e:
         return f"Chatbot error: {e}"
