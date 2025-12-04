import pandas as pd
import numpy as np
from typing import Dict, List
from datetime import datetime, date

class DataProcessor:
    @staticmethod
    def calculate_risk_score(current: float, target: float, days_remaining: int) -> float:
        """Calculate risk score based on progress and time remaining."""
        if target == 0:
            return 0
        
        progress = current / target
        time_factor = max(0, min(1, days_remaining / 30))  # Normalize to monthly goals
        
        risk_score = (1 - progress) * (1 - time_factor)
        return risk_score

    @staticmethod
    def process_categories(categories: List[Dict]) -> pd.DataFrame:
        """Process category data into a DataFrame with risk scores."""
        processed_data = []
        
        for group in categories:
            for category in group['categories']:
                if category.get('goal_type'):
                    current = category.get('balance', 0)
                    target = category.get('goal_target', 0)
                    days_remaining = category.get('goal_days_remaining', 30)
                    
                    risk_score = DataProcessor.calculate_risk_score(
                        current, target, days_remaining
                    )
                    
                    processed_data.append({
                        'category_name': category['name'],
                        'group_name': group['name'],
                        'current_amount': current,
                        'target_amount': target,
                        'days_remaining': days_remaining,
                        'risk_score': risk_score,
                        'progress': (current / target) if target > 0 else 1
                    })
        
        return pd.DataFrame(processed_data)

    @staticmethod
    def get_risk_color(risk_score: float) -> str:
        """Convert risk score to color code."""
        if risk_score < 0.3:
            return '#2ecc71'  # Green
        elif risk_score < 0.7:
            return '#f1c40f'  # Yellow
        else:
            return '#e74c3c'  # Red

    @staticmethod
    def process_transactions(transactions: List[Dict]) -> pd.DataFrame:
        """Process transaction data into a DataFrame."""
        if not transactions:
            return pd.DataFrame()
        
        processed = []
        for t in transactions:
            amount = t.get('amount', 0) / 1000  # Convert from milliunits
            processed.append({
                'date': t.get('date'),
                'payee_name': t.get('payee_name', 'Unknown'),
                'category_name': t.get('category_name', 'Uncategorized'),
                'category_id': t.get('category_id'),
                'amount': amount,
                'memo': t.get('memo', ''),
                'cleared': t.get('cleared'),
                'approved': t.get('approved')
            })
        
        df = pd.DataFrame(processed)
        if not df.empty:
            df['date'] = pd.to_datetime(df['date'])
        return df

    @staticmethod
    def calculate_spending_pace(spent: float, budgeted: float, day_of_month: int, days_in_month: int) -> Dict:
        """Calculate if spending is on pace for the month."""
        days_remaining = days_in_month - day_of_month
        
        if budgeted <= 0:
            return {
                'pace_status': 'no_budget',
                'daily_target': 0,
                'daily_actual': 0,
                'projected_spending': 0,
                'projected_overspend': 0,
                'days_remaining': days_remaining,
                'budget_remaining': 0
            }
        
        days_elapsed = max(day_of_month, 1)
        days_remaining = days_in_month - day_of_month
        
        daily_target = budgeted / days_in_month
        daily_actual = abs(spent) / days_elapsed
        
        projected_spending = abs(spent) + (daily_actual * days_remaining)
        projected_overspend = max(0, projected_spending - budgeted)
        
        if daily_actual <= daily_target * 0.9:
            pace_status = 'under_pace'
        elif daily_actual <= daily_target * 1.1:
            pace_status = 'on_pace'
        else:
            pace_status = 'over_pace'
        
        return {
            'pace_status': pace_status,
            'daily_target': daily_target,
            'daily_actual': daily_actual,
            'projected_spending': projected_spending,
            'projected_overspend': projected_overspend,
            'days_remaining': days_remaining,
            'budget_remaining': budgeted - abs(spent)
        }

    @staticmethod
    def get_top_payees(df: pd.DataFrame, limit: int = 10) -> pd.DataFrame:
        """Get top payees by spending amount."""
        if df.empty:
            return pd.DataFrame()
        
        payee_totals = df.groupby('payee_name').agg({
            'amount': ['sum', 'count']
        }).reset_index()
        payee_totals.columns = ['payee_name', 'total_spent', 'transaction_count']
        payee_totals['total_spent'] = payee_totals['total_spent'].abs()
        payee_totals = payee_totals.sort_values('total_spent', ascending=False)
        
        return payee_totals.head(limit)

    @staticmethod
    def calculate_net_worth(accounts: List[Dict]) -> Dict:
        """Calculate net worth from account balances."""
        assets = 0
        liabilities = 0
        
        liability_types = [
            'creditCard', 'lineOfCredit', 'otherLiability',
            'mortgage', 'autoLoan', 'studentLoan', 'personalLoan',
            'medicalDebt', 'otherDebt'
        ]
        
        for account in accounts:
            if account.get('closed'):
                continue
            
            balance = account.get('balance', 0) / 1000
            account_type = account.get('type', '')
            
            if account_type in liability_types:
                liabilities += abs(balance)
            else:
                assets += balance
        
        return {
            'assets': assets,
            'liabilities': liabilities,
            'net_worth': assets - liabilities
        }

    @staticmethod
    def find_dining_category(categories: List[Dict]) -> Dict:
        """Find the dining/restaurants category from category groups."""
        dining_keywords = ['dining', 'restaurant', 'eating out', 'food', 'takeout']
        
        for group in categories:
            for cat in group.get('categories', []):
                cat_name = cat.get('name', '').lower()
                if any(keyword in cat_name for keyword in dining_keywords):
                    return {
                        'id': cat.get('id'),
                        'name': cat.get('name'),
                        'budgeted': cat.get('budgeted', 0) / 1000,
                        'activity': cat.get('activity', 0) / 1000,
                        'balance': cat.get('balance', 0) / 1000,
                        'group_name': group.get('name')
                    }
        
        return None
