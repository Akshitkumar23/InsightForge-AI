import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def generate_clean_data(output_dir="data/raw", num_customers=1000, num_transactions=15000):
    os.makedirs(output_dir, exist_ok=True)
    np.random.seed(42)

    # 1. Generate Customers
    customer_ids = [f"CUST{i:05d}" for i in range(1, num_customers + 1)]
    
    # Age (18 to 80)
    ages = np.random.normal(38, 12, size=num_customers).astype(int)
    ages = np.clip(ages, 18, 80)
    
    # Engagement Score (1 to 10)
    engagement_scores = np.random.randint(1, 11, size=num_customers)
    
    # Churn base probability depends on engagement score and age
    churn_prob = 1 / (1 + np.exp(-(3 - 0.6 * engagement_scores + 0.01 * (ages - 35))))
    churn = np.random.binomial(1, churn_prob)

    customers_df = pd.DataFrame({
        "CustomerID": customer_ids,
        "Age": ages,
        "EngagementScore": engagement_scores,
        "Churn": churn
    })

    # Save customers
    customers_df.to_csv(os.path.join(output_dir, "customers.csv"), index=False)
    print(f"Generated {num_customers} clean customers.")

    # 2. Generate Transactions
    transaction_ids = [f"TX{i:08d}" for i in range(1, num_transactions + 1)]
    
    tx_customer_ids = []
    tx_dates = []
    tx_amounts = []
    tx_categories = []

    categories = ["Electronics", "Apparel", "Home & Kitchen", "Beauty & Personal Care", "Sports & Outdoors"]
    cat_prices = {"Electronics": 300, "Apparel": 50, "Home & Kitchen": 120, "Beauty & Personal Care": 35, "Sports & Outdoors": 80}

    # Generate dates up to May 31, 2026
    start_date = datetime(2024, 1, 1)

    for i in range(num_transactions):
        cust_idx = np.random.randint(0, num_customers)
        cust_id = customer_ids[cust_idx]
        is_churned = churn[cust_idx]
        
        # Churned customers have no transactions in the last 180 days
        if is_churned:
            tx_day = np.random.randint(0, 700) # earlier transactions
        else:
            tx_day = np.random.randint(0, 880) # spread transactions
            
        tx_date = start_date + timedelta(days=tx_day)
        
        cat = np.random.choice(categories)
        base_price = cat_prices[cat]
        price = np.random.normal(base_price, base_price * 0.15)
        price = max(5.0, round(price, 2))

        tx_customer_ids.append(cust_id)
        tx_dates.append(tx_date.strftime("%Y-%m-%d"))
        tx_amounts.append(price)
        tx_categories.append(cat)

    transactions_df = pd.DataFrame({
        "TransactionID": transaction_ids,
        "CustomerID": tx_customer_ids,
        "TransactionDate": tx_dates,
        "Amount": tx_amounts,
        "ProductCategory": tx_categories
    })

    # Save transactions
    transactions_df.to_csv(os.path.join(output_dir, "transactions.csv"), index=False)
    print(f"Generated {num_transactions} clean transactions.")

if __name__ == "__main__":
    generate_clean_data(output_dir="c:/Users/Mr/Desktop/InsightForge AI/data/raw")
