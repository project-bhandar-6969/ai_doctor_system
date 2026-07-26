import os
import pickle
import torch
import numpy as np
from flask import Flask, render_template, request, jsonify
from Database import init_db, get_all_doctors, get_doctors_by_specialty, \
                     get_doctor_by_id, book_appointment, \
                     get_appointments_by_email, get_all_appointments
from Model import SymptomClassifier

app = Flask(__name__)
app.config["SECRET_KEY"] = "clinic_secret_key_2024"

SAVE_DIR = "saved_model"

ai_model     = None
vectorizer   = None
label_encoder = None

def load_ai_model():
    global ai_model, vectorizer, label_encoder
    try:
        with open(os.path.join(SAVE_DIR, "vectorizer.pkl"), "rb") as f:
            vectorizer = pickle.load(f)
        with open(os.path.join(SAVE_DIR, "label_encoder.pkl"), "rb") as f:
            label_encoder = pickle.load(f)
        with open(os.path.join(SAVE_DIR, "model_config.pkl"), "rb") as f:
            config = pickle.load(f)

        ai_model = SymptomClassifier(config["input_dim"], config["num_classes"])
        ai_model.load_state_dict(
            torch.load(os.path.join(SAVE_DIR, "symptom_model.pth"),
                       map_location=torch.device("cpu"))
        )
        ai_model.eval()
        print("[AI] Model loaded successfully.")
    except FileNotFoundError:
        print("[AI] WARNING: No trained model found. Run 'python training.py' first.")


def predict_specialty(symptom_text: str):
    if ai_model is None:
        return "General Medicine", 0.0

    features = vectorizer.transform([symptom_text]).toarray().astype(np.float32)
    tensor   = torch.tensor(features)

    with torch.no_grad():
        output      = ai_model(tensor)
        probs       = torch.softmax(output, dim=1)
        confidence, predicted = torch.max(probs, 1)

    specialty   = label_encoder.inverse_transform(predicted.numpy())[0]
    conf_pct    = round(confidence.item() * 100, 1)
    return specialty, conf_pct


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/doctors", methods=["GET"])
def api_doctors():
    specialty = request.args.get("specialty", "").strip()
    if specialty:
        doctors = get_doctors_by_specialty(specialty)
    else:
        doctors = get_all_doctors()
    return jsonify({"success": True, "doctors": doctors})


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data    = request.get_json()
    message = data.get("message", "").strip()

    if not message:
        return jsonify({"success": False, "error": "Please describe your symptoms."})

    specialty, confidence = predict_specialty(message)
    doctors   = get_doctors_by_specialty(specialty)

    response_text = (
        f"Based on your symptoms, I recommend seeing a <strong>{specialty}</strong> specialist "
        f"(confidence: {confidence}%). Here are available doctors:"
    )

    return jsonify({
        "success"   : True,
        "message"   : response_text,
        "specialty" : specialty,
        "confidence": confidence,
        "doctors"   : doctors
    })


@app.route("/api/book", methods=["POST"])
def api_book():
    data = request.get_json()
    required = ["patient_name", "patient_email", "doctor_id", "appt_date", "appt_time"]

    # 1. Check for missing fields
    for field in required:
        if not data.get(field):
            return jsonify({"success": False, "error": f"Missing field: {field}"})

    # 2. Safely validate and convert doctor_id
    try:
        valid_doctor_id = int(data["doctor_id"])
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Invalid doctor ID. It must be a valid number."})

    # 3. Verify the doctor exists
    doctor = get_doctor_by_id(valid_doctor_id)
    if not doctor:
        return jsonify({"success": False, "error": "Doctor not found."})

    # 4. Book the appointment using the validated ID
    appt_id = book_appointment(
        patient_name=data["patient_name"],
        patient_email=data["patient_email"],
        patient_phone=data.get("patient_phone", ""),
        doctor_id=valid_doctor_id,
        appt_date=data["appt_date"],
        appt_time=data["appt_time"],
        reason=data.get("reason", "")
    )

    return jsonify({
        "success": True,
        "message": f"Appointment booked with {doctor['name']} on {data['appt_date']} at {data['appt_time']}.",
        "appt_id": appt_id,
        "doctor_name": doctor["name"],
        "specialty": doctor["specialty"]
    })

@app.route("/api/all-appointments", methods=["GET"])
def api_all_appointments():
    appointments = get_all_appointments()
    return jsonify({"success": True, "appointments": appointments})


@app.route("/api/my-appointments", methods=["GET"])
def api_my_appointments():
    email = request.args.get("email", "").strip()
    if not email:
        return jsonify({"success": False, "error": "Email is required."})
    appointments = get_appointments_by_email(email)
    return jsonify({"success": True, "appointments": appointments})


@app.route("/api/specialties", methods=["GET"])
def api_specialties():
    specialties = [
        {"name": "Cardiology",       "icon": "❤️",  "desc": "Heart & Blood Vessels"},
        {"name": "Neurology",        "icon": "🧠",  "desc": "Brain & Nervous System"},
        {"name": "Orthopedics",      "icon": "🦴",  "desc": "Bones & Joints"},
        {"name": "Dermatology",      "icon": "🩹",  "desc": "Skin, Hair & Nails"},
        {"name": "Gastroenterology", "icon": "🫁",  "desc": "Digestive System"},
        {"name": "General Medicine", "icon": "🩺",  "desc": "General Health & Wellness"},
        {"name": "Psychiatry",       "icon": "💬",  "desc": "Mental Health"},
    ]
    return jsonify({"success": True, "specialties": specialties})


if __name__ == "__main__":
    init_db()
    load_ai_model()
    app.run(debug=True, port=5000)