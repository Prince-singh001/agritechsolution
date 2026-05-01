from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    jsonify,
)
from pymongo.errors import DuplicateKeyError
from dotenv import load_dotenv
import os
import requests
import glob

from utils.db import users_collection
from utils.auth import hash_password, verify_password, login_required
from routes.prediction_routes import prediction_bp


# =========================
# LOAD ENV
# =========================

load_dotenv()


# =========================
# APP CONFIG
# =========================

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY", "supersecretkey")

app.config["UPLOAD_FOLDER"] = os.path.join("static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB upload limit

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

users_collection.create_index("email", unique=True)

# Prediction history collection
predictions_collection = users_collection.database["predictions"]

app.register_blueprint(prediction_bp)


# =========================
# RASA MODEL CONFIG
# =========================

RASA_DIALOGUE_MODEL_DIR = os.getenv("RASA_DIALOGUE_MODEL_DIR", "models/dialogue")
RASA_NLU_MODEL_DIR = os.getenv("RASA_NLU_MODEL_DIR", "")

rasa_agent = None
rasa_model_error = None


def find_latest_rasa_nlu_model():
    """
    Notebook me NLU model ./models/nlu ke andar save hota hai.
    Ye function latest trained NLU model folder auto-find karega.
    """

    if RASA_NLU_MODEL_DIR and os.path.exists(RASA_NLU_MODEL_DIR):
        return RASA_NLU_MODEL_DIR

    possible_paths = [
        "models/nlu/default/*",
        "models/nlu/*",
    ]

    found_models = []

    for pattern in possible_paths:
        for path in glob.glob(pattern):
            if os.path.isdir(path):
                found_models.append(path)

    if not found_models:
        return None

    found_models.sort(key=os.path.getmtime, reverse=True)
    return found_models[0]


def load_rasa_chatbot_model():
    """
    AgriculturalChatbot.ipynb wala Rasa Core + Rasa NLU model load karega.
    """

    global rasa_agent, rasa_model_error

    try:
        if rasa_agent is not None:
            return rasa_agent

        if not os.path.exists(RASA_DIALOGUE_MODEL_DIR):
            rasa_model_error = (
                f"Dialogue model folder not found: {RASA_DIALOGUE_MODEL_DIR}"
            )
            print(rasa_model_error)
            return None

        nlu_model_path = find_latest_rasa_nlu_model()

        if not nlu_model_path:
            rasa_model_error = (
                "NLU model folder not found. Please train notebook first and keep "
                "models/nlu folder in Flask project root."
            )
            print(rasa_model_error)
            return None

        from rasa_core.agent import Agent

        print("Loading Rasa dialogue model:", RASA_DIALOGUE_MODEL_DIR)
        print("Loading Rasa NLU model:", nlu_model_path)

        rasa_agent = Agent.load(
            RASA_DIALOGUE_MODEL_DIR,
            interpreter=nlu_model_path,
        )

        rasa_model_error = None
        print("Rasa Agricultural Chatbot model loaded successfully.")

        return rasa_agent

    except Exception as e:
        rasa_model_error = str(e)
        print("Rasa model loading error:", e)
        return None


# =========================
# HELPER FUNCTIONS
# =========================

def safe_float(value, default=0.0):
    """
    Safely convert value to float.
    """
    try:
        if value is None or value == "":
            return default
        return float(value)
    except ValueError:
        return default


def get_current_weather(city=None):
    """
    OpenWeatherMap API se live weather data fetch karta hai.
    Dashboard aur weather page dono me same function use hoga.
    """

    city = city or os.getenv("DEFAULT_CITY", "Bhopal")
    api_key = os.getenv("OPENWEATHER_API_KEY")

    if not api_key:
        print("OPENWEATHER_API_KEY missing in .env")
        return None

    try:
        url = "https://api.openweathermap.org/data/2.5/weather"

        params = {
            "q": city,
            "appid": api_key,
            "units": "metric",
        }

        response = requests.get(url, params=params, timeout=10)

        if response.status_code != 200:
            print("Weather API Error:", response.text)
            return None

        data = response.json()

        return {
            "city": data.get("name", city),
            "temperature": round(data["main"]["temp"], 1),
            "feels_like": round(data["main"]["feels_like"], 1),
            "humidity": data["main"]["humidity"],
            "pressure": data["main"]["pressure"],
            "wind_speed": round(data["wind"]["speed"] * 3.6, 1),
            "condition": data["weather"][0]["main"],
            "description": data["weather"][0]["description"].title(),
        }

    except Exception as e:
        print("Weather API error:", e)
        return None


def fallback_krishi_response(user_message):
    """
    Agar Rasa model load nahi hota ya answer nahi milta,
    to safe fallback response dega.
    """

    message = str(user_message).lower().strip()

    if not message:
        return "Please apna farming question type karein."

    if any(word in message for word in ["hello", "hi", "hey", "namaste", "hii"]):
        return (
            "Namaste किसान मित्र! 🌱\n\n"
            "Main Krishi Assistant hoon. Aap crop, fertilizer, pesticide, disease, "
            "soil, irrigation aur weather ke baare me pooch sakte hain."
        )

    if any(word in message for word in ["rice", "paddy", "धान", "dhan", "chawal"]):
        return (
            "Rice/Paddy crop ke liye:\n\n"
            "1. Proper water management rakhein.\n"
            "2. Balanced NPK fertilizer use karein.\n"
            "3. Brown spot, leaf blight aur leaf smut jaisi disease monitor karein.\n"
            "4. Patti par daag ho to disease detection module me image upload karein.\n"
            "5. Chemical dose local agriculture expert se confirm karein."
        )

    if any(word in message for word in ["wheat", "gehu", "gehun", "गेहूं"]):
        return (
            "Wheat/Gehu crop ke liye:\n\n"
            "1. Cool climate suitable hota hai.\n"
            "2. Timely irrigation important hai.\n"
            "3. Nitrogen wheat growth ke liye useful hota hai.\n"
            "4. Rust disease, termite aur aphid monitor karein.\n"
            "5. Soil test ke according fertilizer use karein."
        )

    if any(word in message for word in ["fertilizer", "urea", "dap", "npk", "khad", "खाद"]):
        return (
            "Fertilizer advice:\n\n"
            "1. Soil test ke according fertilizer use karna best hai.\n"
            "2. Nitrogen ke liye Urea useful hota hai.\n"
            "3. Phosphorus ke liye DAP helpful hota hai.\n"
            "4. Potassium ke liye MOP/Potash use hota hai.\n"
            "5. Exact dose crop aur soil condition par depend karta hai."
        )

    if any(word in message for word in ["pesticide", "spray", "dawa", "keet", "pest", "insect"]):
        return (
            "Pesticide/Spray advice:\n\n"
            "1. Pehle problem identify karein: insect, fungus ya weed.\n"
            "2. Morning ya evening me spray karein.\n"
            "3. Rain aur तेज हवा me spray avoid karein.\n"
            "4. Neem oil aur trap bhi useful ho sakte hain.\n"
            "5. Chemical dose local agriculture expert/KVK se confirm karein."
        )

    if any(word in message for word in ["disease", "leaf", "patti", "spot", "daag", "fungal", "yellow"]):
        return (
            "Crop disease advice:\n\n"
            "1. Infected leaves remove karein.\n"
            "2. Field drainage aur air circulation improve karein.\n"
            "3. Over-irrigation avoid karein.\n"
            "4. Disease Detection module me leaf image upload karein.\n"
            "5. Fungicide/bactericide expert advice ke baad use karein."
        )

    if any(word in message for word in ["soil", "mitti", "ph", "zameen", "fertility"]):
        return (
            "Soil health advice:\n\n"
            "1. Soil test karwana best hai.\n"
            "2. Compost, vermicompost aur green manure use karein.\n"
            "3. Crop rotation follow karein.\n"
            "4. Most crops ke liye pH 6.0 se 7.5 suitable hota hai.\n"
            "5. Waterlogging aur salinity se bachna chahiye."
        )

    if any(word in message for word in ["water", "pani", "irrigation", "sinchai", "drip"]):
        return (
            "Irrigation advice:\n\n"
            "1. Soil moisture check karke irrigation karein.\n"
            "2. Morning ya evening irrigation best hoti hai.\n"
            "3. Waterlogging avoid karein.\n"
            "4. Drip irrigation water saving ke liye helpful hai.\n"
            "5. Rainy weather me irrigation avoid karein."
        )

    return (
        "Main agriculture assistant hoon. 🌱\n\n"
        "Aap crop, fertilizer, pesticide, disease, soil, irrigation, weather, "
        "sowing aur harvesting ke baare me question pooch sakte hain."
    )


def get_krishi_response(user_message):
    """
    Pehle notebook wala Rasa model use karega.
    Agar model available nahi hai, fallback answer dega.
    """

    user_message = str(user_message).strip()

    if not user_message:
        return "Please apna farming question type karein."

    agent = load_rasa_chatbot_model()

    if not agent:
        print("Using fallback because Rasa model is unavailable:", rasa_model_error)
        return fallback_krishi_response(user_message)

    try:
        responses = agent.handle_message(user_message)

        if responses and len(responses) > 0:
            final_replies = []

            for response in responses:
                text = response.get("text", "").strip()

                if text:
                    final_replies.append(text)

            if final_replies:
                return "\n\n".join(final_replies)

        return fallback_krishi_response(user_message)

    except Exception as e:
        print("Rasa prediction error:", e)
        return fallback_krishi_response(user_message)


# =========================
# MAIN ROUTES
# =========================

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not full_name or not email or not password:
            flash("All fields are required.", "danger")
            return redirect(url_for("register"))

        user_data = {
            "full_name": full_name,
            "email": email,
            "password": hash_password(password),
        }

        try:
            users_collection.insert_one(user_data)
            flash("Registration successful. Please login.", "success")
            return redirect(url_for("login"))

        except DuplicateKeyError:
            flash("Email already exists.", "danger")
            return redirect(url_for("register"))

        except Exception as e:
            flash(f"Registration failed: {e}", "danger")
            return redirect(url_for("register"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Email and password are required.", "danger")
            return redirect(url_for("login"))

        user = users_collection.find_one({"email": email})

        if user and verify_password(user["password"], password):
            session["user_id"] = str(user["_id"])
            session["user_name"] = user["full_name"]

            flash("Login successful.", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/dashboard")
@login_required
def dashboard():
    city = os.getenv("DEFAULT_CITY", "Bhopal")
    current_weather = get_current_weather(city)

    user_id = session.get("user_id")

    recent_predictions = list(
        predictions_collection.find({"user_id": user_id})
        .sort("created_at", -1)
        .limit(8)
    )

    total_predictions = predictions_collection.count_documents({"user_id": user_id})

    successful_recommendations = predictions_collection.count_documents(
        {
            "user_id": user_id,
            "status": "success",
        }
    )

    disease_detections = predictions_collection.count_documents(
        {
            "user_id": user_id,
            "prediction_type": "Disease Detection",
        }
    )

    return render_template(
        "dashboard.html",
        user_name=session.get("user_name"),
        total_predictions=total_predictions,
        successful_recommendations=successful_recommendations,
        disease_detections=disease_detections,
        recent_predictions=recent_predictions,
        current_weather=current_weather,
        weather_city=city,
    )


# =========================
# WEATHER ROUTE
# =========================

@app.route("/weather", methods=["GET", "POST"])
@login_required
def weather_prediction():
    prediction = None
    recommendation = None

    city = (
        request.form.get("city")
        or request.args.get("city")
        or os.getenv("DEFAULT_CITY", "Bhopal")
    )
    city = city.strip() if city else "Bhopal"

    current_weather = get_current_weather(city)

    if request.method == "POST":
        temperature = safe_float(request.form.get("temperature"))
        humidity = safe_float(request.form.get("humidity"))
        wind_speed = safe_float(request.form.get("wind_speed"))
        pressure = safe_float(request.form.get("pressure"))
        rainfall = safe_float(request.form.get("rainfall"))
        cloud_cover = request.form.get("cloud_cover", "")

        if rainfall > 20 and humidity > 75 and cloud_cover in ["Cloudy", "Overcast"]:
            prediction = "Rainy"
            recommendation = (
                "Irrigation avoid karein, drainage check karein, aur spray "
                "planning weather clear hone ke baad karein."
            )

        elif temperature > 32 and humidity < 50 and rainfall < 5:
            prediction = "Hot and Dry"
            recommendation = (
                "Field me irrigation schedule maintain karein aur soil moisture "
                "preserve karne ke liye mulching use karein."
            )

        elif cloud_cover == "Clear" and rainfall < 10 and pressure > 1005:
            prediction = "Sunny"
            recommendation = (
                "Sowing, harvesting aur field inspection ke liye weather suitable "
                "ho sakta hai."
            )

        elif humidity > 85 and wind_speed < 10:
            prediction = "Humid"
            recommendation = (
                "Crop disease monitoring badha dein, especially fungal infection "
                "ke chances zyada ho sakte hain."
            )

        else:
            prediction = "Moderate / Normal"
            recommendation = (
                "Normal farming activity continue kar sakte hain, lekin local "
                "condition ke hisab se monitoring zaroor rakhein."
            )

    return render_template(
        "weather.html",
        prediction=prediction,
        recommendation=recommendation,
        current_weather=current_weather,
        city=city,
    )


# =========================
# KRISHI CHATBOT ROUTES
# =========================

@app.route("/krishi-chatbot")
@login_required
def krishi_chatbot():
    return render_template("krishi_chatbot.html")


@app.route("/krishi-chatbot/api", methods=["POST"])
@login_required
def krishi_chatbot_api():
    try:
        data = request.get_json(silent=True) or {}
        user_message = data.get("message", "").strip()

        if not user_message:
            return jsonify(
                {
                    "status": "error",
                    "reply": "Please apna farming question type karein.",
                }
            ), 400

        bot_response = get_krishi_response(user_message)

        return jsonify(
            {
                "status": "success",
                "reply": bot_response,
            }
        )

    except Exception as e:
        return jsonify(
            {
                "status": "error",
                "reply": f"Chatbot error: {str(e)}",
            }
        ), 500


# =========================
# PROFILE / LOGOUT
# =========================

@app.route("/profile")
@login_required
def profile():
    return render_template(
        "profile.html",
        user_name=session.get("user_name"),
    )


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("home"))


# =========================
# ERROR HANDLERS
# =========================

@app.errorhandler(404)
def page_not_found(error):
    return render_template("index.html"), 404


@app.errorhandler(413)
def file_too_large(error):
    flash("Uploaded file is too large. Please upload file below 16 MB.", "danger")
    return redirect(request.referrer or url_for("dashboard"))


@app.errorhandler(500)
def internal_server_error(error):
    flash("Internal server error. Please try again.", "danger")
    return redirect(request.referrer or url_for("home"))


# =========================
# RUN APP
# =========================

if __name__ == "__main__":
    load_rasa_chatbot_model()

    app.run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", 5000)),
        debug=os.getenv("FLASK_DEBUG", "True").lower() == "true",
    )