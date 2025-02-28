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
