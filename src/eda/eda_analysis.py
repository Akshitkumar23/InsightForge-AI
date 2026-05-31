import os
import pandas as pd
import numpy as np
import json
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend to avoid GUI threads issues
import matplotlib.pyplot as plt
import seaborn as sns

def run_eda(processed_dir="data/processed", raw_dir="data/raw", plots_dir="backend/static/plots"):
    os.makedirs(plots_dir, exist_ok=True)
    
    segmented_path = os.path.join(processed_dir, "segmented_customers.csv")
    transactions_path = os.path.join(raw_dir, "transactions.csv")
    
    if not os.path.exists(segmented_path) or not os.path.exists(transactions_path):
        raise FileNotFoundError("Required datasets for EDA are missing.")
        
    print("Loading data for EDA...")
    df_customers = pd.read_csv(segmented_path)
    df_transactions = pd.read_csv(transactions_path)
    
    # 1. Heatmap of feature correlations
    print("Generating Heatmap of feature correlations...")
    numerical_cols = ["Age", "Income", "EngagementScore", "SupportTickets", "Churn", "TotalAmount", "TransactionCount", "AverageAmount", "Recency", "Frequency"]
    plt.figure(figsize=(10, 8))
    corr_matrix = df_customers[numerical_cols].corr()
    sns.heatmap(corr_matrix, annot=True, cmap="coolwarm", fmt=".2f", linewidths=0.5)
    plt.title("Customer Feature Correlation Matrix")
    plt.tight_layout()
    heatmap_path = os.path.join(plots_dir, "correlation_heatmap.png")
    plt.savefig(heatmap_path, dpi=300)
    plt.close()
    print(f"Saved correlation heatmap to {heatmap_path}")
    
    # 2. Boxplot of average spending by customer segment
    print("Generating Boxplot of average spending by customer segment...")
    plt.figure(figsize=(10, 6))
    # Order categories logically
    segment_order = ["VIP Customers", "Loyal Customers", "New Customers", "At Risk Customers", "Lost Customers"]
    # Check if all exist in df, filter order to avoid error if missing
    available_segments = [s for s in segment_order if s in df_customers["Segment"].unique()]
    
    sns.boxplot(x="Segment", y="AverageAmount", data=df_customers, order=available_segments, palette="Set2")
    plt.title("Average Transaction Spending by Customer Segment")
    plt.xlabel("Customer Segment")
    plt.ylabel("Average Spending ($)")
    plt.xticks(rotation=15)
    plt.tight_layout()
    boxplot_path = os.path.join(plots_dir, "spending_by_segment_boxplot.png")
    plt.savefig(boxplot_path, dpi=300)
    plt.close()
    print(f"Saved spending boxplot to {boxplot_path}")
    
    # 3. Histogram of customer ages
    print("Generating Histogram of customer ages...")
    plt.figure(figsize=(8, 5))
    sns.histplot(df_customers["Age"], bins=20, kde=True, color="skyblue", edgecolor="black")
    plt.title("Distribution of Customer Ages")
    plt.xlabel("Age")
    plt.ylabel("Count")
    plt.tight_layout()
    histogram_path = os.path.join(plots_dir, "age_distribution_histogram.png")
    plt.savefig(histogram_path, dpi=300)
    plt.close()
    print(f"Saved age histogram to {histogram_path}")
    
    # 4. Monthly sales trend line plot
    print("Generating Monthly sales trend line plot...")
    df_transactions["TransactionDate"] = pd.to_datetime(df_transactions["TransactionDate"])
    # Group by Year-Month
    df_transactions["YearMonth"] = df_transactions["TransactionDate"].dt.to_period("M")
    monthly_sales = df_transactions.groupby("YearMonth")["Amount"].sum().reset_index()
    monthly_sales["YearMonthStr"] = monthly_sales["YearMonth"].astype(str)
    
    plt.figure(figsize=(12, 6))
    sns.lineplot(x="YearMonthStr", y="Amount", data=monthly_sales, marker="o", color="green", linewidth=2.5)
    plt.title("Monthly Revenue Trends (Jan 2023 - May 2026)")
    plt.xlabel("Month")
    plt.ylabel("Total Revenue ($)")
    plt.xticks(rotation=45)
    plt.grid(True, linestyle="--", alpha=0.6)
    plt.tight_layout()
    trendplot_path = os.path.join(plots_dir, "monthly_sales_trend.png")
    plt.savefig(trendplot_path, dpi=300)
    plt.close()
    print(f"Saved monthly sales trend to {trendplot_path}")
    
    # 5. Save statistical summary report as JSON
    print("Creating statistical summary report...")
    summary = {}
    
    # Global stats
    summary["global"] = {
        "total_customers": int(df_customers.shape[0]),
        "total_transactions": int(df_transactions.shape[0]),
        "total_revenue": float(df_transactions["Amount"].sum()),
        "average_transaction_value": float(df_transactions["Amount"].mean()),
        "average_age": float(df_customers["Age"].mean()),
        "average_income": float(df_customers["Income"].mean()),
        "average_engagement_score": float(df_customers["EngagementScore"].mean()),
        "overall_churn_rate": float(df_customers["Churn"].mean())
    }
    
    # Segment specific stats
    summary["segments"] = {}
    for seg in df_customers["Segment"].unique():
        seg_df = df_customers[df_customers["Segment"] == seg]
        summary["segments"][seg] = {
            "customer_count": int(seg_df.shape[0]),
            "percentage_of_total": float((seg_df.shape[0] / df_customers.shape[0]) * 100),
            "average_age": float(seg_df["Age"].mean()),
            "average_income": float(seg_df["Income"].mean()),
            "average_recency": float(seg_df["Recency"].mean()),
            "average_frequency": float(seg_df["Frequency"].mean()),
            "average_monetary": float(seg_df["TotalAmount"].mean()),
            "average_spending_per_tx": float(seg_df["AverageAmount"].mean()),
            "churn_rate": float(seg_df["Churn"].mean())
        }
        
    summary_path = os.path.join(processed_dir, "eda_summary.json")
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=4)
        
    print(f"Saved statistical summary report to {summary_path}")
    print("EDA completed successfully!")

if __name__ == "__main__":
    project_root = "c:/Users/Mr/Desktop/InsightForge AI"
    run_eda(
        processed_dir=os.path.join(project_root, "data", "processed"),
        raw_dir=os.path.join(project_root, "data", "raw"),
        plots_dir=os.path.join(project_root, "backend", "static", "plots")
    )
