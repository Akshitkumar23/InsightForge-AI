import os
import joblib
import pandas as pd
import numpy as np
from datetime import datetime
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, mean_absolute_error, mean_squared_error

try:
    from backend.mlflow_tracker import log_training_run
except ImportError:
    try:
        from mlflow_tracker import log_training_run
    except ImportError:
        def log_training_run(*args, **kwargs):
            pass

# Define directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")
os.makedirs(MODELS_DIR, exist_ok=True)

PROCESSED_DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data", "processed")
os.makedirs(PROCESSED_DATA_DIR, exist_ok=True)

RAW_DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data", "raw")

# Globals for loaded models
_MODELS = {}

def get_current_date():
    return datetime(2026, 5, 31)

def prepare_data(raw_dir=RAW_DATA_DIR, output_dir=PROCESSED_DATA_DIR):
    """
    Perform robust data engineering: clean raw customers and transactions data,
    compute RFM features, calculate AvgOrderValue, and save a combined dataset.
    Rely only on guaranteed core columns, gracefully handle missing columns.
    """
    os.makedirs(output_dir, exist_ok=True)
    customers_path = os.path.join(raw_dir, "customers.csv")
    transactions_path = os.path.join(raw_dir, "transactions.csv")

    if not os.path.exists(customers_path) or not os.path.exists(transactions_path):
        raise FileNotFoundError("Raw customer or transaction files not found. Generate or upload data first.")

    customers_df = pd.read_csv(customers_path)
    transactions_df = pd.read_csv(transactions_path)

    # Clean and convert columns
    transactions_df['TransactionDate'] = pd.to_datetime(transactions_df['TransactionDate'])
    current_date = get_current_date()

    # Core Transaction aggregation
    rfm = transactions_df.groupby('CustomerID').agg(
        Recency=('TransactionDate', lambda x: (current_date - x.max()).days),
        Frequency=('TransactionID' if 'TransactionID' in transactions_df.columns else 'Amount', 'count'),
        Monetary=('Amount', 'sum')
    ).reset_index()

    # Calculate Average Order Value
    rfm['AvgOrderValue'] = np.where(rfm['Frequency'] > 0, rfm['Monetary'] / rfm['Frequency'], 0.0)
    rfm['AvgOrderValue'] = rfm['AvgOrderValue'].round(2)

    # Favorite Category per customer (if ProductCategory exists)
    if 'ProductCategory' in transactions_df.columns:
        fav_cat = transactions_df.groupby(['CustomerID', 'ProductCategory']).size().reset_index(name='count')
        fav_cat = fav_cat.sort_values(['CustomerID', 'count'], ascending=[True, False])
        fav_cat = fav_cat.drop_duplicates(subset=['CustomerID'], keep='first')[['CustomerID', 'ProductCategory']]
        fav_cat.rename(columns={'ProductCategory': 'FavoriteCategory'}, inplace=True)
    else:
        fav_cat = pd.DataFrame({'CustomerID': customers_df['CustomerID'], 'FavoriteCategory': 'General'})

    # Merge RFM and Favorite Category back to customers
    df = pd.merge(customers_df, rfm, on='CustomerID', how='left')
    df = pd.merge(df, fav_cat, on='CustomerID', how='left')

    # Fill NA for customers with no transactions
    if 'SignUpDate' in df.columns:
        signup_dt = pd.to_datetime(df['SignUpDate'])
        df['Recency'] = df['Recency'].fillna((current_date - signup_dt).dt.days)
    else:
        df['Recency'] = df['Recency'].fillna(365)
    df['Frequency'] = df['Frequency'].fillna(0).astype(int)
    df['Monetary'] = df['Monetary'].fillna(0.0)
    df['AvgOrderValue'] = df['AvgOrderValue'].fillna(0.0)
    df['FavoriteCategory'] = df['FavoriteCategory'].fillna('None')

    # Gracefully handle optional customer columns
    if 'Age' not in df.columns:
        df['Age'] = 35  # default median age
    if 'EngagementScore' not in df.columns:
        df['EngagementScore'] = 5  # default moderate engagement
    if 'Income' not in df.columns:
        df['Income'] = 50000.0  # default median income
    if 'SupportTickets' not in df.columns:
        df['SupportTickets'] = 0  # default
    if 'Churn' not in df.columns:
        # Heuristic Churn Label: customers who haven't purchased in the last 180 days are considered churned
        df['Churn'] = np.where(df['Recency'] > 180, 1, 0)

    # Compute target CLV for training regression models
    # CLV predicted future value matches Phase 5 formula expectations
    df['CLV'] = (df['Monetary'] * 1.2 + df['AvgOrderValue'] * df['EngagementScore'] * 1.5).round(2)

    # Save cleaned, engineered dataset
    output_path = os.path.join(output_dir, "processed_customers.csv")
    df.to_csv(output_path, index=False)
    print(f"Data engineered and saved to {output_path}")
    return df

