import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from datetime import datetime

def predict_next_month_expenses(expenses_df):
    """
    Very simple linear regression over monthly totals to "predict" next month.
    In a real app with more data, you'd use ARIMA or Prophet.
    """
    if expenses_df.empty or len(expenses_df) < 5:
        return {"error": "Need more data (at least 5 transactions) for a reliable prediction."}
        
    try:
        # We need a proper datetime copy
        df = expenses_df.copy()
        
        # Convert date strings to datetime if they aren't already
        df['date'] = pd.to_datetime(df['date'])
        
        # Group by Year and Month
        df['year_month'] = df['date'].dt.to_period('M')
        monthly_totals = df.groupby('year_month')['amount'].sum().reset_index()
        
        if len(monthly_totals) < 2:
            return {"error": "Need expenses spanning at least 2 distinct months to forecast."}
            
        # Convert periods to a numeric index (0, 1, 2, ...)
        X = np.arange(len(monthly_totals)).reshape(-1, 1)
        y = monthly_totals['amount'].values
        
        model = LinearRegression()
        model.fit(X, y)
        
        # Predict the next month (index = len(monthly_totals))
        next_month_idx = np.array([[len(monthly_totals)]])
        predicted_amount = model.predict(next_month_idx)[0]
        
        # Determine the name of the next month
        last_month = monthly_totals['year_month'].iloc[-1]
        next_month = (last_month + 1).strftime('%B %Y')
        
        # Ensure it doesn't predict negative
        predicted_amount = max(0, predicted_amount)
        
        return {
            "prediction": predicted_amount,
            "next_month": next_month,
            "trend": "up" if model.coef_[0] > 0 else "down",
            "confidence": "Low (linear model on limited data)"
        }
        
    except Exception as e:
        return {"error": f"Failed to run predictive model: {e}"}

def predict_category_spending(expenses_df):
    """
    Predicts the top category likely to be overspent next month based on growth.
    """
    # Simply calculating total per category for now, but this could be
    # expanded to category-specific time series.
    if expenses_df.empty:
        return None
        
    summary = expenses_df.groupby('category')['amount'].sum().sort_values(ascending=False)
    if not summary.empty:
        top_cat = summary.index[0]
        return top_cat
    
    return None
