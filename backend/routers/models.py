from fastapi import APIRouter, HTTPException
from ..ml_engine import train_and_save_models, predict_customer, load_models

router = APIRouter(prefix="/api/models", tags=["Model Service"])

@router.post("/train")
def train_models_endpoint():
    """
    Manually trigger retraining of all ML models (Segmentation, Churn, Revenue, and CLV).
    """
    try:
        metrics = train_and_save_models()
        return {
            "status": "success",
            "message": "All models retrained successfully.",
            "metrics": metrics
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model training failed: {str(e)}")

@router.get("/metrics")
def get_model_metrics():
    """
    Get feature importances and validation metrics for the active models.
    """
    try:
        models = load_models()
        return {
            "status": "success",
            "metrics": models["metrics"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch model metrics: {str(e)}")

@router.get("/predict/{customer_id}")
def get_customer_predictions(customer_id: str):
    """
    Score a customer ID and return Churn Probability, CLV, Revenue, Segment, and Recommendations.
    """
    try:
        res = predict_customer(customer_id)
        if not res:
            raise HTTPException(status_code=404, detail=f"Customer ID {customer_id} not found in the database.")
        return res
    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction scoring failed: {str(e)}")