def train_and_save_models():
    """
    Train and save ML models:
      1. KMeans for Customer Segmentation (5 segments to match Phases perfectly)
      2. RandomForestClassifier for Churn Risk
      3. RandomForestRegressor for Revenue Potential
      4. RandomForestRegressor for CLV Prediction
    """
    processed_path = os.path.join(PROCESSED_DATA_DIR, "processed_customers.csv")
    if not os.path.exists(processed_path):
        df = prepare_data()
    else:
        df = pd.read_csv(processed_path)

    # --- 1. Customer Segmentation using KMeans ---
    # Features match RFM: Recency, Frequency, Monetary
    seg_features = ['Recency', 'Frequency', 'Monetary']
    scaler_seg = StandardScaler()
    scaled_seg = scaler_seg.fit_transform(df[seg_features])

    kmeans = KMeans(n_clusters=5, random_state=42, n_init=10)
    df['Cluster'] = kmeans.fit_predict(scaled_seg)

    # Label clusters logically based on RFM features
    # Order: Recency ascending (lower is better), Frequency descending (higher is better), Monetary descending (higher is better)
    cluster_stats = df.groupby('Cluster').agg(
        R=('Recency', 'mean'),
        F=('Frequency', 'mean'),
        M=('Monetary', 'mean')
    ).reset_index()

    # Assign exact categories: VIP Customers, Loyal Customers, At Risk Customers, Lost Customers, New Customers
    cluster_mapping = {}
    
    # VIP: Low Recency, High Frequency, High Monetary
    # Lost: High Recency, Low Frequency, Low Monetary
    # At Risk: High Recency, High Frequency, High Monetary
    # New: Low Recency, Low Frequency
    # Loyal: Low/Med Recency, Med/High Frequency
    
    # Simple sort heuristic to assign them uniquely and distinctively
    sorted_by_monetary = cluster_stats.sort_values('M', ascending=False)
    vip_cluster = sorted_by_monetary.iloc[0]['Cluster']
    loyal_cluster = sorted_by_monetary.iloc[1]['Cluster']
    
    remaining = sorted_by_monetary.iloc[2:]
    sorted_by_recency = remaining.sort_values('R', ascending=False)
    lost_cluster = sorted_by_recency.iloc[0]['Cluster']
    at_risk_cluster = sorted_by_recency.iloc[1]['Cluster']
    new_cluster = sorted_by_recency.iloc[2]['Cluster']

    cluster_mapping[vip_cluster] = "VIP Customers"
    cluster_mapping[loyal_cluster] = "Loyal Customers"
    cluster_mapping[lost_cluster] = "Lost Customers"
    cluster_mapping[at_risk_cluster] = "At Risk Customers"
    cluster_mapping[new_cluster] = "New Customers"

    df['Segment'] = df['Cluster'].map(cluster_mapping)

    # Save segment details back to processed dataset
    df.to_csv(processed_path, index=False)

    # Save segmentation models to disk
    joblib.dump(scaler_seg, os.path.join(MODELS_DIR, "scaler_seg.pkl"))
    joblib.dump(kmeans, os.path.join(MODELS_DIR, "kmeans.pkl"))
    joblib.dump(cluster_mapping, os.path.join(MODELS_DIR, "cluster_mapping.pkl"))

    # Log KMeans to MLflow
    log_training_run(
        model_name="KMeans_Segmentation",
        parameters={"n_clusters": 5, "random_state": 42, "n_init": 10},
        metrics={"inertia": float(kmeans.inertia_)},
        model_object=kmeans,
        model_path=os.path.join(MODELS_DIR, "kmeans.pkl")
    )

    # --- 2. Train Churn Risk Classifier ---
    # Core Features: Recency, Frequency, Monetary, AvgOrderValue, Age, EngagementScore
    churn_features = ['Recency', 'Frequency', 'Monetary', 'AvgOrderValue', 'Age', 'EngagementScore']
    X_churn = df[churn_features]
    y_churn = df['Churn']

    scaler_churn = StandardScaler()
    X_churn_scaled = scaler_churn.fit_transform(X_churn)

    # Split for metrics
    X_train_c, X_test_c, y_train_c, y_test_c = train_test_split(
        X_churn_scaled, y_churn, test_size=0.2, random_state=42, stratify=y_churn if len(y_churn.unique()) > 1 else None
    )
    
    churn_clf = RandomForestClassifier(n_estimators=100, random_state=42)
    churn_clf.fit(X_train_c, y_train_c)
    
    # Predictions & metrics
    preds_c = churn_clf.predict(X_test_c)
    acc = float(accuracy_score(y_test_c, preds_c))
    prec = float(precision_score(y_test_c, preds_c, zero_division=0))
    rec = float(recall_score(y_test_c, preds_c, zero_division=0))

    # Retrain on full dataset for production
    churn_clf.fit(X_churn_scaled, y_churn)

    # Save to disk
    joblib.dump(scaler_churn, os.path.join(MODELS_DIR, "scaler_churn.pkl"))
    joblib.dump(churn_clf, os.path.join(MODELS_DIR, "churn_model.pkl"))

    # Log to MLflow
    log_training_run(
        model_name="RandomForest_Churn_Classifier",
        parameters={"n_estimators": 100, "random_state": 42, "test_size": 0.2},
        metrics={"accuracy": acc, "precision": prec, "recall": rec},
        model_object=churn_clf,
        model_path=os.path.join(MODELS_DIR, "churn_model.pkl")
    )

    # --- 3. Train Revenue Potential Regressor ---
    # Target: Predict future customer spending (Monetary value).
    # Features match: Age, EngagementScore, Frequency, AvgOrderValue
    rev_features = ['Age', 'EngagementScore', 'Frequency', 'AvgOrderValue']
    X_rev = df[rev_features]
    y_rev = df['Monetary']

    scaler_rev = StandardScaler()
    X_rev_scaled = scaler_rev.fit_transform(X_rev)

    # Split for metrics
    X_train_r, X_test_r, y_train_r, y_test_r = train_test_split(
        X_rev_scaled, y_rev, test_size=0.2, random_state=42
    )
    
    rev_reg = RandomForestRegressor(n_estimators=100, random_state=42)
    rev_reg.fit(X_train_r, y_train_r)

    # Predictions & metrics
    preds_r = rev_reg.predict(X_test_r)
    mae_r = float(mean_absolute_error(y_test_r, preds_r))
    rmse_r = float(np.sqrt(mean_squared_error(y_test_r, preds_r)))

    # Retrain on full dataset for production
    rev_reg.fit(X_rev_scaled, y_rev)

    # Save to disk
    joblib.dump(scaler_rev, os.path.join(MODELS_DIR, "scaler_rev.pkl"))
    joblib.dump(rev_reg, os.path.join(MODELS_DIR, "revenue_model.pkl"))

    # Log to MLflow
    log_training_run(
        model_name="RandomForest_Revenue_Regressor",
        parameters={"n_estimators": 100, "random_state": 42, "test_size": 0.2},
        metrics={"mae": mae_r, "rmse": rmse_r},
        model_object=rev_reg,
        model_path=os.path.join(MODELS_DIR, "revenue_model.pkl")
    )

    # --- 4. Train CLV Regressor ---
    # Target: Predict predicted Customer Lifetime Value.
    # Features match Phase 5 exactly: Purchase Frequency (Frequency), Average Order Value (AvgOrderValue), Customer Age (Age), Engagement Score (EngagementScore)
    clv_features = ['Frequency', 'AvgOrderValue', 'Age', 'EngagementScore']
    X_clv = df[clv_features]
    y_clv = df['CLV']

    scaler_clv = StandardScaler()
    X_clv_scaled = scaler_clv.fit_transform(X_clv)

    # Split for metrics
    X_train_v, X_test_v, y_train_v, y_test_v = train_test_split(
        X_clv_scaled, y_clv, test_size=0.2, random_state=42
    )

    clv_reg = RandomForestRegressor(n_estimators=100, random_state=42)
    clv_reg.fit(X_train_v, y_train_v)

    # Predictions & metrics
    preds_v = clv_reg.predict(X_test_v)
    mae_v = float(mean_absolute_error(y_test_v, preds_v))
    rmse_v = float(np.sqrt(mean_squared_error(y_test_v, preds_v)))

    # Retrain on full dataset for production
    clv_reg.fit(X_clv_scaled, y_clv)

    # Save to disk
    joblib.dump(scaler_clv, os.path.join(MODELS_DIR, "scaler_clv.pkl"))
    joblib.dump(clv_reg, os.path.join(MODELS_DIR, "clv_model.pkl"))

    # Log to MLflow
    log_training_run(
        model_name="RandomForest_CLV_Regressor",
        parameters={"n_estimators": 100, "random_state": 42, "test_size": 0.2},
        metrics={"mae": mae_v, "rmse": rmse_v},
        model_object=clv_reg,
        model_path=os.path.join(MODELS_DIR, "clv_model.pkl")
    )

    # Calculate validation metrics to return
    metrics = {
        "churn_feature_importances": dict(zip(churn_features, churn_clf.feature_importances_.tolist())),
        "revenue_feature_importances": dict(zip(rev_features, rev_reg.feature_importances_.tolist())),
        "clv_feature_importances": dict(zip(clv_features, clv_reg.feature_importances_.tolist())),
        "num_records_trained": len(df),
        "evaluation_metrics": {
            "churn_accuracy": acc,
            "churn_precision": prec,
            "churn_recall": rec,
            "revenue_mae": mae_r,
            "revenue_rmse": rmse_r,
            "clv_mae": mae_v,
            "clv_rmse": rmse_v
        }
    }
    joblib.dump(metrics, os.path.join(MODELS_DIR, "metrics.pkl"))
    print("All models trained, tracked via MLflow, and saved successfully.")
    
    # Reload global cache
    load_models(force_reload=True)

    return metrics

