# YNAB Financial Dashboard

## Overview
A comprehensive financial tracking dashboard built with Streamlit that connects to your YNAB (You Need A Budget) account. The app helps you:
- Monitor any category's spending with pace tracking and daily allowance
- View your overall financial progress and net worth
- Track budget goal progress with risk scoring

## Recent Changes (December 2024)
- Renamed "Dining Watch" to "Spending Watch" - now works for any category
- Added three-tab interface: Spending Watch, Financial Progress, Goal Tracker
- Implemented category spending tracker with daily pace calculation
- Added net worth calculation and visualization
- Added budget progress trend chart over time
- Fixed currency formatting in goal tracker charts
- Expanded liability account types for accurate net worth

## Project Architecture

### File Structure
```
├── main.py                    # Main Streamlit application with tabbed interface
├── utils/
│   ├── ynab_client.py        # YNAB API client for fetching budget data
│   └── data_processor.py     # Data processing and calculations
├── components/
│   ├── charts.py             # Plotly chart components
│   └── filters.py            # Filter UI components
```

### Key Components
- **YNAB Client**: Handles API authentication and data fetching (budgets, categories, transactions, accounts, months)
- **Data Processor**: Calculates spending pace, net worth, risk scores, and processes transaction data
- **Charts**: Various Plotly visualizations including gauges, bar charts, line charts, and timelines

## User Preferences
- Streamlit-based web application
- Port 5000 for web server
- YNAB API integration via YNAB_API_KEY environment variable

## Configuration
- YNAB API Key required: Set as `YNAB_API_KEY` in Replit Secrets
- Server runs on port 5000
