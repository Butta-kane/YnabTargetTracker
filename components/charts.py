import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

def create_progress_chart(df: pd.DataFrame) -> go.Figure:
    """Create a progress chart for categories."""
    if len(df) == 0:
        # Return empty figure with message if no data
        fig = go.Figure()
        fig.add_annotation(
            text="No data available for selected filters",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False
        )
        return fig

    # Create subplot figure
    fig = go.Figure()

    # Add traces for each category
    for idx, row in df.iterrows():
        y_position = 1 - (idx / len(df))  # Distribute evenly vertically

        fig.add_trace(go.Indicator(
            mode="gauge+number",
            value=row['progress'] * 100,
            title={'text': f"{row['category_name']} ({row['current_amount']}/{row['target_amount']})",
                   'font': {'size': 12}},
            domain={'x': [0.1, 0.9], 'y': [y_position - 0.1, y_position + 0.1]},
            gauge={
                'axis': {'range': [0, 100], 'tickwidth': 1, 'tickcolor': "darkblue"},
                'bar': {'color': row['risk_color']},
                'steps': [
                    {'range': [0, 33], 'color': "lightgray"},
                    {'range': [33, 66], 'color': "gray"},
                    {'range': [66, 100], 'color': "darkgray"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 100
                }
            },
            number={'suffix': "%", 'font': {'size': 16}}
        ))

    # Update layout with better spacing
    height_per_category = 100  # Height allocation per category
    fig.update_layout(
        height=max(height_per_category * min(len(df), 20), 400),  # Cap at 20 categories, minimum height of 400px
        showlegend=False,
        margin=dict(l=50, r=50, t=50, b=50)
    )

    return fig

def create_risk_distribution(df: pd.DataFrame) -> go.Figure:
    """Create a risk distribution chart."""
    if len(df) == 0:
        # Return empty figure with message if no data
        fig = go.Figure()
        fig.add_annotation(
            text="No data available for selected filters",
            xref="paper",
            yref="paper",
            x=0.5,
            y=0.5,
            showarrow=False
        )
        return fig

    fig = px.histogram(
        df,
        x='risk_score',
        nbins=20,
        title='Risk Score Distribution',
        labels={'risk_score': 'Risk Score', 'count': 'Number of Categories'},
        color_discrete_sequence=['#1f77b4']
    )

    fig.update_layout(
        showlegend=False,
        margin=dict(l=50, r=50, t=50, b=50),
        height=400
    )

    return fig