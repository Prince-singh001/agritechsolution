import os
from datetime import datetime
from flask import Blueprint, render_template, request, current_app, flash, session
from jinja2 import TemplateNotFound
from werkzeug.utils import secure_filename

from utils.auth import login_required
from utils.db import users_collection
from ml_models.crop_model import generate_crop_report
from ml_models.fertilizer_model import generate_report as generate_fertilizer_report
from ml_models.mobilenet_predict import generate_image_report


prediction_bp = Blueprint("prediction", __name__)


# =========================
# CONFIG
# =========================

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

# Prediction history collection
predictions_collection = users_collection.database["predictions"]


# =========================
# HELPER FUNCTIONS
# =========================

def allowed_file(filename):
    """
    Check whether uploaded image file extension is allowed.
    """
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def parse_float_field(field_name, label=None):
    """
    Safely parse numeric form field to float.
    """
    label = label or field_name

    value = request.form.get(field_name)

    if value is None or str(value).strip() == "":
        raise ValueError(f"{label} is required.")

    try:
        return float(value)
    except ValueError:
        raise ValueError(f"{label} must be a valid number.")


def get_upload_folder():
    """
    Get upload folder from app config, fallback to static/uploads.
    Also ensures folder exists.
    """
    upload_folder = current_app.config.get("UPLOAD_FOLDER", os.path.join("static", "uploads"))
    os.makedirs(upload_folder, exist_ok=True)
    return upload_folder


def save_prediction_history(prediction_type, result, input_data=None, image_path=None, status="success"):
    """
    Save prediction history into MongoDB for dashboard.
    """
    try:
        user_id = session.get("user_id")
        user_name = session.get("user_name")

        if not user_id:
            return

        prediction_data = {
            "user_id": user_id,
            "user_name": user_name,
            "prediction_type": prediction_type,
            "result": result,
            "input_data": input_data or {},
            "image_path": image_path,
            "status": status,
            "created_at": datetime.now(),
        }

        predictions_collection.insert_one(prediction_data)

    except Exception as e:
        print("Prediction history save error:", e)


def render_crop_template(result=None):
    """
    Support both template names:
    - crop_prediction.html
    - crop_predict.html
    """
    try:
        return render_template("crop_prediction.html", result=result)
    except TemplateNotFound:
        return render_template("crop_predict.html", result=result)


# =========================
# CROP PREDICTION
# =========================

@prediction_bp.route("/crop", methods=["GET", "POST"])
@login_required
def crop_prediction():
    result = None

    if request.method == "POST":
        try:
            n = parse_float_field("n", "Nitrogen")
            p = parse_float_field("p", "Phosphorus")
            k = parse_float_field("k", "Potassium")
            temp = parse_float_field("temperature", "Temperature")
            humidity = parse_float_field("humidity", "Humidity")
            ph = parse_float_field("ph", "pH")
            rainfall = parse_float_field("rainfall", "Rainfall")

            result = generate_crop_report(
                n=n,
                p=p,
                k=k,
                temp=temp,
                humidity=humidity,
                ph=ph,
                rainfall=rainfall
            )

            if result:
                save_prediction_history(
                    prediction_type="Crop Prediction",
                    result=result,
                    input_data={
                        "Nitrogen": n,
                        "Phosphorus": p,
                        "Potassium": k,
                        "Temperature": temp,
                        "Humidity": humidity,
                        "pH": ph,
                        "Rainfall": rainfall,
                    },
                    status="success",
                )

                flash("Crop prediction generated successfully.", "success")

        except Exception as e:
            flash(f"Crop prediction error: {e}", "danger")

    return render_crop_template(result=result)


# =========================
# FERTILIZER PREDICTION
# =========================

@prediction_bp.route("/fertilizer", methods=["GET", "POST"])
@login_required
def fertilizer_prediction():
    result = None

    if request.method == "POST":
        try:
            crop = request.form.get("crop", "").strip()

            if not crop:
                raise ValueError("Crop type is required.")

            n = parse_float_field("n", "Nitrogen")
            p = parse_float_field("p", "Phosphorous")
            k = parse_float_field("k", "Potassium")
            moisture = parse_float_field("moisture", "Moisture")
            temp = parse_float_field("temperature", "Temperature")

            result = generate_fertilizer_report(
                crop=crop,
                n=n,
                p=p,
                k=k,
                moisture=moisture,
                temp=temp
            )

            if result:
                save_prediction_history(
                    prediction_type="Fertilizer Recommendation",
                    result=result,
                    input_data={
                        "Crop": crop,
                        "Nitrogen": n,
                        "Phosphorous": p,
                        "Potassium": k,
                        "Moisture": moisture,
                        "Temperature": temp,
                    },
                    status="success",
                )

                flash("Fertilizer recommendation generated successfully.", "success")

        except Exception as e:
            flash(f"Fertilizer prediction error: {e}", "danger")

    return render_template("fertilizer_prediction.html", result=result)


# =========================
# DISEASE DETECTION
# =========================

@prediction_bp.route("/disease", methods=["GET", "POST"])
@login_required
def disease_detection():
    result = None
    image_path = None

    if request.method == "POST":
        try:
            file = request.files.get("leaf_image")

            if not file or not file.filename:
                flash("Please upload an image.", "warning")
                return render_template(
                    "disease_detection.html",
                    result=result,
                    image_path=image_path
                )

            if not allowed_file(file.filename):
                flash("Invalid image format. Please upload JPG, JPEG, PNG or WEBP image.", "warning")
                return render_template(
                    "disease_detection.html",
                    result=result,
                    image_path=image_path
                )

            filename = secure_filename(file.filename)
            upload_folder = get_upload_folder()
            save_path = os.path.join(upload_folder, filename)

            file.save(save_path)

            image_path = save_path.replace("\\", "/")
            result = generate_image_report(save_path)

            if result and result.get("status") == "success":
                save_prediction_history(
                    prediction_type="Disease Detection",
                    result=result,
                    input_data={
                        "Uploaded Image": filename,
                    },
                    image_path=image_path,
                    status="success",
                )

                flash("Disease detection completed successfully.", "success")

            elif result and result.get("status") == "uncertain":
                save_prediction_history(
                    prediction_type="Disease Detection",
                    result=result,
                    input_data={
                        "Uploaded Image": filename,
                    },
                    image_path=image_path,
                    status="uncertain",
                )

                flash("Prediction completed, but confidence is low.", "warning")

            else:
                save_prediction_history(
                    prediction_type="Disease Detection",
                    result=result,
                    input_data={
                        "Uploaded Image": filename,
                    },
                    image_path=image_path,
                    status="info",
                )

                flash("Image analyzed.", "info")

        except Exception as e:
            flash(f"Disease detection error: {e}", "danger")

    return render_template(
        "disease_detection.html",
        result=result,
        image_path=image_path
    )