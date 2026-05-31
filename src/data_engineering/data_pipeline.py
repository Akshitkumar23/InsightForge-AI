import os
import pandas as pd
import numpy as np
from datetime import datetime
from sklearn.preprocessing import StandardScaler

def run_data_pipeline(raw_dir="data/raw", processed_dir="data/processed"):
    os.makedirs(processed_dir, exist_ok=True)
    
    print("Loading raw customer and transaction data...")
    customers_path = os.path.join(raw_dir, "customers.csv")
    transactions_path = os.path.join(raw_dir, "transactions.csv")
    
    if not os.path.exists(customers_path) or not os.path.exists(transactions_path):
        raise FileNotFoundError("Raw files customers.csv or transactions.csv not found in raw_dir.")
        
    customers = pd.read_csv(customers_path)
    transactions = pd.read_csv(transactions_path)
    
    # Clean and convert dates
    customers["SignUpDate"] = pd.to_datetime(customers["SignUpDate"])
    transactions["TransactionDate"] = pd.to_datetime(transactions["TransactionDate"])
    
    # Reference date is 2026-05-31
    reference_date = datetime(2026, 5, 31)
    
    print("Aggregating transactions per customer...")
    # Aggregate transaction statistics
    tx_agg = transactions.groupby("CustomerID").agg(
        TotalAmount=("Amount", "sum"),
        TransactionCount=("Amount", "count"),
        AverageAmount=("Amount", "mean"),
        LastTransactionDate=("TransactionDate", "max")
    ).reset_index()
    
    # Calculate Recency and Frequency
    tx_agg["Recency"] = (reference_date - tx_agg["LastTransactionDate"]).dt.days
    tx_agg["Frequency"] = tx_agg["TransactionCount"]
    
    # Merge with customers table
    print("Merging customers with aggregated transaction data...")
    merged_df = pd.merge(customers, tx_agg, on="CustomerID", how="left")
    
    # Handle missing values for customers with no transactions
    print("Handling missing values...")
    merged_df["TotalAmount"] = merged_df["TotalAmount"].fillna(0.0)
    merged_df["TransactionCount"] = merged_df["TransactionCount"].fillna(0).astype(int)
    merged_df["AverageAmount"] = merged_df["AverageAmount"].fillna(0.0)
    merged_df["Frequency"] = merged_df["Frequency"].fillna(0).astype(int)
    
    # For recency, if no transaction, set recency as the tenure since sign-up
    sign_up_tenure = (reference_date - merged_df["SignUpDate"]).dt.days
    merged_df["Recency"] = merged_df["Recency"].fillna(sign_up_tenure).astype(int)
    
    # We can drop LastTransactionDate
    merged_df = merged_df.drop(columns=["LastTransactionDate"])
    
    # Save the unscaled clean customers data (for EDA and RFM analysis reference)
    cleaned_customers_path = os.path.join(processed_dir, "cleaned_customers.csv")
    
    # Outlier detection and clipping using IQR
    print("Detecting and clipping outliers using IQR...")
    numerical_cols_for_outliers = ["Age", "Income", "TotalAmount", "TransactionCount", "AverageAmount", "Recency", "Frequency"]
    
    # Create a copy of merged_df to represent the clean unscaled dataset (with clipped outliers)
    cleaned_df = merged_df.copy()
    
    for col in numerical_cols_for_outliers:
        q1 = cleaned_df[col].quantile(0.25)
        q3 = cleaned_df[col].quantile(0.75)
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        # Count outliers for logs
        outliers_count = ((cleaned_df[col] < lower_bound) | (cleaned_df[col] > upper_bound)).sum()
        print(f"  Column '{col}': found {outliers_count} outliers. Clipping to [{lower_bound:.2f}, {upper_bound:.2f}]")
        
        cleaned_df[col] = cleaned_df[col].clip(lower=lower_bound, upper=upper_bound)
    
    # Save the cleaned (unscaled, un-encoded but outlier-clipped) customer table
    cleaned_df.to_csv(cleaned_customers_path, index=False)
    print(f"Saved cleaned customer table to {cleaned_customers_path}")
    
    # Process features: scale numerical features and encode categorical features
    print("Processing features: scaling and encoding...")
    processed_df = cleaned_df.copy()
    
    # Create tenure feature
    processed_df["Tenure"] = (reference_date - processed_df["SignUpDate"]).dt.days
    
    # Numerical features to scale
    numerical_features = ["Age", "Income", "EngagementScore", "SupportTickets", "Tenure", "TotalAmount", "TransactionCount", "AverageAmount", "Recency", "Frequency"]
    
    # Standardize numerical features
    scaler = StandardScaler()
    processed_df[numerical_features] = scaler.fit_transform(processed_df[numerical_features])
    
    # Encode categorical features (Gender, Location)
    # Using one-hot encoding
    categorical_features = ["Gender", "Location"]
    processed_df = pd.get_dummies(processed_df, columns=categorical_features, drop_first=False)
    
    # Drop SignUpDate
    processed_df = processed_df.drop(columns=["SignUpDate"])
    
    # Save processed features (retaining CustomerID and Churn)
    processed_features_path = os.path.join(processed_dir, "processed_features.csv")
    processed_df.to_csv(processed_features_path, index=False)
    print(f"Saved processed features to {processed_features_path}")
    print("Data engineering pipeline completed successfully!")

if __name__ == "__main__":
    project_root = "c:/Users/Mr/Desktop/InsightForge AI"
    run_data_pipeline(
        raw_dir=os.path.join(project_root, "data", "raw"),
        processed_dir=os.path.join(project_root, "data", "processed")
    )
