import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime, date
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import our custom modules
import database as db
from ai_assistant import parse_expense_with_ai, get_financial_advice, chat_with_assistant
from voice_parser import transcribe_audio_to_text, extract_expense_from_text
from ocr_scanner import extract_text_from_image, parse_receipt_data
from predictor import predict_next_month_expenses, predict_category_spending

# --- CACHED AI FUNCTIONS ---
# Move these to top level so Streamlit handles them consistently
@st.cache_data(show_spinner=False, ttl=3600)
def get_cached_advice(df_json):
    """Cached version of financial advice."""
    df = pd.read_json(df_json)
    return get_financial_advice(df)

@st.cache_data(show_spinner=False, ttl=1800)
def get_cached_chat(msg, df_json):
    """Cached version of AI chat."""
    df = pd.read_json(df_json)
    return chat_with_assistant(msg, df)

# Set up page configuration
st.set_page_config(
    page_title="AI Expense Tracker",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .reportview-container .main .block-container{
        padding-top: 2rem;
    }
    .stMetric {
        background-color: #f0f2f6;
        padding: 15px;
        border-radius: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Main Title
st.title("💸 AI-Powered Expense Tracker")

# --- AUTHENTICATION LOGIC ---
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.user_id = None
    st.session_state.username = None

def login_page():
    st.header("🔐 User Authentication")
    
    tab1, tab2 = st.tabs(["Login", "Sign Up"])
    
    with tab1:
        st.subheader("Login")
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Login")
            
            if submit:
                user_id = db.verify_user(username, password)
                if user_id:
                    st.session_state.authenticated = True
                    st.session_state.user_id = user_id
                    st.session_state.username = username
                    st.success(f"Welcome back, {username}!")
                    st.rerun()
                else:
                    st.error("Invalid username or password")
                    
    with tab2:
        st.subheader("Create Account")
        with st.form("signup_form"):
            new_username = st.text_input("New Username")
            new_password = st.text_input("New Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")
            submit = st.form_submit_button("Sign Up")
            
            if submit:
                if not new_username or not new_password:
                    st.error("Please fill in all fields")
                elif new_password != confirm_password:
                    st.error("Passwords do not match")
                else:
                    if db.create_user(new_username, new_password):
                        st.success("Account created! Please log in.")
                    else:
                        st.error("Username already exists")

if not st.session_state.authenticated:
    login_page()
    st.stop()

# --- LOGGED IN AREA ---
# Sidebar Navigation
st.sidebar.title(f"👋 Hello, {st.session_state.username}")
if st.sidebar.button("Logout"):
    st.session_state.authenticated = False
    st.session_state.user_id = None
    st.session_state.username = None
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", 
    ["Dashboard", "Add Expense (Manual)", "Voice Entry", "Receipt Scanner", "AI Financial Advisor", "Predictive Analytics"]
)

# Sidebar AI Settings
st.sidebar.markdown("---")
st.sidebar.subheader("⚙️ Settings")

api_key_input = st.sidebar.text_input("Zhipu API Key", type="password", help="Enter your Zhipu API Key. Or set ZHIPU_API_KEY in .env")
if api_key_input:
    os.environ["ZHIPU_API_KEY"] = api_key_input

# --- DASHBOARD PAGE ---
if page == "Dashboard":
    st.header("📊 Financial Dashboard")
    
    expenses_df = db.get_all_expenses(user_id=st.session_state.user_id)
    
    if expenses_df.empty:
        st.info("No expenses found. Start adding expenses to see your dashboard!")
    else:
        # Convert date column to datetime for easier manipulation
        expenses_df['date'] = pd.to_datetime(expenses_df['date'])
        
        # Key Metrics
        col1, col2, col3 = st.columns(3)
        current_month = datetime.now().month
        current_year = datetime.now().year
        
        this_month_df = expenses_df[(expenses_df['date'].dt.month == current_month) & (expenses_df['date'].dt.year == current_year)]
        total_this_month = this_month_df['amount'].sum()
        total_all_time = expenses_df['amount'].sum()
        
        with col1:
            st.metric(label="Total Spent (This Month)", value=f"₹{total_this_month:,.2f}")
        with col2:
            st.metric(label="Total Spent (All Time)", value=f"₹{total_all_time:,.2f}")
        with col3:
            st.metric(label="Total Transactions", value=len(expenses_df))

        # Charts
        st.markdown("---")
        colA, colB = st.columns(2)
        
        with colA:
            st.subheader("Spending by Category")
            if not this_month_df.empty:
                cat_summary = this_month_df.groupby('category')['amount'].sum().reset_index()
                fig_pie = px.pie(cat_summary, values='amount', names='category', hole=0.4, 
                                color_discrete_sequence=px.colors.sequential.Teal)
                st.plotly_chart(fig_pie, use_container_width=True)
            else:
                st.write("No data for this month.")

        with colB:
            st.subheader("Daily Spending Trend")
            if not this_month_df.empty:
                daily_summary = this_month_df.groupby(this_month_df['date'].dt.date)['amount'].sum().reset_index()
                fig_line = px.line(daily_summary, x='date', y='amount', markers=True,
                                  line_shape="spline", color_discrete_sequence=['#17becf'])
                st.plotly_chart(fig_line, use_container_width=True)
            else:
                st.write("No data for this month.")
                
        # Recent Transactions Table
        st.markdown("---")
        st.subheader("Recent Transactions")
        st.dataframe(expenses_df.sort_values(by='date', ascending=False).head(10), use_container_width=True)


# --- MANUAL ENTRY PAGE ---
elif page == "Add Expense (Manual)":
    st.header("📝 Manually Add Expense")
    
    with st.form("manual_entry_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            amount = st.number_input("Amount (₹)", min_value=0.01, format="%.2f", step=1.0)
            date_input = st.date_input("Date", value=date.today())
        with col2:
            categories = ["Food", "Transport", "Utilities", "Entertainment", "Shopping", "Health", "Other"]
            category = st.selectbox("Category", categories)
            description = st.text_input("Description (Optional)")
            
        submit = st.form_submit_button("Add Expense")
        
        if submit:
            db.add_expense(date_input.strftime('%Y-%m-%d'), amount, category, description, user_id=st.session_state.user_id)
            st.success(f"Added expense: ₹{amount:.2f} for {category}!")


# --- VOICE ENTRY PAGE ---
elif page == "Voice Entry":
    st.header("🎤 Voice Entry")
    st.write("Describe your expense using your voice.")
    
    colA, colB = st.columns(2)
    
    with colA:
        st.subheader("Option 1: Live Mic")
        st.info("Requires PyAudio installation.")
        if st.button("🎙️ Start Recording", type="primary"):
            with st.spinner("Listening... Please speak now."):
                spoken_text = transcribe_audio_to_text()
                # Use a flag to process outside the button block
                st.session_state['spoken_text'] = spoken_text

    with colB:
        st.subheader("Option 2: Upload Audio")
        st.info("Foolproof fallback (Upload a .wav or .mp3 file)")
        voice_file = st.file_uploader("Choose an audio file", type=['wav', 'mp3', 'm4a'])
        if voice_file:
            with st.spinner("Processing audio file..."):
                spoken_text = transcribe_audio_to_text(voice_file)
                st.session_state['spoken_text'] = spoken_text

    # Process results if found
    if 'spoken_text' in st.session_state:
        spoken_text = st.session_state['spoken_text']
        del st.session_state['spoken_text'] # Clear for next run
        
        if "Error" in spoken_text:
            st.error(spoken_text)
        else:
            st.success(f"Heard: '{spoken_text}'")
            
            with st.spinner("Analyzing with AI..."):
                ai_result = parse_expense_with_ai(spoken_text)
                
                if ai_result and 'amount' in ai_result and ai_result['amount'] > 0:
                    st.json(ai_result)
                    amt = ai_result.get('amount', 0.0)
                    cat = ai_result.get('category', "Other")
                    desc = ai_result.get('description', spoken_text)
                    dt_str = ai_result.get('date', date.today().strftime('%Y-%m-%d'))
                    if not dt_str: dt_str = date.today().strftime('%Y-%m-%d')
                    
                    db.add_expense(dt_str, amt, cat, desc)
                    st.balloons()
                    st.success("Expense added successfully via Voice AI!")
                else:
                    error_msg = ai_result.get('error', "AI parsing failed") if isinstance(ai_result, dict) else "AI parsing failed"
                    st.warning(f"AI parsing failed: {error_msg}. Using simple local parser.")
                    basic_result = extract_expense_from_text(spoken_text)
                    st.write("Parsed:", basic_result)
                    if basic_result['amount'] > 0:
                        db.add_expense(date.today().strftime('%Y-%m-%d'), basic_result['amount'], "Other", basic_result['description'], user_id=st.session_state.user_id)
                        st.success("Added expense using simple parser (Category: Other)!")
                    else:
                        st.error("Could not determine amount. Please try again or use manual entry.")


# --- RECEIPT SCANNER PAGE ---
elif page == "Receipt Scanner":
    st.header("🧾 Receipt Scanner (OCR)")
    st.write("Upload a picture of your receipt to automatically extract the total.")
    
    if 'ocr_data' not in st.session_state:
        st.session_state.ocr_data = None
    
    uploaded_file = st.file_uploader("Choose a receipt image", type=['png', 'jpg', 'jpeg'])
    
    # Reset OCR data if a new file is uploaded
    if uploaded_file is not None:
        if 'last_uploaded_ocr' not in st.session_state or st.session_state.last_uploaded_ocr != uploaded_file.name:
            st.session_state.ocr_data = None
            st.session_state.last_uploaded_ocr = uploaded_file.name

        st.image(uploaded_file, caption="Uploaded Receipt", width=300)
        
        if st.button("Step 1: Extract Data"):
            with st.spinner("Scanning image..."):
                raw_text = extract_text_from_image(uploaded_file)
                st.text_area("Extracted Raw Text", raw_text, height=100)
                
                with st.spinner("Analyzing text..."):
                    ai_result = parse_expense_with_ai(raw_text)
                    
                    if not ai_result or ai_result.get('amount', 0) <= 0:
                        st.warning("AI extraction failed. Using fallback parser.")
                        ai_result = parse_receipt_data(raw_text)
                    
                    if ai_result:
                        st.session_state.ocr_data = ai_result
                        st.success("Data extracted! Please review and save below.")
                    else:
                        st.error("Could not extract any data. Please try another image or enter manually.")

        # --- STEP 2: MANUAL REVIEW FORM ---
        if st.session_state.ocr_data:
            st.markdown("---")
            st.subheader("Step 2: Review & Edit Data")
            
            with st.form("ocr_review_form"):
                col1, col2 = st.columns(2)
                
                # Pre-fill with extracted data
                ext_amt = float(st.session_state.ocr_data.get('amount', 0.0))
                ext_date_str = st.session_state.ocr_data.get('date', "")
                try:
                    ext_date = datetime.strptime(ext_date_str, '%Y-%m-%d').date() if ext_date_str else date.today()
                except:
                    ext_date = date.today()
                    
                ext_cat = st.session_state.ocr_data.get('category', "Other")
                if ext_cat not in ["Food", "Transport", "Utilities", "Entertainment", "Shopping", "Health", "Other"]:
                    ext_cat = "Other"
                    
                ext_desc = st.session_state.ocr_data.get('description', "Receipt Scan")

                with col1:
                    review_amount = st.number_input("Amount (₹)", min_value=0.0, value=ext_amt, format="%.2f")
                    review_date = st.date_input("Date", value=ext_date)
                with col2:
                    categories = ["Food", "Transport", "Utilities", "Entertainment", "Shopping", "Health", "Other"]
                    review_cat = st.selectbox("Category", categories, index=categories.index(ext_cat))
                    review_desc = st.text_input("Description", value=ext_desc)
                
                save_btn = st.form_submit_button("Step 3: Confirm & Save Expense")
                
                if save_btn:
                    if review_amount > 0:
                        db.add_expense(
                            review_date.strftime('%Y-%m-%d'), 
                            review_amount, 
                            review_cat, 
                            review_desc, 
                            user_id=st.session_state.user_id
                        )
                        st.balloons()
                        st.success(f"Added: ₹{review_amount:.2f} to {review_cat}!")
                        # Clear OCR data after saving
                        st.session_state.ocr_data = None
                        st.rerun()
                    else:
                        st.error("Amount must be greater than 0.")


# --- AI FINANCIAL ADVISOR ---
elif page == "AI Financial Advisor":
    st.header("🤖 AI Financial Assistant")
    
    expenses_df = db.get_all_expenses(user_id=st.session_state.user_id)
    
    api_key_valid = False
    if os.environ.get("ZHIPU_API_KEY"):
        api_key_valid = True
        
    if api_key_valid:
        st.success("Zhipu API Key Active. AI is ready to help!")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.subheader("Quick Insights")
            if st.button("Generate Financial Advice"):
                # Check for cooldown
                now = datetime.now()
                last_error_time = st.session_state.get('last_quota_error_time')
                if last_error_time and (now - last_error_time).total_seconds() < 60:
                    st.warning(f"AI is cooling down. Please wait {60 - int((now - last_error_time).total_seconds())}s.")
                else:
                    with st.spinner("Analyzing your spending..."):
                        advice = get_cached_advice(expenses_df.to_json())
                        if "Quota Exhausted" in advice:
                            st.session_state['last_quota_error_time'] = datetime.now()
                            st.error(advice)
                        elif "Error" in advice:
                            st.error(advice)
                        else:
                            st.markdown(advice)
                    
        with col2:
            st.subheader("Chat with your Advisor")
            user_msg = st.text_input("Ask a question (e.g., 'How can I save on food?', 'What is my biggest expense?')")
            if st.button("Ask AI"):
                if user_msg:
                    with st.spinner("Thinking..."):
                        reply = get_cached_chat(user_msg, expenses_df.to_json())
                        if "Quota Exhausted" in reply:
                            st.session_state['last_quota_error_time'] = datetime.now()
                        st.info(reply)
                else:
                    st.warning("Please type a message.")
    else:
        st.error("⚠️ Zhipu API Key is missing. Please enter it in the sidebar settings to use the AI Advisor.")


# --- PREDICTIVE ANALYTICS ---
elif page == "Predictive Analytics":
    st.header("📈 Predictive Analytics")
    st.write("Using historical data to forecast future spending.")
    
    expenses_df = db.get_all_expenses(user_id=st.session_state.user_id)
    
    if expenses_df.empty or len(expenses_df) < 5:
        st.warning("Not enough data to run predictions. Please add more expenses (at least 5).")
    else:
        with st.spinner("Running forecasting models..."):
            prediction = predict_next_month_expenses(expenses_df.copy())
            
            if "error" in prediction:
                st.warning(prediction["error"])
            else:
                st.subheader(f"Next Month's Forecast: **{prediction['next_month']}**")
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Predicted Total Spending", f"₹{prediction['prediction']:,.2f}")
                with col2:
                    st.metric("Trend", prediction['trend'].upper())
                with col3:
                    st.metric("Confidence", prediction['confidence'])
                    
                st.markdown("---")
                # Group data to show history visual
                df = expenses_df.copy()
                df['date'] = pd.to_datetime(df['date'])
                df['year_month'] = df['date'].dt.to_period('M').astype(str)
                monthly = df.groupby('year_month')['amount'].sum().reset_index()
                
                fig = px.bar(monthly, x='year_month', y='amount', title="Historical Monthly Spending")
                # Add prediction line roughly
                fig.add_scatter(x=[monthly['year_month'].iloc[-1], "Next Month"], 
                                y=[monthly['amount'].iloc[-1], prediction['prediction']],
                                mode='lines+markers', name='Forecast Trend', line=dict(color='red', dash='dash'))
                
                st.plotly_chart(fig, use_container_width=True)
