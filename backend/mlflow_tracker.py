import os
import mlflow
import mlflow.sklearn
import numpy as np

# Configure tracking URI - defaults to local host but will use mlflow container inside docker-compose
MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)

def log_training_run(model_name, parameters, metrics, model_object=None, model_path=None):
    """
    Connects to MLflow, starts a run, logs parameters and metrics, and serializes the model.
    """
    try:
        # Set the MLflow experiment name
        mlflow.set_experiment("InsightForge_Customer_Analytics")
        
        # Start MLflow run
        with mlflow.start_run(run_name=model_name) as run:
            # Log parameters
            if parameters:
                mlflow.log_params(parameters)
            
            # Log metrics (handle nesting and numpy types)
            if metrics:
                flat_metrics = {}
                for k, v in metrics.items():
                    if isinstance(v, (int, float, np.integer, np.floating)):
                        flat_metrics[k] = float(v)
                    elif isinstance(v, dict):
                        for sub_k, sub_v in v.items():
                            if isinstance(sub_v, (int, float, np.integer, np.floating)):
                                flat_metrics[f"{k}_{sub_k}"] = float(sub_v)
                if flat_metrics:
                    mlflow.log_metrics(flat_metrics)
            
            # Log the model object using mlflow.sklearn
            if model_object is not None:
                mlflow.sklearn.log_model(model_object, artifact_path=model_name)
            
            # Log the path as an additional artifact file if it exists
            if model_path and os.path.exists(model_path):
                mlflow.log_artifact(model_path)
                
            print(f"Successfully logged run for '{model_name}' to MLflow tracking server.")
            return run.info.run_id
    except Exception as e:
        print(f"WARNING: MLflow tracking failed: {str(e)}. (Is MLflow server running?)")
        return None
