import pandas as pd
import numpy as np
from typing import Dict, List
from datetime import datetime, date

class DataProcessor:
    @staticmethod
    def calculate_risk_score(current: float, target: float, days_remaining: int, goal_duration: int = 30) -> float:
        """
        Calculate risk score based on progress vs expected progress and time urgency.
        
        The improved formula considers:
        1. Progress gap: How far behind expected progress are we?
        2. Time urgency: Exponential increase in risk as deadline approaches
        3. Critical threshold: Extra weight for imminent deadlines (< 7 days)
        
        Returns a score from 0 to 1, where:
        - 0.0 - 0.3: Low risk (on track)
        - 0.3 - 0.6: Medium risk (slightly behind)
        - 0.6 - 0.8: High risk (significantly behind)
        - 0.8 - 1.0: Critical risk (severely behind with imminent deadline)
        """
        if target == 0:
            return 0
        
        progress = min(1.0, current / target)
        
        if progress >= 1.0:
            return 0
        
        time_elapsed_ratio = max(0, 1 - (days_remaining / goal_duration))
        expected_progress = time_elapsed_ratio
        
        progress_gap = max(0, expected_progress - progress)
        
        if days_remaining <= 0:
            urgency_multiplier = 2.0
        elif days_remaining <= 3:
            urgency_multiplier = 1.8
        elif days_remaining <= 7:
            urgency_multiplier = 1.5
        elif days_remaining <= 14:
            urgency_multiplier = 1.2
        else:
            urgency_multiplier = 1.0
        
        base_risk = (1 - progress) * 0.4
        gap_risk = progress_gap * 0.6
        
        risk_score = (base_risk + gap_risk) * urgency_multiplier
        
        return min(1.0, max(0, risk_score))

    @staticmethod
    def process_categories(categories: List[Dict]) -> pd.DataFrame:
        """Process category data into a DataFrame with risk scores."""
        processed_data = []
        today = date.today()
        current_day = today.day
        
        for group in categories:
            for category in group['categories']:
                if category.get('goal_type'):
                    goal_percentage = category.get('goal_percentage_complete', 0) or 0
                    target = category.get('goal_target', 0)
                    
                    goal_day = category.get('goal_day')
                    if goal_day:
                        if current_day <= goal_day:
                            days_remaining = goal_day - current_day
                        else:
                            days_remaining = 0
                        goal_duration = goal_day
                    else:
                        days_remaining = 30 - current_day
                        goal_duration = 30
                    
                    progress = goal_percentage / 100.0 if goal_percentage else 0
                    
                    risk_score = DataProcessor.calculate_risk_score(
                        progress * target, target, days_remaining, goal_duration
                    )
                    
                    processed_data.append({
                        'category_name': category['name'],
                        'group_name': group['name'],
                        'goal_percentage': goal_percentage,
                        'target_amount': target,
                        'days_remaining': days_remaining,
                        'risk_score': risk_score,
                        'risk_level': DataProcessor.get_risk_level(risk_score),
                        'progress': progress
                    })
        
        return pd.DataFrame(processed_data)

    @staticmethod
    def get_risk_color(risk_score: float) -> str:
        """Convert risk score to color code."""
        if risk_score < 0.3:
            return '#2ecc71'  # Green - Low risk
        elif risk_score < 0.6:
            return '#f1c40f'  # Yellow - Medium risk
        elif risk_score < 0.8:
            return '#e74c3c'  # Red - High risk
        else:
            return '#8b0000'  # Dark Red - Critical risk
    
    @staticmethod
    def get_risk_level(risk_score: float) -> str:
        """Get risk level label from score."""
        if risk_score < 0.3:
            return 'Low'
        elif risk_score < 0.6:
            return 'Medium'
        elif risk_score < 0.8:
            return 'High'
        else:
            return 'Critical'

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
