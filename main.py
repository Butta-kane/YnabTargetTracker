import streamlit as st
import pandas as pd
from datetime import datetime, date
import calendar
from utils.ynab_client import YNABClient
from utils.data_processor import DataProcessor
from utils.ai_agent import BudgetAIAgent
from components.filters import create_filters
from components.charts import (
    create_progress_chart_formatted, 
    create_risk_distribution,
    create_spending_gauge,
    create_pace_indicator,
    create_top_payees_chart,
    create_transaction_timeline,
    create_net_worth_summary,
    create_budget_trend
)

st.set_page_config(
    page_title="YNAB Financial Dashboard",
    page_icon="💰",
    layout="wide"
)

if 'client' not in st.session_state:
    st.session_state.client = YNABClient()

st.title("YNAB Financial Dashboard")
st.markdown("Take control of your spending and track your financial progress.")

if not st.session_state.client.api_key:
    st.error("YNAB API key is missing. Please set your YNAB_API_KEY environment variable.")
    st.info("You can set secrets in the Replit Secrets tab.")
    st.stop()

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
    budget_id = selected_budget[0]
    
    tab1, tab2, tab3, tab4 = st.tabs(["Spending Watch", "Financial Progress", "Goal Tracker", "AI Assistant"])
    
    with tab1:
        st.header("Category Spending Tracker")
        st.markdown("Monitor any category's spending to stay on budget.")
        
        categories = st.session_state.client.get_categories(budget_id)
        
        if not categories:
            st.error("Could not load categories.")
        else:
            dining_cat = DataProcessor.find_dining_category(categories)
            
            all_categories = []
            for group in categories:
                for cat in group.get('categories', []):
                    all_categories.append({
                        'id': cat.get('id'),
                        'name': f"{group['name']}: {cat['name']}",
                        'budgeted': cat.get('budgeted', 0) / 1000,
                        'activity': cat.get('activity', 0) / 1000
                    })
            
            if dining_cat:
                default_idx = next((i for i, c in enumerate(all_categories) if c['id'] == dining_cat['id']), 0)
            else:
                default_idx = 0
            
            selected_cat = st.selectbox(
                "Select Category to Track",
                options=all_categories,
                format_func=lambda x: x['name'],
                index=default_idx,
                key="spending_category"
            )
            
            if selected_cat:
                today = date.today()
                first_of_month = today.replace(day=1)
                days_in_month = calendar.monthrange(today.year, today.month)[1]
                
                budgeted = selected_cat['budgeted']
                spent = abs(selected_cat['activity'])
                
                col1, col2 = st.columns(2)
                
                with col1:
                    gauge = create_spending_gauge(spent, budgeted, f"{selected_cat['name'].split(': ')[-1]} Spending")
                    st.plotly_chart(gauge, use_container_width=True, key="dining_gauge")
                
                with col2:
                    pace_data = DataProcessor.calculate_spending_pace(
                        spent, budgeted, today.day, days_in_month
                    )
                    pace_chart = create_pace_indicator(pace_data)
                    st.plotly_chart(pace_chart, use_container_width=True, key="pace_chart")
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Budget", f"${budgeted:,.2f}")
                with col2:
                    st.metric("Spent", f"${spent:,.2f}")
                with col3:
                    remaining = budgeted - spent
                    st.metric("Remaining", f"${remaining:,.2f}", 
                             delta=f"{'Over' if remaining < 0 else ''}")
                with col4:
                    if pace_data['days_remaining'] > 0 and remaining > 0:
                        daily_allowance = remaining / pace_data['days_remaining']
                        st.metric("Daily Allowance", f"${daily_allowance:,.2f}")
                    else:
                        st.metric("Daily Allowance", "$0.00")
                
                if pace_data['projected_overspend'] > 0:
                    st.warning(f"At your current pace, you're projected to overspend by ${pace_data['projected_overspend']:,.2f} this month!")
                elif pace_data['pace_status'] == 'under_pace':
                    st.success("You're spending less than your daily target. Keep it up!")
                
                st.subheader("Recent Transactions")
                
                transactions = st.session_state.client.get_transactions(
                    budget_id, 
                    since_date=first_of_month.isoformat(),
                    category_id=selected_cat['id']
                )
                
                if transactions:
                    tx_df = DataProcessor.process_transactions(transactions)
                    
                    if not tx_df.empty:
                        timeline = create_transaction_timeline(tx_df)
                        st.plotly_chart(timeline, use_container_width=True, key="tx_timeline")
                        
                        st.subheader("Where You're Spending")
                        top_payees = DataProcessor.get_top_payees(tx_df, limit=10)
                        payees_chart = create_top_payees_chart(top_payees)
                        st.plotly_chart(payees_chart, use_container_width=True, key="payees_chart")
                        
                        st.subheader("Transaction Details")
                        display_df = tx_df[['date', 'payee_name', 'amount', 'memo']].copy()
                        display_df['amount'] = display_df['amount'].apply(lambda x: f"${abs(x):,.2f}")
                        display_df['date'] = display_df['date'].dt.strftime('%Y-%m-%d')
                        display_df.columns = ['Date', 'Payee', 'Amount', 'Memo']
                        st.dataframe(display_df.sort_values('Date', ascending=False), hide_index=True)
                    else:
                        st.info("No transactions found for this category this month.")
                else:
                    st.info("No transactions found for this category this month.")
    
    with tab2:
        st.header("Financial Progress")
        st.markdown("See if you're actually getting ahead financially.")
        
        accounts = st.session_state.client.get_accounts(budget_id)
        
        if accounts:
            net_worth_data = DataProcessor.calculate_net_worth(accounts)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Assets", f"${net_worth_data['assets']:,.2f}")
            with col2:
                st.metric("Total Liabilities", f"${net_worth_data['liabilities']:,.2f}")
            with col3:
                st.metric("Net Worth", f"${net_worth_data['net_worth']:,.2f}")
            
            nw_chart = create_net_worth_summary(net_worth_data)
            st.plotly_chart(nw_chart, use_container_width=True, key="nw_chart")
            
            months = st.session_state.client.get_months(budget_id)
            if months:
                st.subheader("Income vs Spending Trend")
                trend_chart = create_budget_trend(months[:12])
                st.plotly_chart(trend_chart, use_container_width=True, key="trend_chart")
                
                st.info("If your income bars are consistently taller than spending bars, you're making progress! The blue line shows how much money is available to budget.")
            
            st.subheader("Account Breakdown")
            
            account_data = []
            for acc in accounts:
                if not acc.get('closed'):
                    account_data.append({
                        'Account': acc.get('name'),
                        'Type': acc.get('type', '').replace('_', ' ').title(),
                        'Balance': acc.get('balance', 0) / 1000,
                        'Cleared': acc.get('cleared_balance', 0) / 1000
                    })
            
            if account_data:
                acc_df = pd.DataFrame(account_data)
                acc_df['Balance'] = acc_df['Balance'].apply(lambda x: f"${x:,.2f}")
                acc_df['Cleared'] = acc_df['Cleared'].apply(lambda x: f"${x:,.2f}")
                st.dataframe(acc_df, hide_index=True)
            
            savings_rate_info = st.expander("Understanding Your Progress")
            with savings_rate_info:
                st.markdown("""
                **Net Worth** is your total assets minus your liabilities. 
                
                To make real financial progress:
                - Increase assets (savings, investments)
                - Decrease liabilities (pay down debt)
                - Track this over time to see if you're moving in the right direction
                
                **Tip:** Check this view monthly to see if your net worth is growing!
                """)
        else:
            st.warning("Could not load account information.")
    
    with tab3:
        st.header("Goal Tracker")
        st.markdown("Track your budget categories and their progress towards goals.")
        
        categories = st.session_state.client.get_categories(budget_id)
        
        if not categories:
            st.error("No categories found.")
        else:
            df = DataProcessor.process_categories(categories)
            
            if df.empty:
                st.warning("No categories with goals found in the selected budget.")
            else:
                df['risk_color'] = df['risk_score'].apply(DataProcessor.get_risk_color)
                
                selected_group, risk_threshold = create_filters(df)
                
                filtered_df = df
                if selected_group != "All":
                    filtered_df = filtered_df[filtered_df['group_name'] == selected_group]
                filtered_df = filtered_df[filtered_df['risk_score'] >= risk_threshold]
                
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Total Categories", len(filtered_df))
                with col2:
                    critical_count = len(filtered_df[filtered_df['risk_score'] >= 0.8])
                    st.metric("Critical", critical_count, help="Severely behind with imminent deadline")
                with col3:
                    high_count = len(filtered_df[(filtered_df['risk_score'] >= 0.6) & (filtered_df['risk_score'] < 0.8)])
                    st.metric("High Risk", high_count)
                with col4:
                    avg_risk = filtered_df['risk_score'].mean() if not filtered_df.empty else 0
                    st.metric("Average Risk", f"{avg_risk:.2f}")
                
                st.subheader("Category Progress")
                
                if filtered_df.empty:
                    st.warning("No categories match the current filters.")
                else:
                    chart_df = filtered_df.sort_values('risk_score', ascending=False)
                    progress_chart = create_progress_chart_formatted(chart_df)
                    st.plotly_chart(progress_chart, use_container_width=True, key="progress_chart")
                
                st.subheader("Risk Distribution")
                risk_chart = create_risk_distribution(filtered_df)
                st.plotly_chart(risk_chart, use_container_width=True, key="risk_chart")
                
                st.subheader("Category Details")
                if not filtered_df.empty:
                    display_df = filtered_df[[
                        'category_name', 'group_name', 'goal_percentage',
                        'target_amount', 'days_remaining', 'risk_score', 'risk_level'
                    ]].copy()
                    display_df['goal_percentage'] = display_df['goal_percentage'].apply(lambda x: f"{x}%")
                    display_df['target_amount'] = display_df['target_amount'].apply(lambda x: f"${x/1000:,.2f}")
                    display_df.columns = ['Category', 'Group', 'Progress', 'Target', 'Days Left', 'Risk Score', 'Risk Level']
                    st.dataframe(
                        display_df.sort_values('Risk Score', ascending=False),
                        hide_index=True
                    )
    
    with tab4:
        st.header("AI Budget Assistant")
        st.markdown("Chat with your budget! Ask questions, add transactions, or move money between categories.")
        
        if 'ai_agent' not in st.session_state or st.session_state.get('ai_agent_budget_id') != budget_id:
            st.session_state.ai_agent = BudgetAIAgent(st.session_state.client, budget_id)
            st.session_state.ai_agent_budget_id = budget_id
        
        if 'chat_messages' not in st.session_state:
            st.session_state.chat_messages = []
        
        st.markdown("**Try asking:**")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("""
            - "How much have I spent on groceries this month?"
            - "Add a $15.50 transaction at Starbucks to Dining Out"
            - "What's my budget overview?"
            """)
        with col2:
            st.markdown("""
            - "Move $50 from Dining Out to Groceries"
            - "How should I allocate a $2000 paycheck?"
            - "Check for any spending alerts"
            """)
        
        st.divider()
        
        for message in st.session_state.chat_messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        
        if prompt := st.chat_input("Ask about your budget..."):
            st.session_state.chat_messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)
            
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    response = st.session_state.ai_agent.chat(prompt)
                st.markdown(response)
            
            st.session_state.chat_messages.append({"role": "assistant", "content": response})
        
        col1, col2 = st.columns([1, 5])
        with col1:
            if st.button("Clear Chat", key="clear_chat"):
                st.session_state.chat_messages = []
                st.session_state.ai_agent.clear_history()
                st.rerun()
