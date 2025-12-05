import streamlit as st
import pandas as pd
from typing import Tuple

def create_filters(df: pd.DataFrame) -> Tuple[str, float]:
    """Create and handle filtering components."""
    col1, col2 = st.columns(2)
    
    with col1:
        selected_group = st.selectbox(
            "Filter by Category Group",
            options=["All"] + list(df['group_name'].unique()),
            key="goal_tracker_category_group_filter"
        )
    
    with col2:
        risk_threshold = st.slider(
            "Risk Score Threshold",
            min_value=0.0,
            max_value=1.0,
            value=0.0,
            step=0.1,
            help="Show categories with risk score above this threshold",
            key="goal_tracker_risk_threshold_slider"
        )
    
    return selected_group, risk_threshold
