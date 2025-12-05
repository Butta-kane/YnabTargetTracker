import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from datetime import datetime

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


def create_spending_gauge(spent: float, budgeted: float, title: str = "Spending") -> go.Figure:
    """Create a gauge showing spending vs budget."""
    if budgeted <= 0:
        percent = 0
    else:
        percent = min((abs(spent) / budgeted) * 100, 150)
    
    if percent < 75:
        color = "#2ecc71"  # Green
    elif percent < 100:
        color = "#f1c40f"  # Yellow
    else:
        color = "#e74c3c"  # Red
    
    max_range = max(budgeted * 1.2, abs(spent) * 1.1, 100)
    safe_budgeted = max(budgeted, 1)
    
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=abs(spent),
        number={'prefix': "$", 'valueformat': ',.2f'},
        delta={'reference': budgeted, 'decreasing': {'color': "#2ecc71"}, 'increasing': {'color': "#e74c3c"}},
        title={'text': title, 'font': {'size': 16}},
        gauge={
            'axis': {'range': [0, max_range], 'tickprefix': '$'},
            'bar': {'color': color},
            'steps': [
                {'range': [0, safe_budgeted * 0.75], 'color': "rgba(46, 204, 113, 0.2)"},
                {'range': [safe_budgeted * 0.75, safe_budgeted], 'color': "rgba(241, 196, 15, 0.2)"},
                {'range': [safe_budgeted, safe_budgeted * 1.5], 'color': "rgba(231, 76, 60, 0.2)"}
            ],
            'threshold': {
                'line': {'color': "black", 'width': 4},
                'thickness': 0.75,
                'value': budgeted
            }
        }
    ))
    
    fig.update_layout(height=300, margin=dict(l=20, r=20, t=60, b=20))
    return fig


def create_pace_indicator(pace_data: dict) -> go.Figure:
    """Create a visual indicator for spending pace."""
    daily_target = pace_data.get('daily_target', 0)
    daily_actual = pace_data.get('daily_actual', 0)
    
    if daily_target <= 0:
        pace_percent = 0
    else:
        pace_percent = (daily_actual / daily_target) * 100
    
    if pace_percent < 90:
        color = "#2ecc71"
        status = "Under Budget Pace"
    elif pace_percent < 110:
        color = "#f1c40f"
        status = "On Pace"
    else:
        color = "#e74c3c"
        status = "Over Budget Pace"
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=['Daily Target'],
        y=[daily_target],
        name='Target',
        marker_color='rgba(100, 100, 100, 0.5)',
        text=[f'${daily_target:.2f}'],
        textposition='outside'
    ))
    
    fig.add_trace(go.Bar(
        x=['Your Pace'],
        y=[daily_actual],
        name='Actual',
        marker_color=color,
        text=[f'${daily_actual:.2f}'],
        textposition='outside'
    ))
    
    fig.update_layout(
        title=status,
        barmode='group',
        height=250,
        showlegend=False,
        yaxis_title='$/day',
        margin=dict(l=40, r=40, t=60, b=40)
    )
    
    return fig


def create_top_payees_chart(payees_df: pd.DataFrame) -> go.Figure:
    """Create a horizontal bar chart of top payees."""
    if payees_df.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="No transaction data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    fig = go.Figure(go.Bar(
        x=payees_df['total_spent'],
        y=payees_df['payee_name'],
        orientation='h',
        marker_color='#3498db',
        text=[f'${x:.2f}' for x in payees_df['total_spent']],
        textposition='outside'
    ))
    
    fig.update_layout(
        title='Where You Spend Most',
        xaxis_title='Total Spent',
        yaxis={'categoryorder': 'total ascending'},
        height=max(300, len(payees_df) * 40),
        margin=dict(l=150, r=50, t=60, b=40)
    )
    
    return fig


def create_transaction_timeline(df: pd.DataFrame) -> go.Figure:
    """Create a timeline of transactions."""
    if df.empty:
        fig = go.Figure()
        fig.add_annotation(
            text="No transactions found",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    df_sorted = df.sort_values('date', ascending=True).copy()
    df_sorted['cumulative'] = df_sorted['amount'].abs().cumsum()
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df_sorted['date'],
        y=df_sorted['cumulative'],
        mode='lines+markers',
        name='Cumulative Spending',
        line={'color': '#e74c3c', 'width': 2},
        fill='tozeroy',
        fillcolor='rgba(231, 76, 60, 0.2)',
        hovertemplate='%{x}<br>Total: $%{y:.2f}<extra></extra>'
    ))
    
    fig.update_layout(
        title='Spending Over Time',
        xaxis_title='Date',
        yaxis_title='Cumulative Spending ($)',
        height=300,
        margin=dict(l=50, r=50, t=60, b=40)
    )
    
    return fig


