from flask import Blueprint, render_template, request, jsonify
import requests

chatbot_bp = Blueprint("chatbot", __name__)

@chatbot_bp.route("/chatbot")
def chatbot_page():
    return render_template("chatbot.html")


@chatbot_bp.route("/api/krishi-chat", methods=["POST"])
def krishi_chat():
    try:
        data = request.get_json()
        user_message = data.get("message", "").strip()

        if not user_message:
            return jsonify({
                "success": False,
                "reply": "Please type your farming question."
            })

        prompt = f"""
You are Krishi AI Assistant for Indian farmers.

Answer in simple Hinglish.
Give practical farming help.
Focus only on agriculture topics:
crop recommendation, fertilizer, pesticide, disease, soil, irrigation, weather, rice, wheat, tomato, farming decisions.

If pesticide or chemical dose is asked, give safe general advice and suggest local agriculture expert/KVK.

User question:
{user_message}
"""

        response = requests.post(
            "http://localhost:11434/api/generate",
            json={
                "model": "llama3.2",
                "prompt": prompt,
                "stream": False
            },
            timeout=120
        )

        result = response.json()

        return jsonify({
            "success": True,
            "reply": result.get("response", "Sorry, answer generate nahi ho paya.")
        })

    except requests.exceptions.ConnectionError:
        return jsonify({
            "success": False,
            "reply": "Ollama start nahi hai. Pehle `ollama run llama3.2` run karo."
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "reply": f"Error: {str(e)}"
        })