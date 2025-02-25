import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

def create_progress_chart(df: pd.DataFrame) -> go.Figure:
    """Create a progress chart for categories."""
    fig = go.Figure()
    
    for _, row in df.iterrows():
        fig.add_trace(go.Indicator(
            mode="gauge+number",
            value=row['progress'] * 100,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': row['category_name']},
            gauge={
                'axis': {'range': [0, 100]},
                'bar': {'color': row['risk_color']},
                'steps': [
                    {'range': [0, 33], 'color': "lightgray"},
                    {'range': [33, 66], 'color': "gray"},
                    {'range': [66, 100], 'color': "darkgray"}
                ]
            }
        ))
    
    fig.update_layout(
        grid={'rows': len(df), 'columns': 1, 'pattern': "independent"},
        height=150 * len(df),
        showlegend=False,
        margin=dict(l=50, r=50, t=30, b=30)
    )
    
    return fig

def create_risk_distribution(df: pd.DataFrame) -> go.Figure:
    """Create a risk distribution chart."""
    fig = px.histogram(
        df,
        x='risk_score',
        nbins=20,
        title='Risk Score Distribution',
        labels={'risk_score': 'Risk Score', 'count': 'Number of Categories'}
    )
    
    fig.update_layout(
        showlegend=False,
        margin=dict(l=50, r=50, t=50, b=50)
    )
    
    return fig
