import os
import pandas as pd
import numpy as np
import pickle
from sklearn.cluster import KMeans, DBSCAN, AgglomerativeClustering

def run_segmentation(processed_dir="data/processed", models_dir="backend/models"):
    os.makedirs(models_dir, exist_ok=True)
    
    cleaned_customers_path = os.path.join(processed_dir, "cleaned_customers.csv")
    processed_features_path = os.path.join(processed_dir, "processed_features.csv")
    
    if not os.path.exists(cleaned_customers_path) or not os.path.exists(processed_features_path):
        raise FileNotFoundError("Processed files not found. Run the data pipeline first.")
        
    print("Loading datasets...")
    cleaned_customers = pd.read_csv(cleaned_customers_path)
    processed_features = pd.read_csv(processed_features_path)
    
    # 1. RFM Assignment (Rule-Based Segmenting)
    print("Calculating RFM Scores...")
    df_rfm = cleaned_customers.copy()
    
    # Recency: lower is better, so bins with lower values get higher scores
    # Frequency: higher is better
    # Monetary (TotalAmount): higher is better
    df_rfm["R_Score"] = pd.qcut(df_rfm["Recency"], 5, labels=[5, 4, 3, 2, 1]).astype(int)
    df_rfm["F_Score"] = pd.qcut(df_rfm["Frequency"].rank(method='first'), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    df_rfm["M_Score"] = pd.qcut(df_rfm["TotalAmount"], 5, labels=[1, 2, 3, 4, 5]).astype(int)
    
    def assign_segment(row):
        r = row["R_Score"]
        f = row["F_Score"]
        m = row["M_Score"]
        
        # VIP Customers: Top tier in all metrics
        if r >= 4 and f >= 4 and m >= 4:
            return "VIP Customers"
        # Lost Customers: Not active recently and very low frequency
        elif r <= 2 and f <= 2:
            return "Lost Customers"
        # At Risk Customers: Purchased frequently or spent highly in the past, but not recently
        elif r <= 2 and (f >= 3 or m >= 3):
            return "At Risk Customers"
        # New Customers: Active recently but low purchase frequency
        elif r >= 4 and f <= 2:
            return "New Customers"
        # Loyal Customers: Consistent activity and purchases
        else:
            return "Loyal Customers"
            
    print("Assigning customer segments...")
    df_rfm["Segment"] = df_rfm.apply(assign_segment, axis=1)
    
    # Check segment counts
    segment_counts = df_rfm["Segment"].value_counts()
    print("Segment distribution:")
    for seg, cnt in segment_counts.items():
        print(f"  {seg}: {cnt}")
        
    # 2. Advanced Clustering using Scikit-Learn
    # We will use the scaled RFM columns from processed_features.csv for clustering: Recency, Frequency, TotalAmount
    clustering_features = ["Recency", "Frequency", "TotalAmount"]
    X = processed_features[clustering_features]
    
    print("Training clustering models...")
    
    # K-Means
    kmeans = KMeans(n_clusters=5, random_state=42, n_init=10)
    kmeans_labels = kmeans.fit_predict(X)
    print("  K-Means completed.")
    
    # DBSCAN
    dbscan = DBSCAN(eps=0.5, min_samples=5)
    dbscan_labels = dbscan.fit_predict(X)
    print("  DBSCAN completed.")
    
    # Hierarchical Clustering (Agglomerative)
    hierarchical = AgglomerativeClustering(n_clusters=5, linkage="ward")
    hierarchical_labels = hierarchical.fit_predict(X)
    print("  Hierarchical Clustering completed.")
    
    # Add labels back to df_rfm
    df_rfm["KMeans_Cluster"] = kmeans_labels
    df_rfm["DBSCAN_Cluster"] = dbscan_labels
    df_rfm["Hierarchical_Cluster"] = hierarchical_labels
    
    # Save the models
    print("Saving models...")
    with open(os.path.join(models_dir, "kmeans_model.pkl"), "wb") as f:
        pickle.dump(kmeans, f)
    with open(os.path.join(models_dir, "dbscan_model.pkl"), "wb") as f:
        pickle.dump(dbscan, f)
    with open(os.path.join(models_dir, "hierarchical_model.pkl"), "wb") as f:
        pickle.dump(hierarchical, f)
    print(f"Models successfully saved to {models_dir}")
    
    # Save the segmented customer data
    segmented_customers_path = os.path.join(processed_dir, "segmented_customers.csv")
    df_rfm.to_csv(segmented_customers_path, index=False)
    print(f"Saved segmented customer table to {segmented_customers_path}")
    print("Customer segmentation completed successfully!")

if __name__ == "__main__":
    project_root = "c:/Users/Mr/Desktop/InsightForge AI"
    run_segmentation(
        processed_dir=os.path.join(project_root, "data", "processed"),
        models_dir=os.path.join(project_root, "backend", "models")
    )
