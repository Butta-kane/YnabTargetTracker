import streamlit as st
import pandas as pd
from utils.ynab_client import YNABClient
from utils.data_processor import DataProcessor
from components.filters import create_filters
from components.charts import create_progress_chart, create_risk_distribution

# Page configuration
st.set_page_config(
    page_title="YNAB Goal Tracker",
    page_icon="💰",
    layout="wide"
)

# Initialize session state
if 'client' not in st.session_state:
    st.session_state.client = YNABClient()

# Title and description
st.title("YNAB Goal Tracker")
st.markdown("""
    Track your budget categories and their progress towards goals.
    Visualize risk levels and identify categories that need attention.
""")

# Check for API key
if not st.session_state.client.api_key:
    st.error("YNAB API key is missing. Please set your YNAB_API_KEY environment variable.")
    st.info("You can set secrets in the Replit Secrets tab.")
    st.stop()

# Get budgets
budgets = st.session_state.client.get_budgets()
if not budgets:
    st.error("No budgets found. Check your API key and network connection.")
    st.stop()

selected_budget = st.selectbox(
    "Select Budget",
    options=[(b['id'], b['name']) for b in budgets],
    format_func=lambda x: x[1]
)

if selected_budget:
    # Fetch and process category data
    categories = st.session_state.client.get_categories(selected_budget[0])
    
    if not categories:
        st.error("No categories found for the selected budget. Check your API key and network connection.")
        st.stop()
        
    df = DataProcessor.process_categories(categories)
    
    if df.empty:
        st.warning("No categories with goals found in the selected budget.")
        st.stop()
    
    # Add risk colors
    df['risk_color'] = df['risk_score'].apply(DataProcessor.get_risk_color)
    
    # Create filters
    selected_group, risk_threshold = create_filters(df)
    
    # Filter data
    filtered_df = df
    if selected_group != "All":
        filtered_df = filtered_df[filtered_df['group_name'] == selected_group]
    filtered_df = filtered_df[filtered_df['risk_score'] >= risk_threshold]
    
    # Display metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Categories", len(filtered_df))
    with col2:
        st.metric("High Risk Categories", len(filtered_df[filtered_df['risk_score'] >= 0.7]))
    with col3:
        st.metric("Average Risk Score", f"{filtered_df['risk_score'].mean():.2f}")
    
    # Display charts
    st.subheader("Category Progress")
    
    if filtered_df.empty:
        st.warning("No categories match the current filters. Try adjusting your filter criteria.")
    else:
        # Sort by risk score for better visualization
        chart_df = filtered_df.sort_values('risk_score', ascending=False)
        progress_chart = create_progress_chart(chart_df)
        st.plotly_chart(progress_chart, use_container_width=True, key="progress_chart")
    
    st.subheader("Risk Distribution")
    risk_chart = create_risk_distribution(filtered_df)
    st.plotly_chart(risk_chart, use_container_width=True, key="risk_chart")
    
    # Display detailed table
    st.subheader("Category Details")
    st.dataframe(
        filtered_df[[
            'category_name', 'group_name', 'current_amount',
            'target_amount', 'days_remaining', 'risk_score'
        ]].sort_values('risk_score', ascending=False),
        hide_index=True
    )