def create_net_worth_summary(net_worth_data: dict) -> go.Figure:
    """Create a net worth summary visualization."""
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=['Assets', 'Liabilities', 'Net Worth'],
        y=[net_worth_data['assets'], net_worth_data['liabilities'], net_worth_data['net_worth']],
        marker_color=['#2ecc71', '#e74c3c', '#3498db' if net_worth_data['net_worth'] >= 0 else '#e74c3c'],
        text=[f"${x:,.2f}" for x in [net_worth_data['assets'], net_worth_data['liabilities'], net_worth_data['net_worth']]],
        textposition='outside'
    ))
    
    fig.update_layout(
        title='Financial Snapshot',
        yaxis_title='Amount ($)',
        height=350,
        margin=dict(l=50, r=50, t=60, b=40)
    )
    
    return fig


def create_budget_trend(months_data: list) -> go.Figure:
    """Create a budget progress trend over time showing income, activity, and available funds."""
    if not months_data:
        fig = go.Figure()
        fig.add_annotation(
            text="No historical data available",
            xref="paper", yref="paper",
            x=0.5, y=0.5, showarrow=False
        )
        return fig
    
    dates = []
    income = []
    activity = []
    to_be_budgeted = []
    
    for m in months_data:
        month_str = m.get('month', '')
        if month_str:
            dates.append(month_str)
            inc = m.get('income', 0) / 1000
            raw_activity = m.get('activity', 0) / 1000
            spending = max(0, -raw_activity)
            tbb = m.get('to_be_budgeted', 0) / 1000
            income.append(inc)
            activity.append(spending)
            to_be_budgeted.append(tbb)
    
    dates.reverse()
    income.reverse()
    activity.reverse()
    to_be_budgeted.reverse()
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        x=dates,
        y=income,
        name='Income',
        marker_color='#2ecc71'
    ))
    
    fig.add_trace(go.Bar(
        x=dates,
        y=activity,
        name='Spending',
        marker_color='#e74c3c'
    ))
    
    fig.add_trace(go.Scatter(
        x=dates,
        y=to_be_budgeted,
        mode='lines+markers',
        name='Ready to Assign',
        line={'color': '#3498db', 'width': 3}
    ))
    
    fig.update_layout(
        title='Monthly Income vs Spending',
        xaxis_title='Month',
        yaxis_title='Amount ($)',
        barmode='group',
        height=400,
        margin=dict(l=50, r=50, t=60, b=40),
        legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1)
    )
    
    return fig


def create_progress_chart_formatted(df) -> go.Figure:
    """Create a horizontal bar chart showing category progress with amounts."""
    if len(df) == 0:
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

    sorted_df = df.sort_values('progress', ascending=True)
    
    categories = []
    for _, row in sorted_df.iterrows():
        current_dollars = row['current_amount'] / 1000
        target_dollars = row['target_amount'] / 1000
        categories.append(f"{row['category_name']}<br><sub>${current_dollars:,.0f} / ${target_dollars:,.0f}</sub>")
    
    raw_progress = (sorted_df['progress'] * 100).tolist()
    bar_values = [min(v, 100) for v in raw_progress]
    colors = sorted_df['risk_color'].tolist()
    
    bar_labels = []
    for v in raw_progress:
        if v > 100:
            bar_labels.append(f"{v:.0f}%")
        else:
            bar_labels.append(f"{v:.0f}%")
    
    hover_texts = []
    for _, row in sorted_df.iterrows():
        current_dollars = row['current_amount'] / 1000
        target_dollars = row['target_amount'] / 1000
        progress_pct = row['progress'] * 100
        status = " (Over Target)" if progress_pct > 100 else ""
        hover_texts.append(
            f"<b>{row['category_name']}</b>{status}<br>"
            f"Progress: {progress_pct:.1f}%<br>"
            f"Current: ${current_dollars:,.2f}<br>"
            f"Target: ${target_dollars:,.2f}<br>"
            f"Days Left: {row['days_remaining']}<br>"
            f"Risk Score: {row['risk_score']:.2f}"
        )
    
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        y=categories,
        x=[100] * len(categories),
        orientation='h',
        marker=dict(color='#e8e8e8'),
        hoverinfo='skip',
        showlegend=False
    ))
    
    fig.add_trace(go.Bar(
        y=categories,
        x=bar_values,
        orientation='h',
        marker=dict(color=colors),
        text=bar_labels,
        textposition='inside',
        textfont=dict(color='white', size=12),
        hovertemplate='%{customdata}<extra></extra>',
        customdata=hover_texts,
        showlegend=False
    ))
    
    n_categories = len(df)
    height_per_bar = 50
    min_height = 300
    max_height = 800
    chart_height = max(min_height, min(max_height, n_categories * height_per_bar))
    
    fig.update_layout(
        barmode='overlay',
        height=chart_height,
        xaxis=dict(
            title='Progress (%)',
            range=[0, 105],
            ticksuffix='%',
            showgrid=True,
            gridcolor='#f0f0f0'
        ),
        yaxis=dict(
            title='',
            tickfont=dict(size=11),
            automargin=True
        ),
        margin=dict(l=10, r=30, t=20, b=40),
        plot_bgcolor='white',
        hoverlabel=dict(
            bgcolor='white',
            font_size=12,
            font_family='Arial'
        )
    )

    return fig