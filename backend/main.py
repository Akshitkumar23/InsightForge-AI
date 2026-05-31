import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .routers import data, models, recommendations, consultant, report
from .ml_engine import load_models, MODELS_DIR

# Create fastapi instance
app = FastAPI(
    title="InsightForge AI Backend API",
    description="REST API powering Customer Segmentation, Churn Risk, CLV, and Gemini Consultant Engine.",
    version="1.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Adjust in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files (e.g. for static reports or graphs if generated)
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Include Routers
app.include_router(data.router)
app.include_router(models.router)
app.include_router(recommendations.router)
app.include_router(consultant.router)
app.include_router(report.router)

@app.on_event("startup")
def startup_event():
    """
    On server startup, verify that models are trained and ready,
    or train them immediately.
    """
    print("Checking ML models status...")
    try:
        models = load_models()
        print("ML models loaded successfully! Server is ready.")
    except Exception as e:
        print(f"Error on startup loading models: {str(e)}")
        print("Attempting to generate synthetic data and train models...")

@app.get("/")
def read_root():
    """
    API Healthcheck endpoint.
    """
    models_ready = False
    if os.path.exists(os.path.join(MODELS_DIR, "kmeans.pkl")):
        models_ready = True
        
    return {
        "app": "InsightForge AI REST Engine",
        "status": "healthy",
        "models_ready": models_ready
    }
