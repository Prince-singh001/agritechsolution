import os
import json
import warnings

import numpy as np
import pandas as pd
import mysql.connector

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder, LabelEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import classification_report
from xgboost import XGBClassifier


warnings.filterwarnings("ignore")


# =========================
# PATH CONFIG
# =========================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "Soil_Nutrient.csv")


# =========================
# DATASET COLUMN CONFIG
# =========================

TARGET_COLUMN = "Fertilizer Name"

NUMERIC_COLUMNS = [
    "Temparature",
    "Humidity",
    "Moisture",
    "Nitrogen",
    "Phosphorous",
    "Potassium"
]

CATEGORICAL_COLUMNS = [
    "Soil Type",
    "Crop Type"
]

REQUIRED_COLUMNS = NUMERIC_COLUMNS + CATEGORICAL_COLUMNS + [TARGET_COLUMN]


# =========================
# DATABASE CONNECTION
# =========================

def get_db_connection():
    """
    Optional MySQL connection.
    Environment variables use karna safer hai.
    Agar env missing hai to default values use honge.
    """

    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "127.0.0.1"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "agriculture_01"),
        port=int(os.getenv("MYSQL_PORT", 3306))
    )


# =========================
# STATIC CROP DATA
# =========================

CROP_DATA = {
    "Wheat": {"N": 120, "P": 60, "K": 40},
    "Rice": {"N": 120, "P": 60, "K": 40},
    "Maize": {"N": 150, "P": 75, "K": 50},
    "Cotton": {"N": 100, "P": 50, "K": 50},
    "Sugarcane": {"N": 250, "P": 115, "K": 115},
    "Default": {"N": 100, "P": 50, "K": 40}
}

FERTILIZER_PRICES = {
    "Urea": 6,
    "DAP": 15,
    "MOP": 17,
    "17-17-17": 20,
    "10-26-26": 18
}


# =========================
# DATA LOADING
# =========================

def load_fertilizer_data():
    """
    Soil_Nutrient.csv load karta hai aur required columns validate karta hai.
    """

    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(f"Fertilizer dataset not found at: {DATA_PATH}")

    df = pd.read_csv(DATA_PATH)

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]

    if missing_columns:
        raise ValueError(f"Missing columns in fertilizer dataset: {missing_columns}")

    df = df.dropna(subset=REQUIRED_COLUMNS).copy()

    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=NUMERIC_COLUMNS)

    return df


# =========================
# FERTILIZER MODEL CLASS
# =========================

class FertilizerModel:
    def __init__(self):
        self.pipeline = None
        self.label_encoder = LabelEncoder()
        self.accuracy = None
        self.is_trained = False

    def build_pipeline(self):
        preprocessor = ColumnTransformer(
            transformers=[
                ("num", StandardScaler(), NUMERIC_COLUMNS),
                ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_COLUMNS)
            ],
            remainder="drop"
        )

        self.pipeline = Pipeline(
            steps=[
                ("preprocessor", preprocessor),
                (
                    "classifier",
                    XGBClassifier(
                        n_estimators=150,
                        learning_rate=0.08,
                        max_depth=5,
                        subsample=0.9,
                        colsample_bytree=0.9,
                        random_state=42,
                        eval_metric="mlogloss"
                    )
                )
            ]
        )

    def train(self, df):
        X = df.drop(TARGET_COLUMN, axis=1)
        y = self.label_encoder.fit_transform(df[TARGET_COLUMN])

        stratify_value = y if len(set(y)) > 1 else None

        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y,
            test_size=0.2,
            random_state=42,
            stratify=stratify_value
        )

        self.build_pipeline()
        self.pipeline.fit(X_train, y_train)

        self.accuracy = self.pipeline.score(X_test, y_test)
        self.is_trained = True

        try:
            print("\n✅ Fertilizer model trained successfully\n")
            print(
                classification_report(
                    y_test,
                    self.pipeline.predict(X_test),
                    target_names=self.label_encoder.classes_
                )
            )
            print("✅ Fertilizer Model Accuracy:", round(self.accuracy * 100, 2), "%")
        except Exception:
            print("✅ Fertilizer model trained successfully")

    def predict_fertilizer(self, input_data: dict):
        if not self.is_trained or self.pipeline is None:
            raise RuntimeError("Fertilizer model is not trained yet.")

        clean_input = validate_fertilizer_input(input_data)

        df_input = pd.DataFrame([clean_input], columns=NUMERIC_COLUMNS + CATEGORICAL_COLUMNS)

        pred_idx = self.pipeline.predict(df_input)[0]

        predicted_fertilizer = self.label_encoder.inverse_transform([pred_idx])[0]

        return str(predicted_fertilizer)


