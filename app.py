import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, date
import json
import os

# Page config
st.set_page_config(
    page_title="Personal Finance Manager",
    page_icon="💰",
    layout="wide"
)

# Data file path
DATA_FILE = "finance_data.json"

# Initialize data
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            return json.load(f)
    return {"transactions": [], "budgets": {}}

def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)

# Load data
data = load_data()

# Sidebar
st.sidebar.title("💰 Finance Manager")
page = st.sidebar.selectbox("Select Page", ["Add Transaction", "View Expenses", "Budget Planning", "Financial Report"])

# Categories
CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Education", "Other"]
INCOME_CATEGORIES = ["Salary", "Freelance", "Investment", "Other Income"]

if page == "Add Transaction":
    st.title("Add New Transaction")
    
    col1, col2 = st.columns(2)
    
    with col1:
        transaction_type = st.selectbox("Type", ["Expense", "Income"])
        amount = st.number_input("Amount (PKR)", min_value=0.0, step=1.0)
        
    with col2:
        if transaction_type == "Expense":
            category = st.selectbox("Category", CATEGORIES)
        else:
            category = st.selectbox("Category", INCOME_CATEGORIES)
        transaction_date = st.date_input("Date", value=date.today())
    
    description = st.text_input("Description")
    
    if st.button("Add Transaction"):
        if amount > 0:
            transaction = {
                "type": transaction_type,
                "amount": amount,
                "category": category,
                "date": str(transaction_date),
                "description": description,
                "timestamp": datetime.now().isoformat()
            }
            data["transactions"].append(transaction)
            save_data(data)
            st.success(f"✅ {transaction_type} of PKR {amount:,.0f} added successfully!")
        else:
            st.error("Please enter a valid amount")

elif page == "View Expenses":
    st.title("Expense Overview")
    
    if not data["transactions"]:
        st.info("No transactions found. Add some transactions first!")
    else:
        df = pd.DataFrame(data["transactions"])
        df['date'] = pd.to_datetime(df['date'])
        df['amount'] = pd.to_numeric(df['amount'])
        
        # Filters
        col1, col2, col3 = st.columns(3)
        with col1:
            selected_type = st.selectbox("Filter by Type", ["All", "Expense", "Income"])
        with col2:
            selected_month = st.selectbox("Filter by Month", 
                ["All"] + [f"{i:02d}" for i in range(1, 13)])
        with col3:
            selected_category = st.selectbox("Filter by Category", 
                ["All"] + CATEGORIES + INCOME_CATEGORIES)
        
        # Apply filters
        filtered_df = df.copy()
        if selected_type != "All":
            filtered_df = filtered_df[filtered_df['type'] == selected_type]
        if selected_month != "All":
            filtered_df = filtered_df[filtered_df['date'].dt.month == int(selected_month)]
        if selected_category != "All":
            filtered_df = filtered_df[filtered_df['category'] == selected_category]
        
        # Summary cards
        col1, col2, col3, col4 = st.columns(4)
        
        total_income = df[df['type'] == 'Income']['amount'].sum()
        total_expense = df[df['type'] == 'Expense']['amount'].sum()
        net_balance = total_income - total_expense
        
        with col1:
            st.metric("Total Income", f"PKR {total_income:,.0f}")
        with col2:
            st.metric("Total Expenses", f"PKR {total_expense:,.0f}")
        with col3:
            st.metric("Net Balance", f"PKR {net_balance:,.0f}")
        with col4:
            st.metric("Transactions", len(filtered_df))
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            if not filtered_df.empty:
                expense_df = filtered_df[filtered_df['type'] == 'Expense']
                if not expense_df.empty:
                    category_sum = expense_df.groupby('category')['amount'].sum().reset_index()
                    fig = px.pie(category_sum, values='amount', names='category', 
                               title="Expenses by Category")
                    st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            if not filtered_df.empty:
                monthly_data = filtered_df.groupby([filtered_df['date'].dt.to_period('M'), 'type'])['amount'].sum().reset_index()
                monthly_data['date'] = monthly_data['date'].astype(str)
                fig = px.bar(monthly_data, x='date', y='amount', color='type',
                           title="Monthly Income vs Expenses")
                st.plotly_chart(fig, use_container_width=True)
        
        # Recent transactions
        st.subheader("Recent Transactions")
        recent_df = filtered_df.sort_values('timestamp', ascending=False).head(10)
        st.dataframe(recent_df[['date', 'type', 'category', 'amount', 'description']], use_container_width=True)

