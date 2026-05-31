from fastapi import APIRouter, HTTPException
from ..ml_engine import predict_customer

router = APIRouter(prefix="/api/recommendations", tags=["Recommendations Service"])

@router.get("/{customer_id}")
def get_customer_recommendations_endpoint(customer_id: str):
    """
    Fetch personalized product and business action recommendations for a given Customer ID.
    """
    res = predict_customer(customer_id)
    if not res:
        raise HTTPException(status_code=404, detail=f"Customer ID {customer_id} not found in the database.")
    
    return {
        "CustomerID": customer_id,
        "Segment": res["Predictions"]["Segment"],
        "ChurnRisk": res["Predictions"]["ChurnRisk"],
        "FavoriteCategory": res["Behavior"]["FavoriteCategory"],
        "Recommendations": res["Recommendations"]
    }
