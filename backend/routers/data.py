import os
import shutil
import pandas as pd
from fastapi import APIRouter, UploadFile, File, Query, HTTPException
from fastapi.responses import JSONResponse
from ..ml_engine import prepare_data, train_and_save_models, RAW_DATA_DIR, PROCESSED_DATA_DIR

router = APIRouter(prefix="/api/data", tags=["Data Engine"])

@router.post("/upload")
async def upload_dataset(
    customers: UploadFile = File(None),
    transactions: UploadFile = File(None)
):
    """
    Upload raw customer or transaction CSV datasets.
    Re-triggers the feature engineering and model training pipeline.
    """
    os.makedirs(RAW_DATA_DIR, exist_ok=True)
    
    customers_saved = False
    transactions_saved = False

    if customers:
        customers_path = os.path.join(RAW_DATA_DIR, "customers.csv")
        with open(customers_path, "wb") as buffer:
            shutil.copyfileobj(customers.file, buffer)
        customers_saved = True

    if transactions:
        transactions_path = os.path.join(RAW_DATA_DIR, "transactions.csv")
        with open(transactions_path, "wb") as buffer:
            shutil.copyfileobj(transactions.file, buffer)
        transactions_saved = True

    if not customers_saved and not transactions_saved:
        raise HTTPException(status_code=400, detail="Please upload at least one file (customers.csv or transactions.csv)")

    try:
        # Run ML engine feature engineering
        prepare_data()
        # Retrain the models on the new data
        metrics = train_and_save_models()
        
        return {
            "status": "success",
            "message": "Dataset uploaded and models retrained successfully.",
            "metrics": metrics
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline execution failed: {str(e)}")

@router.get("/processed")
def get_processed_data(
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    segment: str = Query(None),
    search: str = Query(None)
):
    """
    Retrieve paginated and filtered list of processed customers.
    """
    processed_path = os.path.join(PROCESSED_DATA_DIR, "processed_customers.csv")
    if not os.path.exists(processed_path):
        # Trigger preparation if not exists
        try:
            prepare_data()
        except Exception as e:
            raise HTTPException(status_code=404, detail="Processed dataset is not available yet. Please upload raw CSVs.")

    df = pd.read_csv(processed_path)

    # Handle missing columns gracefully
    if 'Location' not in df.columns:
        df['Location'] = 'Unknown'

    # Filtering
    if segment:
        df = df[df['Segment'] == segment]
    if search:
        df = df[df['CustomerID'].astype(str).str.contains(search, case=False) | 
                df['Location'].astype(str).str.contains(search, case=False)]

    total_count = len(df)
    paginated_df = df.iloc[offset:offset+limit]

    # Convert NaNs to None for JSON compatibility
    paginated_df = paginated_df.replace({pd.NA: None, float('nan'): None})
    records = paginated_df.to_dict(orient="records")

    return {
        "total": total_count,
        "limit": limit,
        "offset": offset,
        "data": records
    }

@router.get("/stats")
def get_dashboard_stats():
    """
    Compute complex KPI stats and aggregations for the business overview dashboard.
    """
    processed_path = os.path.join(PROCESSED_DATA_DIR, "processed_customers.csv")
    raw_tx_path = os.path.join(RAW_DATA_DIR, "transactions.csv")

    if not os.path.exists(processed_path) or not os.path.exists(raw_tx_path):
        raise HTTPException(status_code=404, detail="Dataset not ready. Please verify dataset files are uploaded.")

    df_customers = pd.read_csv(processed_path)
    df_tx = pd.read_csv(raw_tx_path)

    # Handle missing columns gracefully
    if 'Location' not in df_customers.columns:
        df_customers['Location'] = 'Unknown'
    if 'Income' not in df_customers.columns:
        df_customers['Income'] = 50000.0
    if 'Age' not in df_customers.columns:
        df_customers['Age'] = 35
    if 'Churn' not in df_customers.columns:
        df_customers['Churn'] = 0

    # 1. Main KPIs
    total_customers = len(df_customers)
    total_transactions = len(df_tx)
    total_revenue = float(df_tx['Amount'].sum())
    aov = float(df_tx['Amount'].mean())
    overall_churn_rate = float(df_customers['Churn'].mean())
    avg_age = float(df_customers['Age'].mean())
    avg_income = float(df_customers['Income'].mean())

    # 2. Segment distribution (Count, Churn Rate, and Total Revenue)
    segment_stats = df_customers.groupby('Segment').agg(
        Count=('CustomerID', 'count'),
        ChurnRate=('Churn', 'mean'),
        TotalRevenue=('Monetary', 'sum'),
        AvgCLV=('CLV', 'mean')
    ).reset_index()
    segment_stats = segment_stats.replace({float('nan'): 0})
    segments_list = segment_stats.to_dict(orient="records")

    # 3. Location distribution
    location_stats = df_customers.groupby('Location').agg(
        Count=('CustomerID', 'count'),
        TotalRevenue=('Monetary', 'sum'),
        ChurnRate=('Churn', 'mean')
    ).reset_index()
    location_list = location_stats.to_dict(orient="records")

    # 4. Monthly revenue trend
    df_tx['TransactionDate'] = pd.to_datetime(df_tx['TransactionDate'])
    df_tx['YearMonth'] = df_tx['TransactionDate'].dt.to_period('M').astype(str)
    monthly_rev = df_tx.groupby('YearMonth').agg(
        Revenue=('Amount', 'sum'),
        Transactions=('TransactionID', 'count')
    ).reset_index().sort_values('YearMonth')
    monthly_trend = monthly_rev.to_dict(orient="records")

    # 5. Product Category breakdown
    cat_stats = df_tx.groupby('ProductCategory').agg(
        Transactions=('TransactionID', 'count'),
        Revenue=('Amount', 'sum')
    ).reset_index().sort_values('Revenue', ascending=False)
    product_categories = cat_stats.to_dict(orient="records")

    return {
        "kpis": {
            "totalCustomers": total_customers,
            "totalTransactions": total_transactions,
            "totalRevenue": round(total_revenue, 2),
            "averageOrderValue": round(aov, 2),
            "churnRate": round(overall_churn_rate, 4),
            "averageAge": round(avg_age, 1),
            "averageIncome": round(avg_income, 2)
        },
        "segments": segments_list,
        "locations": location_list,
        "monthlyTrend": monthly_trend,
        "productCategories": product_categories
    }
