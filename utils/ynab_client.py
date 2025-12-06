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

    def get_payees(self, budget_id: str) -> List[Dict]:
        """Fetch all payees for a budget."""
        try:
            response = requests.get(
                f"{self.base_url}/budgets/{budget_id}/payees",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()["data"]["payees"]
        except requests.exceptions.RequestException as e:
            print(f"Error fetching payees: {e}")
            return []

    def create_transaction(
        self, 
        budget_id: str, 
        account_id: str, 
        date: str, 
        amount: int, 
        payee_name: str, 
        category_id: str = None, 
        memo: str = None
    ) -> Dict:
        """
        Create a new transaction in YNAB.
        
        Args:
            budget_id: The budget ID
            account_id: The account ID to add the transaction to
            date: Transaction date in ISO format (YYYY-MM-DD)
            amount: Amount in milliunits (multiply dollars by 1000, negative for outflow)
            payee_name: Name of the payee
            category_id: Optional category ID
            memo: Optional memo/note
            
        Returns:
            The created transaction data or empty dict on error
        """
        try:
            transaction_data = {
                "transaction": {
                    "account_id": account_id,
                    "date": date,
                    "amount": amount,
                    "payee_name": payee_name,
                    "cleared": "cleared"
                }
            }
            
            if category_id:
                transaction_data["transaction"]["category_id"] = category_id
            if memo:
                transaction_data["transaction"]["memo"] = memo
            
            response = requests.post(
                f"{self.base_url}/budgets/{budget_id}/transactions",
                headers=self.headers,
                json=transaction_data
            )
            response.raise_for_status()
            return response.json()["data"]["transaction"]
        except requests.exceptions.RequestException as e:
            print(f"Error creating transaction: {e}")
            return {}

    def update_category_budget(
        self, 
        budget_id: str, 
        month: str, 
        category_id: str, 
        budgeted: int
    ) -> Dict:
        """
        Update the budgeted amount for a category in a specific month.
        
        Args:
            budget_id: The budget ID
            month: The month in format YYYY-MM-DD (first day of month)
            category_id: The category ID to update
            budgeted: New budgeted amount in milliunits
            
        Returns:
            The updated category data or empty dict on error
        """
        try:
            response = requests.patch(
                f"{self.base_url}/budgets/{budget_id}/months/{month}/categories/{category_id}",
                headers=self.headers,
                json={"category": {"budgeted": budgeted}}
            )
            response.raise_for_status()
            return response.json()["data"]["category"]
        except requests.exceptions.RequestException as e:
            print(f"Error updating category budget: {e}")
            return {}

    def get_category_by_month(self, budget_id: str, month: str, category_id: str) -> Dict:
        """Fetch category details for a specific month."""
        try:
            response = requests.get(
                f"{self.base_url}/budgets/{budget_id}/months/{month}/categories/{category_id}",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()["data"]["category"]
        except requests.exceptions.RequestException as e:
            print(f"Error fetching category by month: {e}")
            return {}