def load_models(force_reload=False):
    """
    Load saved models into a global dictionary.
    """
    global _MODELS
    if _MODELS and not force_reload:
        return _MODELS

    required_files = [
        "scaler_seg.pkl", "kmeans.pkl", "cluster_mapping.pkl",
        "scaler_churn.pkl", "churn_model.pkl",
        "scaler_rev.pkl", "revenue_model.pkl",
        "scaler_clv.pkl", "clv_model.pkl", "metrics.pkl"
    ]

    # Verify if all models are trained
    trained = True
    for f in required_files:
        if not os.path.exists(os.path.join(MODELS_DIR, f)):
            trained = False
            break

    if not trained:
        print("Models not found. Training models first...")
        train_and_save_models()

    _MODELS = {
        "scaler_seg": joblib.load(os.path.join(MODELS_DIR, "scaler_seg.pkl")),
        "kmeans": joblib.load(os.path.join(MODELS_DIR, "kmeans.pkl")),
        "cluster_mapping": joblib.load(os.path.join(MODELS_DIR, "cluster_mapping.pkl")),
        "scaler_churn": joblib.load(os.path.join(MODELS_DIR, "scaler_churn.pkl")),
        "churn_model": joblib.load(os.path.join(MODELS_DIR, "churn_model.pkl")),
        "scaler_rev": joblib.load(os.path.join(MODELS_DIR, "scaler_rev.pkl")),
        "revenue_model": joblib.load(os.path.join(MODELS_DIR, "revenue_model.pkl")),
        "scaler_clv": joblib.load(os.path.join(MODELS_DIR, "scaler_clv.pkl")),
        "clv_model": joblib.load(os.path.join(MODELS_DIR, "clv_model.pkl")),
        "metrics": joblib.load(os.path.join(MODELS_DIR, "metrics.pkl"))
    }
    return _MODELS