# =========================
# MODEL SINGLETON
# =========================

_fertilizer_model = None


def get_fertilizer_model():
    """
    Model ek hi baar train hoga.
    Flask request ke time baar-baar training nahi hogi.
    """

    global _fertilizer_model

    if _fertilizer_model is None:
        df = load_fertilizer_data()
        _fertilizer_model = FertilizerModel()
        _fertilizer_model.train(df)

    return _fertilizer_model


def get_fertilizer_model_accuracy():
    model = get_fertilizer_model()

    if model.accuracy is None:
        return None

    return round(float(model.accuracy) * 100, 2)


# =========================
# INPUT HELPERS
# =========================

def normalize_crop_name(crop):
    crop = str(crop).strip().title()

    if not crop:
        return "Default"

    return crop


def validate_number(value, field_name):
    if value is None or value == "":
        raise ValueError(f"{field_name} is required.")

    try:
        return float(value)
    except ValueError:
        raise ValueError(f"{field_name} must be a valid number.")


def validate_fertilizer_input(input_data):
    """
    Model input ke liye required fields validate karta hai.
    """

    if not isinstance(input_data, dict):
        raise ValueError("Input data must be a dictionary.")

    clean_data = {}

    clean_data["Temperature"] = validate_number(
        input_data.get("Temperature"),
        "Temperature"
    )
    clean_data["Humidity"] = validate_number(
        input_data.get("Humidity"),
        "Humidity"
    )
    clean_data["Moisture"] = validate_number(
        input_data.get("Moisture"),
        "Moisture"
    )
    clean_data["Nitrogen"] = validate_number(
        input_data.get("Nitrogen"),
        "Nitrogen"
    )
    clean_data["Phosphorous"] = validate_number(
        input_data.get("Phosphorous"),
        "Phosphorous"
    )
    clean_data["Potassium"] = validate_number(
        input_data.get("Potassium"),
        "Potassium"
    )

    clean_data["Soil Type"] = str(input_data.get("Soil Type", "Black Soil")).strip()
    clean_data["Crop Type"] = normalize_crop_name(input_data.get("Crop Type", "Default"))

    if not clean_data["Soil Type"]:
        clean_data["Soil Type"] = "Black Soil"

    return clean_data


# =========================
# AGRONOMY ENGINE
# =========================

