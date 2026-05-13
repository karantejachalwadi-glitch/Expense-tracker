# 💸 AI-Powered Expense Tracker

A modern, lightweight personal finance assistant that uses Zhipu AI to track expenses via text, voice, and receipt scanning.

## 🚀 Key Features

*   **📊 Smart Dashboard**: Visualize your spending habits with interactive charts and daily trends.
*   **🔐 Secure Authentication**: Multi-user support with a robust Login and Sign Up system (SQLite-backed).
*   **🧾 Advanced Receipt Scanner**: Upload receipt images. Uses Zhipu Vision capabilities to extract data with a **Manual Review** step to ensure 100% accuracy before saving.
*   **🎤 Voice Entry**: 
    *   **Live Mic**: Record expenses directly in the app.
    *   **Audio Upload**: Upload `.wav`, `.mp3`, or `.m4a` files (foolproof fallback).
*   **🤖 AI Financial Advisor**: Chat with an AI that understands your spending patterns and provides saving tips with automatic retry logic for API stability.
*   **📈 Predictive Analytics**: Forecast next month's spending based on historical data.

## 🛠️ Setup Instructions

### 1. Prerequisites
*   Python 3.9 or higher (Compatible with 3.14).
*   An **Zhipu API Key** (Get one at Zhipu API).

### 2. Installation
Open your terminal in the project folder and run:
```bash
pip install -r requirements.txt
```
*Note: This version is optimized to be lightweight. It uses `sounddevice` for audio and Zhipu Vision API for OCR to avoid multi-gigabyte downloads like Torch.*

### 3. Configuration
1.  Create a file named `.env` in the root folder.
2.  Add your API key:
    ```text
    ZHIPU_API_KEY=your_actual_key_here
    ```

### 4. How to Run
```bash
python -m streamlit run app.py
''
```

## 📁 Project Structure

*   `app.py`: Main Streamlit UI, Routing, and Session Management.
*   `ai_assistant.py`: Zhipu AI API integration with retry logic and financial analysis.
*   `ocr_scanner.py`: Image processing and cloud-vision OCR prompts.
*   `voice_parser.py`: Multi-modal audio transcription (Live Mix & File Upload).
*   `database.py`: SQLite abstraction layer for users and expense persistence.
*   `predictor.py`: Time-series forecasting using Scikit-Learn.

## 📚 Tech Stack
*   **Frontend**: Streamlit
*   **LLM**: Zhipu AI (GLM)
*   **Analytics**: Pandas, Scikit-Learn
*   **Visualization**: Plotly
*   **Database**: SQLite (SQLAlchemy-ready)

## 🛡️ License
MIT License
