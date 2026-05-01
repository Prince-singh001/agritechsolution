from flask import Blueprint, render_template, session
from utils.auth import login_required

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
def home():
    return render_template("index.html")

@main_bp.route("/dashboard")
@login_required
def dashboard():
    total_predictions = 0
    successful_recommendations = 0
    disease_detections = 0

    return render_template(
        "dashboard.html",
        user_name=session.get("user_name"),
        total_predictions=total_predictions,
        successful_recommendations=successful_recommendations,
        disease_detections=disease_detections
    )

@main_bp.route("/profile")
@login_required
def profile():
    return render_template("profile.html", user_name=session.get("user_name"))

# crop route is now in prediction_routes.py, so we can remove it from here.
@main_bp.route("/crop")
@login_required
def crop():
    return render_template("crop_predict.html")