class AgronomyEngine:
    @staticmethod
    def calculate_deficiency(crop, soil_n, soil_p, soil_k):
        crop = normalize_crop_name(crop)

        req = CROP_DATA.get(crop, CROP_DATA["Default"])

        return {
            "N": max(0, req["N"] - float(soil_n)),
            "P": max(0, req["P"] - float(soil_p)),
            "K": max(0, req["K"] - float(soil_k))
        }

    @staticmethod
    def calculate_quantity(deficiency):
        base_qty = 100
        total_def = sum(deficiency.values())
        quantity = base_qty + (total_def * 0.2)

        return int(np.clip(quantity, 25, 250))

    @staticmethod
    def fertilizer_schedule(quantity):
        quantity = float(quantity)

        return [
            {
                "Stage": "Basal (Sowing)",
                "Quantity (kg/ha)": round(quantity * 0.4, 1)
            },
            {
                "Stage": "Vegetative Growth",
                "Quantity (kg/ha)": round(quantity * 0.4, 1)
            },
            {
                "Stage": "Flowering / Yield",
                "Quantity (kg/ha)": round(quantity * 0.2, 1)
            }
        ]

    @staticmethod
    def sustainability_score(quantity):
        quantity = float(quantity)

        if quantity < 100:
            return "High"
        elif quantity < 150:
            return "Medium"

        return "Low"

    @staticmethod
    def generate_report(crop, fertilizer, soil_n, soil_p, soil_k):
        crop = normalize_crop_name(crop)

        deficiency = AgronomyEngine.calculate_deficiency(
            crop,
            soil_n,
            soil_p,
            soil_k
        )

        quantity = AgronomyEngine.calculate_quantity(deficiency)

        schedule = AgronomyEngine.fertilizer_schedule(quantity)

        cost = quantity * FERTILIZER_PRICES.get(str(fertilizer), 12)

        sustainability = AgronomyEngine.sustainability_score(quantity)

        return {
            "Crop": crop,
            "Recommended Fertilizer": str(fertilizer),
            "Quantity (kg/ha)": quantity,
            "Cost (₹)": cost,
            "Sustainability": sustainability,
            "Nutrient Deficiency": deficiency,
            "Application Schedule": schedule,
            "model_accuracy": get_fertilizer_model_accuracy()
        }


# =========================
# MAIN FUNCTION FOR FLASK USE
# =========================

def generate_report(crop, n, p, k, moisture, temp, humidity=60, soil_type="Black Soil"):
    """
    Flask route ke liye final function.
    Existing route ke arguments same rakhe gaye hain:
    crop, n, p, k, moisture, temp

    Extra optional:
    humidity, soil_type
    """

    crop = normalize_crop_name(crop)

    n = validate_number(n, "Nitrogen")
    p = validate_number(p, "Phosphorous")
    k = validate_number(k, "Potassium")
    moisture = validate_number(moisture, "Moisture")
    temp = validate_number(temp, "Temperature")
    humidity = validate_number(humidity, "Humidity")

    input_data = {
        "Temperature": temp,
        "Humidity": humidity,
        "Moisture": moisture,
        "Soil Type": soil_type or "Black Soil",
        "Crop Type": crop,
        "Nitrogen": n,
        "Phosphorous": p,
        "Potassium": k
    }

    model = get_fertilizer_model()

    fertilizer = model.predict_fertilizer(input_data)

    return AgronomyEngine.generate_report(
        crop=crop,
        fertilizer=fertilizer,
        soil_n=n,
        soil_p=p,
        soil_k=k
    )


# =========================
# SAVE PREDICTION TO DATABASE
# =========================

def save_prediction_to_db(crop, n, p, k, moisture, temp, recommended_fertilizer):
    """
    Optional DB save function.
    Agar MySQL configured nahi hai to app crash nahi karega.
    """

    try:
        crop = normalize_crop_name(crop)
        n = int(float(n))
        p = int(float(p))
        k = int(float(k))
        moisture = float(moisture)
        temp = int(float(temp))

        db = get_db_connection()
        cursor = db.cursor()

        query = """
        INSERT INTO fertilizer_reccomendation
        (crop, n, p, k, moisture, temp, pred_fertilizer)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        values = (
            crop,
            n,
            p,
            k,
            moisture,
            temp,
            json.dumps(recommended_fertilizer, ensure_ascii=False)
        )

        cursor.execute(query, values)
        db.commit()

        cursor.close()
        db.close()

        print("✅ Fertilizer prediction saved to database.")

        return True

    except Exception as e:
        print("❌ Error saving fertilizer prediction to database:", e)
        return False


# =========================
# TESTING
# =========================

if __name__ == "__main__":
    report = generate_report(
        crop="Wheat",
        n=45,
        p=50,
        k=90,
        moisture=0.6,
        temp=26
    )

    print("\n🌾 FINAL FERTILIZER RECOMMENDATION REPORT")
    print("-" * 45)

    for key, value in report.items():
        print(f"{key}: {value}")