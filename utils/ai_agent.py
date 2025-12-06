import os
import json
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Tuple
from openai import OpenAI

AI_INTEGRATIONS_OPENAI_API_KEY = os.environ.get("AI_INTEGRATIONS_OPENAI_API_KEY")
AI_INTEGRATIONS_OPENAI_BASE_URL = os.environ.get("AI_INTEGRATIONS_OPENAI_BASE_URL")

openai_client = OpenAI(
    api_key=AI_INTEGRATIONS_OPENAI_API_KEY,
    base_url=AI_INTEGRATIONS_OPENAI_BASE_URL
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_spending_summary",
            "description": "Get spending summary for a specific category or all categories. Use this when user asks about how much they've spent.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category_name": {
                        "type": "string",
                        "description": "Name of the category to check (e.g., 'Groceries', 'Dining Out', 'Gas'). Leave empty for all categories."
                    },
                    "time_period": {
                        "type": "string",
                        "enum": ["this_month", "last_month", "this_year"],
                        "description": "The time period to check spending for"
                    }
                },
                "required": ["time_period"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_transaction",
            "description": "Add a new transaction to YNAB. Use this when user wants to record a purchase or expense.",
            "parameters": {
                "type": "object",
                "properties": {
                    "amount": {
                        "type": "number",
                        "description": "The transaction amount in dollars (positive number for expenses)"
                    },
                    "payee_name": {
                        "type": "string",
                        "description": "Name of the store, restaurant, or vendor"
                    },
                    "category_name": {
                        "type": "string",
                        "description": "Name of the budget category (e.g., 'Groceries', 'Dining Out')"
                    },
                    "memo": {
                        "type": "string",
                        "description": "Optional note about the transaction"
                    },
                    "transaction_date": {
                        "type": "string",
                        "description": "Date in YYYY-MM-DD format. Defaults to today if not specified."
                    },
                    "is_inflow": {
                        "type": "boolean",
                        "description": "Set to true for income/refunds (money coming in), false for expenses (default)"
                    }
                },
                "required": ["amount", "payee_name", "category_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "move_budget_money",
            "description": "Move budgeted money from one category to another. Use when user wants to reallocate funds between categories.",
            "parameters": {
                "type": "object",
                "properties": {
                    "from_category": {
                        "type": "string",
                        "description": "Name of the category to move money from"
                    },
                    "to_category": {
                        "type": "string",
                        "description": "Name of the category to move money to"
                    },
                    "amount": {
                        "type": "number",
                        "description": "Amount in dollars to move"
                    }
                },
                "required": ["from_category", "to_category", "amount"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_budget_overview",
            "description": "Get an overview of the current budget status including available to budget, categories, and spending.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "suggest_paycheck_allocation",
            "description": "Suggest how to allocate a paycheck based on spending patterns and budget goals.",
            "parameters": {
                "type": "object",
                "properties": {
                    "paycheck_amount": {
                        "type": "number",
                        "description": "The paycheck amount to allocate in dollars"
                    }
                },
                "required": ["paycheck_amount"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_spending_alerts",
            "description": "Check for any categories that are overspent or at risk of overspending based on current pace.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    }
]

SYSTEM_PROMPT = """You are a helpful financial assistant integrated with YNAB (You Need A Budget). 
You help users manage their budget by:
1. Answering questions about their spending
2. Adding transactions 
3. Moving money between budget categories
4. Providing budget overviews
5. Suggesting how to allocate paychecks based on their spending patterns
6. Alerting them about potential overspending

Be friendly, concise, and helpful. When discussing money, always format amounts as currency (e.g., $50.00).
If a user's request is unclear, ask clarifying questions.
When adding transactions, confirm the details before proceeding.
When moving money, explain the impact on both categories."""


class BudgetAIAgent:
    def __init__(self, ynab_client, budget_id: str):
        self.ynab_client = ynab_client
        self.budget_id = budget_id
        self.conversation_history = []
        self._categories_cache = None
        self._accounts_cache = None
    
    def _get_categories(self) -> List[Dict]:
        if self._categories_cache is None:
            self._categories_cache = self.ynab_client.get_categories(self.budget_id)
        return self._categories_cache
    
    def _get_accounts(self) -> List[Dict]:
        if self._accounts_cache is None:
            self._accounts_cache = self.ynab_client.get_accounts(self.budget_id)
        return self._accounts_cache
    
    def _find_category(self, category_name: str) -> Optional[Dict]:
        categories = self._get_categories()
        category_name_lower = category_name.lower().strip()
        
        exact_matches = []
        partial_matches = []
        
        for group in categories:
            if group['name'].startswith('Internal') or group['name'] == 'Hidden Categories':
                continue
                
            for cat in group.get('categories', []):
                cat_name_lower = cat['name'].lower()
                cat_info = {
                    'id': cat['id'],
                    'name': cat['name'],
                    'group_name': group['name'],
                    'budgeted': cat.get('budgeted', 0),
                    'activity': cat.get('activity', 0),
                    'balance': cat.get('balance', 0)
                }
                
                if cat_name_lower == category_name_lower:
                    exact_matches.append(cat_info)
                elif category_name_lower in cat_name_lower or cat_name_lower in category_name_lower:
                    partial_matches.append(cat_info)
        
        if exact_matches:
            return exact_matches[0]
        if partial_matches:
            return partial_matches[0]
        return None
    
    def _get_all_category_names(self) -> List[str]:
        categories = self._get_categories()
        names = []
        for group in categories:
            if group['name'].startswith('Internal') or group['name'] == 'Hidden Categories':
                continue
            for cat in group.get('categories', []):
                names.append(cat['name'])
        return names
    
    def _find_default_account(self) -> Optional[Dict]:
        accounts = self._get_accounts()
        for acc in accounts:
            if not acc.get('closed') and acc.get('on_budget', False):
                if acc.get('type') in ['checking', 'cash']:
                    return acc
        for acc in accounts:
            if not acc.get('closed') and acc.get('on_budget', False):
                return acc
        return None
    
    def _get_spending_summary(self, category_name: Optional[str] = None, time_period: str = "this_month") -> str:
        today = date.today()
        
        if time_period == "this_month":
            since_date = today.replace(day=1).isoformat()
            period_label = "this month"
        elif time_period == "last_month":
            first_of_this_month = today.replace(day=1)
            last_month = (first_of_this_month - timedelta(days=1)).replace(day=1)
            since_date = last_month.isoformat()
            period_label = "last month"
        else:
            since_date = today.replace(month=1, day=1).isoformat()
            period_label = "this year"
        
        if category_name:
            category = self._find_category(category_name)
            if not category:
                return f"I couldn't find a category matching '{category_name}'. Please check the category name and try again."
            
            transactions = self.ynab_client.get_transactions(
                self.budget_id, 
                since_date=since_date,
                category_id=category['id']
            )
            
            total_spent = sum(abs(t.get('amount', 0)) for t in transactions if t.get('amount', 0) < 0)
            total_spent_dollars = total_spent / 1000
            budgeted = category['budgeted'] / 1000
            
            return f"For {category['name']} {period_label}:\n- Spent: ${total_spent_dollars:,.2f}\n- Budgeted: ${budgeted:,.2f}\n- Transactions: {len(transactions)}"
        else:
            categories = self._get_categories()
            spending_by_group = {}
            
            for group in categories:
                group_name = group['name']
                if group_name.startswith('Internal') or group_name == 'Hidden Categories':
                    continue
                    
                group_total = 0
                for cat in group.get('categories', []):
                    activity = abs(cat.get('activity', 0))
                    group_total += activity
                
                if group_total > 0:
                    spending_by_group[group_name] = group_total / 1000
            
            summary_lines = [f"Spending summary for {period_label}:"]
            for group_name, amount in sorted(spending_by_group.items(), key=lambda x: -x[1]):
                summary_lines.append(f"- {group_name}: ${amount:,.2f}")
            
            return "\n".join(summary_lines) if len(summary_lines) > 1 else "No spending recorded for this period."
    
    def _add_transaction(self, amount: float, payee_name: str, category_name: str, 
                         memo: Optional[str] = None, transaction_date: Optional[str] = None,
                         is_inflow: bool = False) -> str:
        category = self._find_category(category_name)
        if not category:
            available_categories = self._get_all_category_names()
            suggestions = [c for c in available_categories if category_name.lower() in c.lower()][:5]
            msg = f"I couldn't find a category matching '{category_name}'."
            if suggestions:
                msg += f" Did you mean one of these? {', '.join(suggestions)}"
            return msg
        
        account = self._find_default_account()
        if not account:
            return "I couldn't find an active on-budget account to add the transaction to."
        
        if transaction_date is None:
            transaction_date = date.today().isoformat()
        
        if is_inflow:
            amount_milliunits = int(abs(amount) * 1000)
            tx_type = "inflow"
        else:
            amount_milliunits = int(-abs(amount) * 1000)
            tx_type = "expense"
        
        result = self.ynab_client.create_transaction(
            budget_id=self.budget_id,
            account_id=account['id'],
            date=transaction_date,
            amount=amount_milliunits,
            payee_name=payee_name,
            category_id=category['id'],
            memo=memo
        )
        
        if result:
            self._categories_cache = None
            return f"Transaction added successfully!\n- Type: {tx_type.capitalize()}\n- Amount: ${abs(amount):,.2f}\n- Payee: {payee_name}\n- Category: {category['name']}\n- Account: {account['name']}\n- Date: {transaction_date}"
        else:
            return "Failed to add the transaction. Please try again."
    
    def _move_budget_money(self, from_category: str, to_category: str, amount: float) -> str:
        from_cat = self._find_category(from_category)
        to_cat = self._find_category(to_category)
        
        if not from_cat:
            return f"I couldn't find a category matching '{from_category}'."
        if not to_cat:
            return f"I couldn't find a category matching '{to_category}'."
        
        today = date.today()
        month = today.replace(day=1).isoformat()
        
        amount_milliunits = int(amount * 1000)
        
        from_cat_current = self.ynab_client.get_category_by_month(
            self.budget_id, month, from_cat['id']
        )
        to_cat_current = self.ynab_client.get_category_by_month(
            self.budget_id, month, to_cat['id']
        )
        
        if not from_cat_current or not to_cat_current:
            return "Failed to get current category information."
        
        new_from_budgeted = from_cat_current.get('budgeted', 0) - amount_milliunits
        new_to_budgeted = to_cat_current.get('budgeted', 0) + amount_milliunits
        
        result1 = self.ynab_client.update_category_budget(
            self.budget_id, month, from_cat['id'], new_from_budgeted
        )
        result2 = self.ynab_client.update_category_budget(
            self.budget_id, month, to_cat['id'], new_to_budgeted
        )
        
        if result1 and result2:
            self._categories_cache = None
            return f"Successfully moved ${amount:,.2f} from {from_cat['name']} to {to_cat['name']}.\n- {from_cat['name']} new budget: ${new_from_budgeted/1000:,.2f}\n- {to_cat['name']} new budget: ${new_to_budgeted/1000:,.2f}"
        else:
            return "Failed to move budget money. Please try again."
    
    def _get_budget_overview(self) -> str:
        categories = self._get_categories()
        month_data = self.ynab_client.get_month_detail(
            self.budget_id, 
            date.today().replace(day=1).isoformat()
        )
        
        to_be_budgeted = month_data.get('to_be_budgeted', 0) / 1000 if month_data else 0
        
        overview_lines = [f"Budget Overview for {date.today().strftime('%B %Y')}:"]
        overview_lines.append(f"- Available to Budget: ${to_be_budgeted:,.2f}")
        overview_lines.append("")
        
        for group in categories:
            group_name = group['name']
            if group_name.startswith('Internal') or group_name == 'Hidden Categories':
                continue
            
            group_budgeted = 0
            group_spent = 0
            group_available = 0
            
            for cat in group.get('categories', []):
                group_budgeted += cat.get('budgeted', 0)
                group_spent += abs(cat.get('activity', 0))
                group_available += cat.get('balance', 0)
            
            if group_budgeted > 0 or group_spent > 0:
                overview_lines.append(f"{group_name}:")
                overview_lines.append(f"  Budgeted: ${group_budgeted/1000:,.2f} | Spent: ${group_spent/1000:,.2f} | Available: ${group_available/1000:,.2f}")
        
        return "\n".join(overview_lines)
    
    def _suggest_paycheck_allocation(self, paycheck_amount: float) -> str:
        categories = self._get_categories()
        month = date.today().replace(day=1).isoformat()
        month_data = self.ynab_client.get_month_detail(self.budget_id, month)
        
        underfunded_categories = []
        
        for group in categories:
            group_name = group['name']
            if group_name.startswith('Internal') or group_name == 'Hidden Categories':
                continue
            
            for cat in group.get('categories', []):
                balance = cat.get('balance', 0)
                goal_target = cat.get('goal_target', 0)
                
                if balance < 0:
                    underfunded_categories.append({
                        'name': cat['name'],
                        'group': group_name,
                        'needed': abs(balance) / 1000,
                        'priority': 'high'
                    })
                elif goal_target > 0 and balance < goal_target:
                    needed = (goal_target - balance) / 1000
                    underfunded_categories.append({
                        'name': cat['name'],
                        'group': group_name,
                        'needed': needed,
                        'priority': 'medium'
                    })
        
        underfunded_categories.sort(key=lambda x: (0 if x['priority'] == 'high' else 1, -x['needed']))
        
        allocation_lines = [f"Suggested allocation for ${paycheck_amount:,.2f} paycheck:"]
        remaining = paycheck_amount
        allocations = []
        
        high_priority = [c for c in underfunded_categories if c['priority'] == 'high']
        for cat in high_priority:
            if remaining <= 0:
                break
            allocation = min(cat['needed'], remaining)
            allocations.append(f"- {cat['name']}: ${allocation:,.2f} (cover overspending)")
            remaining -= allocation
        
        medium_priority = [c for c in underfunded_categories if c['priority'] == 'medium']
        for cat in medium_priority[:5]:
            if remaining <= 0:
                break
            allocation = min(cat['needed'], remaining * 0.3)
            if allocation > 10:
                allocations.append(f"- {cat['name']}: ${allocation:,.2f} (towards goal)")
                remaining -= allocation
        
        if remaining > 0:
            allocations.append(f"- Remaining unallocated: ${remaining:,.2f}")
        
        return "\n".join(allocation_lines + allocations) if allocations else "Your budget looks healthy! Consider putting extra funds into savings or emergency fund."
    
    def _check_spending_alerts(self) -> str:
        categories = self._get_categories()
        today = date.today()
        days_in_month = (today.replace(month=today.month % 12 + 1, day=1) - timedelta(days=1)).day
        day_of_month = today.day
        
        alerts = []
        
        for group in categories:
            group_name = group['name']
            if group_name.startswith('Internal') or group_name == 'Hidden Categories':
                continue
            
            for cat in group.get('categories', []):
                budgeted = cat.get('budgeted', 0) / 1000
                spent = abs(cat.get('activity', 0)) / 1000
                balance = cat.get('balance', 0) / 1000
                
                if budgeted <= 0:
                    continue
                
                if balance < 0:
                    alerts.append({
                        'category': cat['name'],
                        'status': 'overspent',
                        'message': f"{cat['name']}: OVERSPENT by ${abs(balance):,.2f}"
                    })
                elif budgeted > 0:
                    expected_spent = (day_of_month / days_in_month) * budgeted
                    if spent > expected_spent * 1.2:
                        projected_total = (spent / day_of_month) * days_in_month
                        projected_overspend = projected_total - budgeted
                        if projected_overspend > 0:
                            alerts.append({
                                'category': cat['name'],
                                'status': 'at_risk',
                                'message': f"{cat['name']}: On pace to overspend by ${projected_overspend:,.2f}"
                            })
        
        if not alerts:
            return "All categories are looking good! No spending alerts at this time."
        
        alert_lines = ["Spending Alerts:"]
        overspent = [a for a in alerts if a['status'] == 'overspent']
        at_risk = [a for a in alerts if a['status'] == 'at_risk']
        
        if overspent:
            alert_lines.append("\nOverspent Categories:")
            for a in overspent:
                alert_lines.append(f"- {a['message']}")
        
        if at_risk:
            alert_lines.append("\nAt Risk Categories:")
            for a in at_risk:
                alert_lines.append(f"- {a['message']}")
        
        return "\n".join(alert_lines)
    
    def _execute_function(self, function_name: str, arguments: Dict) -> str:
        if function_name == "get_spending_summary":
            return self._get_spending_summary(
                category_name=arguments.get("category_name"),
                time_period=arguments.get("time_period", "this_month")
            )
        elif function_name == "add_transaction":
            return self._add_transaction(
                amount=arguments["amount"],
                payee_name=arguments["payee_name"],
                category_name=arguments["category_name"],
                memo=arguments.get("memo"),
                transaction_date=arguments.get("transaction_date"),
                is_inflow=arguments.get("is_inflow", False)
            )
        elif function_name == "move_budget_money":
            return self._move_budget_money(
                from_category=arguments["from_category"],
                to_category=arguments["to_category"],
                amount=arguments["amount"]
            )
        elif function_name == "get_budget_overview":
            return self._get_budget_overview()
        elif function_name == "suggest_paycheck_allocation":
            return self._suggest_paycheck_allocation(
                paycheck_amount=arguments["paycheck_amount"]
            )
        elif function_name == "check_spending_alerts":
            return self._check_spending_alerts()
        else:
            return f"Unknown function: {function_name}"
    
    def chat(self, user_message: str) -> str:
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })
        
        messages = [{"role": "system", "content": SYSTEM_PROMPT}] + self.conversation_history
        
        try:
            response = openai_client.chat.completions.create(
                model="gpt-4o-mini",
                messages=messages,
                tools=TOOLS,
                tool_choice="auto",
                max_tokens=1024
            )
            
            assistant_message = response.choices[0].message
            
            if assistant_message.tool_calls:
                tool_results = []
                for tool_call in assistant_message.tool_calls:
                    function_name = tool_call.function.name
                    arguments = json.loads(tool_call.function.arguments)
                    result = self._execute_function(function_name, arguments)
                    tool_results.append({
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "content": result
                    })
                
                self.conversation_history.append({
                    "role": "assistant",
                    "content": assistant_message.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments
                            }
                        } for tc in assistant_message.tool_calls
                    ]
                })
                
                for tr in tool_results:
                    self.conversation_history.append(tr)
                
                follow_up = openai_client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[{"role": "system", "content": SYSTEM_PROMPT}] + self.conversation_history,
                    max_tokens=1024
                )
                
                final_response = follow_up.choices[0].message.content
                self.conversation_history.append({
                    "role": "assistant",
                    "content": final_response
                })
                
                return final_response
            else:
                response_text = assistant_message.content
                self.conversation_history.append({
                    "role": "assistant",
                    "content": response_text
                })
                return response_text
                
        except Exception as e:
            error_msg = f"I encountered an error: {str(e)}"
            return error_msg
    
    def clear_history(self):
        self.conversation_history = []
        self._categories_cache = None
        self._accounts_cache = None
