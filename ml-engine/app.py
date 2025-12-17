import os
import json
from datetime import datetime
import numpy as np
from flask import Flask, request, jsonify
from flask_cors import CORS
import joblib

# ---------------------------------------------------------
# Configuration - FIXED: Look in current directory
# ---------------------------------------------------------
MODELS_DIR = "."  # Current directory where models are saved

ISOLATION_MODEL_PATH = os.path.join(MODELS_DIR, "isolation_model.pkl")
CLASSIFIER_MODEL_PATH = os.path.join(MODELS_DIR, "classifier_model.pkl")
SCALER_PATH = os.path.join(MODELS_DIR, "scaler.pkl")
LABEL_ENCODER_PATH = os.path.join(MODELS_DIR, "label_encoder.pkl")
METADATA_PATH = os.path.join(MODELS_DIR, "model_metadata.json")

# ---------------------------------------------------------
# App initialization
# ---------------------------------------------------------
app = Flask(__name__)
CORS(app)

# Global model variables
isolation_model = None
classifier_model = None
scaler = None
label_encoder = None
model_metadata = None
feature_columns = None

# ---------------------------------------------------------
# Load models and metadata - FIXED: Graceful error handling
# ---------------------------------------------------------
def load_artifacts():
    global isolation_model, classifier_model, scaler, label_encoder
    global model_metadata, feature_columns

    print(f"Loading models from: {MODELS_DIR}")
    
    # Check if models directory exists
    if not os.path.exists(MODELS_DIR):
        print(f"⚠️  WARNING: Models directory '{MODELS_DIR}' not found.")
        print("💡 Run 'python train_model.py' first to generate models.")
        return False

    # Check for all required files
    required_files = [
        ISOLATION_MODEL_PATH,
        CLASSIFIER_MODEL_PATH,
        SCALER_PATH,
        LABEL_ENCODER_PATH,
        METADATA_PATH,
    ]
    
    missing = [p for p in required_files if not os.path.exists(p)]
    if missing:
        print(f"❌ Missing model files: {', '.join(os.path.basename(p) for p in missing)}")
        print("💡 Run 'python train_model.py' first.")
        return False

    try:
        # Load models
        print("Loading Isolation Forest model...")
        isolation_model = joblib.load(ISOLATION_MODEL_PATH)
        
        print("Loading Random Forest classifier...")
        classifier_model = joblib.load(CLASSIFIER_MODEL_PATH)
        
        print("Loading scaler...")
        scaler = joblib.load(SCALER_PATH)
        
        print("Loading label encoder...")
        label_encoder = joblib.load(LABEL_ENCODER_PATH)
        
        print("Loading metadata...")
        with open(METADATA_PATH, "r") as f:
            model_metadata = json.load(f)
        
        feature_columns = model_metadata.get("feature_columns", [])
        if not feature_columns:
            raise ValueError("feature_columns missing in model_metadata.json")
        
        print("✅ All models loaded successfully!")
        print(f"   Features: {len(feature_columns)}")
        print(f"   Attack types: {model_metadata.get('attack_types', [])}")
        return True
        
    except Exception as e:
        print(f"❌ Error loading models: {str(e)}")
        return False

# Try to load models at startup
models_loaded = load_artifacts()

# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------
def validate_payload(payload: dict):
    """
    Ensure all required feature keys are present and numeric.
    Returns (ok, error_message_or_None).
    """
    if not isinstance(payload, dict):
        return False, "Payload must be a JSON object."

    if feature_columns is None:
        return False, "Models not loaded. Run train_model.py first."

    missing = [f for f in feature_columns if f not in payload]
    if missing:
        return False, f"Missing feature(s): {', '.join(missing)}"

    # Basic numeric check
    for key in feature_columns:
        try:
            float(payload[key])
        except (TypeError, ValueError):
            return False, f"Feature '{key}' must be numeric."

    return True, None

def build_feature_vector(payload: dict):
    """
    Build ordered numpy array from JSON using feature_columns.
    """
    values = [float(payload[col]) for col in feature_columns]
    return np.array(values).reshape(1, -1)

# ---------------------------------------------------------
# Routes
# ---------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok" if models_loaded else "warning",
        "models_loaded": models_loaded,
        "time": datetime.utcnow().isoformat() + "Z",
        "model_type": model_metadata.get("model_type") if model_metadata else "Not loaded",
        "n_features": model_metadata.get("n_features") if model_metadata else 0,
    })

@app.route("/metadata", methods=["GET"])
def metadata():
    if not models_loaded:
        return jsonify({"error": "Models not loaded. Run train_model.py first."}), 503
    return jsonify(model_metadata)

@app.route("/predict", methods=["POST"])
def predict():
    """
    Request JSON body example:
    {
      "request_count": 10,
      "avg_response_time": 120,
      "error_rate": 0.02,
      "bytes_sent": 900,
      "bytes_received": 2100,
      "unique_paths": 4,
      "failed_logins": 1,
      "sql_injection_score": 0.03,
      "xss_score": 0.01,
      "connection_duration": 6
    }
    """
    if not models_loaded:
        return jsonify({"error": "Models not loaded. Run train_model.py first."}), 503

    try:
        payload = request.get_json(force=True, silent=True)
        if payload is None:
            return jsonify({"error": "Invalid or missing JSON body."}), 400

        ok, err = validate_payload(payload)
        if not ok:
            return jsonify({"error": err}), 400

        # 1) Build ordered feature vector
        x = build_feature_vector(payload)

        # 2) Scale features
        x_scaled = scaler.transform(x)

        # 3) Isolation Forest → anomaly score & flag
        iso_score = isolation_model.score_samples(x_scaled)[0]
        iso_pred = isolation_model.predict(x_scaled)[0]  # 1 = normal, -1 = anomaly
        is_anomaly = int(iso_pred == -1)

        # 4) Classifier → attack type
        cls_pred = classifier_model.predict(x_scaled)[0]
        proba_vec = classifier_model.predict_proba(x_scaled)[0]
        attack_label = label_encoder.inverse_transform([cls_pred])[0]

        # Map probabilities to label names
        proba_by_label = {}
        for label, p in zip(label_encoder.classes_, proba_vec):
            proba_by_label[label] = float(p)

        response = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "features": {k: float(payload[k]) for k in feature_columns},
            "anomaly": {
                "is_anomaly": bool(is_anomaly),
                "raw_prediction": int(iso_pred),
                "score": float(iso_score),
            },
            "classification": {
                "predicted_label": attack_label,
                "confidence": float(max(proba_vec)),
                "probabilities": proba_by_label,
            },
        }
        return jsonify(response)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "service": "AIIDS Inference API",
        "description": "Inference endpoint for IsolationForest + RandomForest IDS model.",
        "status": "ready" if models_loaded else "models_not_loaded",
        "health_endpoint": "/health",
        "metadata_endpoint": "/metadata",
        "predict_endpoint": "/predict",
        "required_features": feature_columns if feature_columns else "Run train_model.py first",
        "next_steps": [
            "1. python train_model.py",
            "2. python app.py",
            "3. Test: curl http://localhost:8000/health"
        ]
    })

# ---------------------------------------------------------
# Entry point
# ---------------------------------------------------------
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"🚀 Starting AIIDS API on http://0.0.0.0:{port}")
    print(f"📁 Models directory: {os.path.abspath(MODELS_DIR)}")
    print(f"✅ Models loaded: {models_loaded}")
    app.run(host="0.0.0.0", port=port, debug=True)
