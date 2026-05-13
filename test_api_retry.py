import sys
import os
from unittest.mock import MagicMock

# Add current directory to path
sys.path.append(os.getcwd())

import ai_assistant

def test_retry_logic():
    print("Testing retry logic...")
    
    mock_client = MagicMock()
    # Simulate two 429 errors followed by a success
    mock_client.models.generate_content.side_effect = [
        Exception("Resource has been exhausted (e.g. check quota). [429 ERROR]"),
        Exception("429 RESOURCE_EXHAUSTED"),
        MagicMock(text='{"amount": 10.0, "category": "Food", "date": "2023-10-10", "description": "Test"}')
    ]
    
    try:
        # We need to mock call_gemini_with_retry's inner call or just test call_gemini_with_retry directly
        result = ai_assistant.call_gemini_with_retry(
            client=mock_client,
            model='gemini-2.0-flash',
            contents="test prompt",
            max_retries=3
        )
        print(f"Result: {result.text}")
        print("PASS: Retry logic successfully handled transient 429 errors.")
    except Exception as e:
        print(f"FAIL: Unexpected exception: {e}")

def test_quota_exhausted():
    print("\nTesting quota exhausted case...")
    mock_client = MagicMock()
    # Simulate constant 429 errors
    mock_client.models.generate_content.side_effect = Exception("429 RESOURCE_EXHAUSTED")
    
    try:
        ai_assistant.call_gemini_with_retry(
            client=mock_client,
            model='gemini-2.0-flash',
            contents="test prompt",
            max_retries=3
        )
        print("FAIL: Should have raised 'Quota Exhausted' exception.")
    except Exception as e:
        if "Quota Exhausted" in str(e):
            print(f"PASS: Correctly raised: {e}")
        else:
            print(f"FAIL: Wrong exception raised: {e}")

if __name__ == "__main__":
    # Monkeypatch time.sleep to speed up tests
    ai_assistant.time.sleep = lambda x: print(f"  (Sleeping for {x:.2f}s - mocked)")
    
    test_retry_logic()
    test_quota_exhausted()
