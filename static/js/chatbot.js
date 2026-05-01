/* ================= KRISHI ASSISTANT WITH NOTEBOOK RASA MODEL ================= */

const chatForm = document.getElementById("chatForm");
const userMessageInput = document.getElementById("userMessage");
const chatMessages = document.getElementById("chatMessages");
const typingBox = document.getElementById("typingBox");
const voiceBtn = document.getElementById("voiceBtn");

const CHAT_API_URL = "/krishi-chatbot/api";

if (chatForm) {
  chatForm.addEventListener("submit", async function (e) {
    e.preventDefault();

    const userText = userMessageInput.value.trim();

    if (!userText) return;

    addMessage(userText, "user");
    userMessageInput.value = "";

    showTyping();

    try {
      const response = await fetch(CHAT_API_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: userText,
        }),
      });

      const data = await response.json();

      hideTyping();

      if (data && data.reply) {
        addMessage(data.reply, "bot");
      } else {
        addMessage(
          "Sorry, answer generate nahi ho paya. Please dobara try karein.",
          "bot",
        );
      }
    } catch (error) {
      hideTyping();

      addMessage(
        "Server connect nahi ho raha. Flask app run hai ya nahi check karein.",
        "bot",
      );

      console.error("Chatbot API Error:", error);
    }
  });
}

function addMessage(text, sender) {
  const message = document.createElement("div");
  message.classList.add("message");

  if (sender === "user") {
    message.classList.add("user-message");
  } else {
    message.classList.add("bot-message");
  }

  const avatar = document.createElement("div");
  avatar.classList.add("message-avatar");
  avatar.textContent = sender === "user" ? "👨‍🌾" : "🤖";

  const content = document.createElement("div");
  content.classList.add("message-content");

  const paragraph = document.createElement("p");
  paragraph.textContent = text;

  const time = document.createElement("span");
  time.classList.add("message-time");
  time.textContent = getCurrentTime();

  content.appendChild(paragraph);
  content.appendChild(time);

  message.appendChild(avatar);
  message.appendChild(content);

  chatMessages.appendChild(message);
  scrollToBottom();
}

function sendQuickQuestion(question) {
  if (!userMessageInput || !chatForm) return;

  userMessageInput.value = question;
  chatForm.dispatchEvent(new Event("submit"));
}

function clearChat() {
  if (!chatMessages) return;

  chatMessages.innerHTML = `
    <div class="message bot-message">
      <div class="message-avatar">🤖</div>
      <div class="message-content">
        <p>
          Chat clear ho gaya. Namaste किसान मित्र! 🌱 Aap crop,
          fertilizer, disease, soil, irrigation, pesticide ya weather ke baare me pooch sakte hain.
        </p>
        <span class="message-time">Now</span>
      </div>
    </div>
  `;
}

function showTyping() {
  if (!typingBox) return;

  typingBox.classList.add("active");
  scrollToBottom();
}

function hideTyping() {
  if (!typingBox) return;

  typingBox.classList.remove("active");
}

function scrollToBottom() {
  if (!chatMessages) return;

  setTimeout(() => {
    chatMessages.scrollTop = chatMessages.scrollHeight;
  }, 50);
}

function getCurrentTime() {
  const now = new Date();

  let hours = now.getHours();
  let minutes = now.getMinutes();

  const ampm = hours >= 12 ? "PM" : "AM";

  hours = hours % 12;
  hours = hours ? hours : 12;

  minutes = minutes < 10 ? "0" + minutes : minutes;

  return `${hours}:${minutes} ${ampm}`;
}

/* ================= VOICE ASSISTANT ================= */

let recognition;

if ("webkitSpeechRecognition" in window || "SpeechRecognition" in window) {
  const SpeechRecognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;

  recognition = new SpeechRecognition();
  recognition.lang = "en-IN";
  recognition.continuous = false;
  recognition.interimResults = false;

  recognition.onstart = function () {
    if (!voiceBtn) return;

    voiceBtn.classList.add("listening");
    voiceBtn.textContent = "🎧";
  };

  recognition.onresult = function (event) {
    const transcript = event.results[0][0].transcript;

    if (userMessageInput) {
      userMessageInput.value = transcript;
      userMessageInput.focus();
    }
  };

  recognition.onerror = function () {
    addMessage(
      "Voice input me problem aa rahi hai. Please manually type karke try karein.",
      "bot",
    );
  };

  recognition.onend = function () {
    if (!voiceBtn) return;

    voiceBtn.classList.remove("listening");
    voiceBtn.textContent = "🎙️";
  };
} else {
  if (voiceBtn) {
    voiceBtn.title = "Voice assistant not supported in this browser";
  }
}

if (voiceBtn) {
  voiceBtn.addEventListener("click", function () {
    if (recognition) {
      recognition.start();
    } else {
      addMessage(
        "Aapke browser me voice assistant support nahi hai. Chrome browser use karein.",
        "bot",
      );
    }
  });
}
