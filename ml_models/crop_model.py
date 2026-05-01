import os
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier


# =========================
# PATH CONFIG
# =========================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "Crop_recommendation.csv")


# =========================
# MODEL CONFIG
# =========================

FEATURE_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
TARGET_COLUMN = "label"

_model = None
_model_accuracy = None


# =========================
# DATA LOADING
# =========================

def load_crop_data():
    """
    Crop recommendation CSV load karta hai aur required columns validate karta hai.
    """

    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Crop dataset not found at: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)

    required_columns = FEATURE_COLUMNS + [TARGET_COLUMN]

    missing_columns = [col for col in required_columns if col not in df.columns]

    if missing_columns:
        raise ValueError(f"Missing columns in crop dataset: {missing_columns}")

    return df


# =========================
# MODEL TRAINING
# =========================

def train_crop_model():
    """
    StandardScaler + RandomForestClassifier pipeline train karta hai.
    """

    df = load_crop_data()

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), FEATURE_COLUMNS)
        ],
        remainder="drop"
    )

    model = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            (
                "classifier",
                RandomForestClassifier(
                    n_estimators=150,
                    random_state=42,
                    max_depth=None,
                    n_jobs=-1
                )
            )
        ]
    )

    model.fit(X_train, y_train)

    accuracy = model.score(X_test, y_test)

    return model, accuracy


# =========================
# MODEL SINGLETON
# =========================

def get_crop_model():
    """
    Model ko ek hi baar train karta hai.
    Baar-baar request par retrain nahi karega.
    """

    global _model, _model_accuracy

    if _model is None:
        _model, _model_accuracy = train_crop_model()

    return _model


def get_crop_model_accuracy():
    """
    Optional: dashboard/debug ke liye model accuracy return karta hai.
    """

    global _model_accuracy

    if _model_accuracy is None:
        get_crop_model()

    return round(float(_model_accuracy) * 100, 2)


# =========================
# INPUT VALIDATION
# =========================

def validate_crop_input(input_data):
    """
    Input data ko validate + numeric conversion karta hai.
    """

    if not isinstance(input_data, dict):
        raise ValueError("Input data must be a dictionary.")

    clean_data = {}

    for feature in FEATURE_COLUMNS:
        if feature not in input_data:
            raise ValueError(f"Missing input field: {feature}")

        value = input_data[feature]

        if value is None or value == "":
            raise ValueError(f"Empty value provided for: {feature}")

        try:
            clean_data[feature] = float(value)
        except ValueError:
            raise ValueError(f"Invalid numeric value for {feature}: {value}")

    return clean_data


# =========================
# PREDICTION
# =========================

def predict_crop(input_data):
    """
    Input dictionary se crop predict karta hai.

    Expected input_data:
    {
        "N": 90,
        "P": 42,
        "K": 43,
        "temperature": 20.8,
        "humidity": 82,
        "ph": 6.5,
        "rainfall": 200
    }
    """

    clean_data = validate_crop_input(input_data)

    model = get_crop_model()

    X = pd.DataFrame([clean_data], columns=FEATURE_COLUMNS)

    prediction = model.predict(X)[0]

    return str(prediction)


# =========================
# REPORT GENERATION
# =========================

def generate_crop_report(n, p, k, temp, humidity, ph, rainfall):
    """
    Flask route se direct call karne ke liye final report generate karta hai.
    Tumhare existing output keys same rakhe gaye hain.
    """

    input_data = {
        "N": n,
        "P": p,
        "K": k,
        "temperature": temp,
        "humidity": humidity,
        "ph": ph,
        "rainfall": rainfall
    }

    crop = predict_crop(input_data)

    return {
        "status": "success",
        "Recommended Crop": crop.title(),
        "soil_n": float(n),
        "soil_p": float(p),
        "soil_k": float(k),
        "temperature": float(temp),
        "humidity": float(humidity),
        "ph": float(ph),
        "rainfall": float(rainfall),
        "model_accuracy": get_crop_model_accuracy(),
        "note": "Crop recommended based on soil nutrients and climate conditions"
    }


# =========================
# OPTIONAL TEST
# =========================

if __name__ == "__main__":
    sample_report = generate_crop_report(
        n=90,
        p=42,
        k=43,
        temp=20.8,
        humidity=82,
        ph=6.5,
        rainfall=200
    )

    print(sample_report)