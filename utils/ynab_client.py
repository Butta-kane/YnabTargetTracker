import os
import requests
from typing import Dict, List

class YNABClient:
    def __init__(self):
        self.api_key = os.getenv("YNAB_API_KEY", "")
        self.base_url = "https://api.ynab.com/v1"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    def get_budgets(self) -> List[Dict]:
        """Fetch all budgets from YNAB."""
        try:
            response = requests.get(f"{self.base_url}/budgets", headers=self.headers)
            response.raise_for_status()
            return response.json()["data"]["budgets"]
        except requests.exceptions.RequestException as e:
            print(f"Error fetching budgets: {e}")
            return []

    def get_categories(self, budget_id: str) -> List[Dict]:
        """Fetch all categories for a specific budget."""
        try:
            response = requests.get(
                f"{self.base_url}/budgets/{budget_id}/categories",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()["data"]["category_groups"]
        except requests.exceptions.RequestException as e:
            print(f"Error fetching categories: {e}")
            return []

    def get_category_details(self, budget_id: str, category_id: str) -> Dict:
        """Fetch details for a specific category."""
        try:
            response = requests.get(
                f"{self.base_url}/budgets/{budget_id}/categories/{category_id}",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()["data"]["category"]
        except requests.exceptions.RequestException as e:
            print(f"Error fetching category details: {e}")
            return {}

    def get_transactions(self, budget_id: str, since_date: str = None, category_id: str = None) -> List[Dict]:
        """Fetch transactions for a budget, optionally filtered by date and category."""
        try:
            url = f"{self.base_url}/budgets/{budget_id}/transactions"
            params = {}
            if since_date:
                params['since_date'] = since_date
            response = requests.get(url, headers=self.headers, params=params)
            response.raise_for_status()
            transactions = response.json()["data"]["transactions"]
            if category_id:
                transactions = [t for t in transactions if t.get('category_id') == category_id]
            return transactions
        except requests.exceptions.RequestException as e:
            print(f"Error fetching transactions: {e}")
            return []

    def get_accounts(self, budget_id: str) -> List[Dict]:
        """Fetch all accounts for a budget."""
        try:
            response = requests.get(
                f"{self.base_url}/budgets/{budget_id}/accounts",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()["data"]["accounts"]
        except requests.exceptions.RequestException as e:
            print(f"Error fetching accounts: {e}")
            return []

    def get_months(self, budget_id: str) -> List[Dict]:
        """Fetch budget months for historical analysis."""
        try:
            response = requests.get(
                f"{self.base_url}/budgets/{budget_id}/months",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()["data"]["months"]
        except requests.exceptions.RequestException as e:
            print(f"Error fetching months: {e}")
            return []

    def get_month_detail(self, budget_id: str, month: str) -> Dict:
        """Fetch detailed data for a specific month."""
        try:
            response = requests.get(
                f"{self.base_url}/budgets/{budget_id}/months/{month}",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()["data"]["month"]
        except requests.exceptions.RequestException as e:
            print(f"Error fetching month detail: {e}")
            return {}