def get_recommendations(segment, churn_risk, favorite_category):
    """
    Generate 5 highly tailored recommendations for a customer.
    """
    recs = []
    
    # 1. Churn-risk specific recommendation
    if churn_risk > 0.6:
        recs.append("Trigger active outreach with a dedicated Customer Success agent.")
        recs.append(f"Deploy an exclusive 25% discount voucher on their favorite category: {favorite_category}.")
    elif churn_risk > 0.3:
        recs.append(f"Send a loyalty retention email featuring new arrivals in {favorite_category}.")
        recs.append("Request feedback on recent support tickets to improve engagement.")
    else:
        recs.append(f"Suggest premium products and upgrades in {favorite_category}.")
        recs.append("Enroll customer in the automated bi-weekly promotional newsletter.")

    # 2. Segment-specific recommendation
    if segment == "VIP Customers":
        recs.append("Extend invitation to the VIP Customer Club with complimentary express shipping.")
        recs.append("Recommend early access to pre-orders of high-end releases.")
    elif segment == "Loyal Customers":
        recs.append("Enroll in our point-accumulation rewards portal.")
        recs.append("Suggest writing featured reviews for bonus credits.")
    elif segment == "At Risk Customers":
        recs.append("Implement high-value win-back campaigns and re-engagement surveys.")
        recs.append("Provide direct priority customer support line access.")
    elif segment == "Lost Customers":
        recs.append("Send high-incentive reactivation offer (e.g. $20 off storewide purchase).")
        recs.append("Initiate automated direct feedback collection survey.")
    else:  # New Customers
        recs.append("Send a personalized welcome discount package (10% off their next purchase).")
        recs.append(f"Recommend trending items in the {favorite_category} category.")

    # Ensure we return exactly 5 premium and unique recommendations
    recs = list(dict.fromkeys(recs))  # Remove duplicates
    all_fallbacks = [
        "Include customer in seasonal brand loyalty surveys.",
        "Highlight cross-sell opportunities with accessory products.",
        "Suggest customer-reviews board features for products of interest.",
        "Recommend loyalty-points tracking update in customer portal."
    ]
    for fallback in all_fallbacks:
        if len(recs) >= 5:
            break
        if fallback not in recs:
            recs.append(fallback)

    return recs[:5]

