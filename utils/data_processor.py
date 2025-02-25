import pandas as pd
import numpy as np
from typing import Dict, List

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
