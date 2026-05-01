import os
import warnings

import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.image import load_img, img_to_array
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input


warnings.filterwarnings("ignore")


# =========================
# PATH CONFIG
# =========================

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "model", "crop_stress_mobilenet.h5")


# =========================
# MODEL CONFIG
# =========================

IMAGE_SIZE = (224, 224)
CONFIDENCE_THRESHOLD = 0.60

CLASS_LABELS = {
    0: "Bacterial Leaf Blight",
    1: "Brown Spot",
    2: "Controlled Leaf",
    3: "Leaf Smut",
    4: "Diseased Leaf"
}


_model = None


# =========================
# MODEL LOADING
# =========================

def get_mobilenet_model():
    """
    Model ko lazy-load karta hai.
    Flask start hote hi load nahi karega, first prediction par load karega.
    """

    global _model

    if _model is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(f"Model file not found: {MODEL_PATH}")

        if os.path.getsize(MODEL_PATH) <= 0:
            raise ValueError(f"Model file is empty: {MODEL_PATH}")

        _model = tf.keras.models.load_model(MODEL_PATH)

    return _model


# =========================
# IMAGE VALIDATION
# =========================

def validate_image_path(image_path):
    """
    Image path validate karta hai.
    """

    if not image_path:
        raise ValueError("Image path is missing.")

    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image file not found: {image_path}")

    allowed_extensions = (".jpg", ".jpeg", ".png", ".webp")

    if not image_path.lower().endswith(allowed_extensions):
        raise ValueError("Invalid image format. Please upload JPG, JPEG, PNG or WEBP image.")


# =========================
# IMAGE PREPROCESSING
# =========================

def preprocess_leaf_image(image_path):
    """
    Image ko MobileNetV2 input format me convert karta hai.
    """

    validate_image_path(image_path)

    img = load_img(image_path, target_size=IMAGE_SIZE)
    img_array = img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    img_array = preprocess_input(img_array)

    return img_array


# =========================
# PREDICTION HELPER
# =========================

def get_status(predicted_label, confidence):
    """
    Confidence aur label ke basis par status generate karta hai.
    """

    if confidence < CONFIDENCE_THRESHOLD:
        return "uncertain"

    label_lower = predicted_label.lower()

    if "controlled" in label_lower or "healthy" in label_lower:
        return "healthy"

    return "success"


def format_prediction_label(label):
    """
    Label ko clean readable format me convert karta hai.
    """

    return str(label).replace("_", " ").title()


# =========================
# MAIN FUNCTION FOR FLASK USE
# =========================

def generate_image_report(image_path):
    """
    Flask route ke liye final disease detection report generate karta hai.

    Return format same rakha gaya hai:
    {
        "status": "...",
        "prediction": "...",
        "confidence": ...
    }
    """

    try:
        model = get_mobilenet_model()

        img_array = preprocess_leaf_image(image_path)

        prediction = model.predict(img_array, verbose=0)[0]

        class_index = int(np.argmax(prediction))
        confidence = float(prediction[class_index])

        predicted_label = CLASS_LABELS.get(class_index, f"Unknown Class {class_index}")
        predicted_label = format_prediction_label(predicted_label)

        if confidence < CONFIDENCE_THRESHOLD:
            return {
                "status": "uncertain",
                "prediction": "Low Confidence",
                "confidence": round(confidence * 100, 2)
            }

        return {
            "status": get_status(predicted_label, confidence),
            "prediction": predicted_label,
            "confidence": round(confidence * 100, 2)
        }

    except Exception as e:
        return {
            "status": "error",
            "prediction": str(e),
            "confidence": 0.0
        }


# =========================
# OPTIONAL TEST
# =========================

if __name__ == "__main__":
    test_image = os.path.join(BASE_DIR, "static", "uploads", "test.jpg")

    report = generate_image_report(test_image)

    print("\n🍃 DISEASE DETECTION REPORT")
    print("-" * 35)
    for key, value in report.items():
        print(f"{key}: {value}")