elif page == "Budget Planning":
    st.title("Budget Planning")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Set Monthly Budget")
        for category in CATEGORIES:
            current_budget = data["budgets"].get(category, 0)
            budget = st.number_input(f"{category} Budget (PKR)", 
                                   value=current_budget, min_value=0.0, step=100.0,
                                   key=f"budget_{category}")
            data["budgets"][category] = budget
        
        if st.button("Save Budget"):
            save_data(data)
            st.success("Budget saved successfully!")
    
    with col2:
        st.subheader("Budget vs Actual")
        if data["transactions"] and data["budgets"]:
            df = pd.DataFrame(data["transactions"])
            df['date'] = pd.to_datetime(df['date'])
            current_month = datetime.now().month
            current_year = datetime.now().year
            
            monthly_expenses = df[
                (df['type'] == 'Expense') & 
                (df['date'].dt.month == current_month) & 
                (df['date'].dt.year == current_year)
            ].groupby('category')['amount'].sum()
            
            budget_comparison = []
            for category in CATEGORIES:
                budget = data["budgets"].get(category, 0)
                spent = monthly_expenses.get(category, 0)
                remaining = budget - spent
                percentage = (spent / budget * 100) if budget > 0 else 0
                
                budget_comparison.append({
                    "Category": category,
                    "Budget": budget,
                    "Spent": spent,
                    "Remaining": remaining,
                    "Usage %": f"{percentage:.1f}%"
                })
            
            budget_df = pd.DataFrame(budget_comparison)
            st.dataframe(budget_df, use_container_width=True)
            
            # Budget usage chart
            fig = go.Figure()
            fig.add_trace(go.Bar(name='Budget', x=budget_df['Category'], y=budget_df['Budget']))
            fig.add_trace(go.Bar(name='Spent', x=budget_df['Category'], y=budget_df['Spent']))
            fig.update_layout(title="Budget vs Actual Spending", barmode='group')
            st.plotly_chart(fig, use_container_width=True)

elif page == "Financial Report":
    st.title("Financial Report")
    
    if not data["transactions"]:
        st.info("No data available for report generation.")
    else:
        df = pd.DataFrame(data["transactions"])
        df['date'] = pd.to_datetime(df['date'])
        df['amount'] = pd.to_numeric(df['amount'])
        
        # Time period selection
        col1, col2 = st.columns(2)
        with col1:
            start_date = st.date_input("From Date", value=df['date'].min().date())
        with col2:
            end_date = st.date_input("To Date", value=df['date'].max().date())
        
        # Filter data by date range
        mask = (df['date'] >= pd.to_datetime(start_date)) & (df['date'] <= pd.to_datetime(end_date))
        filtered_df = df.loc[mask]
        
        if not filtered_df.empty:
            # Summary metrics
            income_total = filtered_df[filtered_df['type'] == 'Income']['amount'].sum()
            expense_total = filtered_df[filtered_df['type'] == 'Expense']['amount'].sum()
            savings = income_total - expense_total
            savings_rate = (savings / income_total * 100) if income_total > 0 else 0
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Income", f"PKR {income_total:,.0f}")
            with col2:
                st.metric("Total Expenses", f"PKR {expense_total:,.0f}")
            with col3:
                st.metric("Savings", f"PKR {savings:,.0f}")
            with col4:
                st.metric("Savings Rate", f"{savings_rate:.1f}%")
            
            # Trend analysis
            st.subheader("Financial Trends")
            daily_balance = filtered_df.groupby(['date', 'type'])['amount'].sum().unstack(fill_value=0)
            if 'Income' not in daily_balance.columns:
                daily_balance['Income'] = 0
            if 'Expense' not in daily_balance.columns:
                daily_balance['Expense'] = 0
            
            daily_balance['Net'] = daily_balance['Income'] - daily_balance['Expense']
            daily_balance['Cumulative'] = daily_balance['Net'].cumsum()
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=daily_balance.index, y=daily_balance['Cumulative'],
                                   mode='lines', name='Cumulative Balance'))
            fig.update_layout(title="Financial Trend Over Time", xaxis_title="Date", yaxis_title="Amount (PKR)")
            st.plotly_chart(fig, use_container_width=True)
            
            # Top spending categories
            st.subheader("Top Spending Categories")
            expense_df = filtered_df[filtered_df['type'] == 'Expense']
            if not expense_df.empty:
                top_categories = expense_df.groupby('category')['amount'].sum().sort_values(ascending=False).head(5)
                fig = px.bar(x=top_categories.index, y=top_categories.values,
                           title="Top 5 Expense Categories")
                fig.update_xaxis(title="Category")
                fig.update_yaxis(title="Amount (PKR)")
                st.plotly_chart(fig, use_container_width=True)

# Footer
st.sidebar.markdown("---")
st.sidebar.markdown("💡 **Tips:**")
st.sidebar.markdown("• Add daily transactions")
st.sidebar.markdown("• Set realistic budgets")
st.sidebar.markdown("• Review reports monthly")
st.sidebar.markdown("• Track your savings rate")