def predict_customer(customer_id):
    """
    Analyze and predict all metrics (Churn, Revenue, CLV, Segment) for a single customer ID.
    """
    models = load_models()
    
    processed_path = os.path.join(PROCESSED_DATA_DIR, "processed_customers.csv")
    if not os.path.exists(processed_path):
        raise FileNotFoundError("Processed dataset does not exist. Train/prepare data first.")
    
    df = pd.read_csv(processed_path)
    cust_data = df[df['CustomerID'] == customer_id]
    
    if len(cust_data) == 0:
        return None
    
    cust_row = cust_data.iloc[0]
    
    # Extract features for scaling & prediction
    # Churn Features: Recency, Frequency, Monetary, AvgOrderValue, Age, EngagementScore
    churn_feats = ['Recency', 'Frequency', 'Monetary', 'AvgOrderValue', 'Age', 'EngagementScore']
    X_churn = pd.DataFrame([cust_row[churn_feats]], columns=churn_feats)
    X_churn_scaled = models['scaler_churn'].transform(X_churn)
    churn_prob = float(models['churn_model'].predict_proba(X_churn_scaled)[0, 1])

    # Revenue Features: Age, EngagementScore, Frequency, AvgOrderValue
    rev_feats = ['Age', 'EngagementScore', 'Frequency', 'AvgOrderValue']
    X_rev = pd.DataFrame([cust_row[rev_feats]], columns=rev_feats)
    X_rev_scaled = models['scaler_rev'].transform(X_rev)
    pred_revenue = float(models['revenue_model'].predict(X_rev_scaled)[0])

    # CLV Features: Frequency, AvgOrderValue, Age, EngagementScore
    clv_feats = ['Frequency', 'AvgOrderValue', 'Age', 'EngagementScore']
    X_clv = pd.DataFrame([cust_row[clv_feats]], columns=clv_feats)
    X_clv_scaled = models['scaler_clv'].transform(X_clv)
    pred_clv = float(models['clv_model'].predict(X_clv_scaled)[0])

    segment = str(cust_row['Segment'])
    fav_cat = str(cust_row['FavoriteCategory'])

    recommendations = get_recommendations(segment, churn_prob, fav_cat)

    return {
        "CustomerID": customer_id,
        "Demographics": {
            "Age": int(cust_row['Age']),
            "Gender": str(cust_row['Gender']) if 'Gender' in cust_row else 'Unknown',
            "Location": str(cust_row['Location']) if 'Location' in cust_row else 'Unknown',
            "Income": float(cust_row['Income']) if 'Income' in cust_row else 0.0,
            "SignUpDate": str(cust_row['SignUpDate']) if 'SignUpDate' in cust_row else 'Unknown'
        },
        "Engagement": {
            "EngagementScore": int(cust_row['EngagementScore']),
            "SupportTickets": int(cust_row['SupportTickets']) if 'SupportTickets' in cust_row else 0
        },
        "Behavior": {
            "Recency": int(cust_row['Recency']),
            "Frequency": int(cust_row['Frequency']),
            "Monetary": float(cust_row['Monetary']),
            "AvgOrderValue": float(cust_row['AvgOrderValue']),
            "FavoriteCategory": fav_cat
        },
        "Predictions": {
            "ChurnRisk": round(churn_prob, 3),
            "RevenuePotential": round(pred_revenue, 2),
            "PredictedCLV": round(pred_clv, 2),
            "Segment": segment
        },
        "Recommendations": recommendations
    }

if __name__ == "__main__":
    # Test execution
    print("Testing ML Engine...")
    prepare_data()
    train_and_save_models()
    res = predict_customer("CUST00001")
    print("Test prediction for CUST00001:", res)
