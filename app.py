
import logging
import pickle
from pathlib import Path

import torch
import numpy as np

from flask import Flask, render_template, request, jsonify

from Database import (
    init_db,
    search_doctors,
    get_doctors_by_specialty,
    get_doctor_by_id,
    book_appointment,
    get_appointments_by_email,
    get_all_appointments,
    get_all_specialties
)

from Model import SymptomClassifier


# --------------------------------------------------
# APP CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)

app.config["SECRET_KEY"] = "medibook-secret-key-change-this"

BASE_DIR = Path(__file__).resolve().parent
SAVE_DIR = BASE_DIR / "saved_model"

# Minimum confidence required for ordinary AI recommendations.
# Confidence is measured as a percentage from 0 to 100.
CONFIDENCE_THRESHOLD = 35.0

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# --------------------------------------------------
# AI MODEL GLOBAL VARIABLES
# --------------------------------------------------

ai_model = None
vectorizer = None
label_encoder = None
device = torch.device("cpu")


# --------------------------------------------------
# LOAD AI MODEL
# --------------------------------------------------

def load_ai_model():
    global ai_model, vectorizer, label_encoder

    try:
        vectorizer_path = SAVE_DIR / "vectorizer.pkl"
        encoder_path = SAVE_DIR / "label_encoder.pkl"
        config_path = SAVE_DIR / "model_config.pkl"
        model_path = SAVE_DIR / "symptom_model.pth"

        required_files = [
            vectorizer_path,
            encoder_path,
            config_path,
            model_path
        ]

        for file_path in required_files:
            if not file_path.exists():
                raise FileNotFoundError(
                    f"Required model file not found: {file_path}"
                )

        # Load preprocessing objects and model configuration.
        with open(vectorizer_path, "rb") as file:
            vectorizer = pickle.load(file)

        with open(encoder_path, "rb") as file:
            label_encoder = pickle.load(file)

        with open(config_path, "rb") as file:
            config = pickle.load(file)

        input_dim = config["input_dim"]
        num_classes = config["num_classes"]

        # Create the neural network.
        ai_model = SymptomClassifier(input_dim, num_classes)

        # Load trained model weights.
        try:
            state_dict = torch.load(
                model_path,
                map_location=device,
                weights_only=True
            )
        except TypeError:
            # Compatibility with older PyTorch versions.
            state_dict = torch.load(
                model_path,
                map_location=device
            )

        ai_model.load_state_dict(state_dict)
        ai_model.to(device)
        ai_model.eval()

        logger.info("AI model loaded successfully.")

    except Exception as error:
        ai_model = None
        vectorizer = None
        label_encoder = None

        logger.exception("Could not load AI model: %s", error)


# --------------------------------------------------
# CONDITION-BASED SPECIALTY OVERRIDE
# --------------------------------------------------

def detect_specialty_from_condition(message):
    """
    Detect specific conditions that should bypass
    the seven-class symptom classifier.

    Returns a specialty name or None.
    """

    text = message.lower()

    cancer_keywords = [
        "cancer",
        "tumour",
        "tumor",
        "oncologist",
        "oncology",
        "chemotherapy",
        "radiotherapy"
    ]

    if any(keyword in text for keyword in cancer_keywords):
        return "Oncology"

    return None


# --------------------------------------------------
# PREDICT SPECIALTY USING AI
# --------------------------------------------------

def predict_specialty(message):
    """
    Predict a specialty using the trained symptom classifier.

    Returns:
        specialty_name
        confidence_percentage
    """

    if (
        ai_model is None
        or vectorizer is None
        or label_encoder is None
    ):
        raise RuntimeError(
            "AI model is not loaded. Check the saved_model folder."
        )

    # Convert text into TF-IDF features.
    input_vector = vectorizer.transform([message])

    # Convert sparse matrix to PyTorch tensor.
    input_array = input_vector.toarray()

    input_tensor = torch.tensor(
        input_array,
        dtype=torch.float32
    ).to(device)

    # Make prediction.
    with torch.no_grad():
        outputs = ai_model(input_tensor)

        probabilities = torch.softmax(outputs, dim=1)

        confidence, predicted_class = torch.max(
            probabilities,
            dim=1
        )

    predicted_index = predicted_class.item()

    specialty = label_encoder.inverse_transform(
        [predicted_index]
    )[0]

    # Convert probability into percentage.
    confidence_percentage = round(
        confidence.item() * 100,
        1
    )

    return specialty, confidence_percentage


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# --------------------------------------------------
# GET DOCTORS
# --------------------------------------------------

@app.route("/api/doctors", methods=["GET"])
def api_doctors():

    try:
        specialty = request.args.get("specialty", "").strip()
        location = request.args.get("location", "").strip()
        query = request.args.get("q", "").strip()

        doctors = search_doctors(
            specialty=specialty,
            location=location,
            q=query
        )

        return jsonify({
            "success": True,
            "count": len(doctors),
            "doctors": doctors
        })

    except Exception as error:
        logger.exception("Doctor search failed: %s", error)

        return jsonify({
            "success": False,
            "message": "Unable to retrieve doctors.",
            "doctors": []
        }), 500


# --------------------------------------------------
# AI CHAT / SPECIALTY RECOMMENDATION
# --------------------------------------------------

@app.route("/api/chat", methods=["POST"])
def api_chat():

    data = request.get_json(silent=True) or {}

    message = str(data.get("message", "")).strip()
    location = str(data.get("location", "")).strip()

    if not message:
        return jsonify({
            "success": False,
            "message": "Please enter your symptoms or medical concern.",
            "doctors": []
        }), 400

    if len(message) > 2000:
        return jsonify({
            "success": False,
            "message": "Your message is too long. Please shorten it.",
            "doctors": []
        }), 400

    try:

        # ------------------------------------------
        # CHANGE 1: CONDITION-BASED OVERRIDE
        # ------------------------------------------

        condition_specialty = detect_specialty_from_condition(
            message
        )

        if condition_specialty:

            specialty = condition_specialty

            doctors = get_doctors_by_specialty(
                specialty,
                location
            )

            if doctors:
                response_message = (
                    "You mentioned a cancer-related concern. "
                    "An oncologist is an appropriate specialist "
                    "to discuss cancer evaluation and treatment. "
                    "For lung cancer, care may also involve a "
                    "pulmonologist or thoracic surgeon. "
                    "These are directory suggestions, not a diagnosis."
                )
            else:
                response_message = (
                    "You mentioned a cancer-related concern. "
                    "Oncology is the relevant specialist category, "
                    "but no matching Oncology doctors were found "
                    "in the current directory"
                )

                if location:
                    response_message += (
                        f" for {location}."
                    )
                else:
                    response_message += "."

                response_message += (
                    " Please consult a qualified medical professional."
                )

            return jsonify({
                "success": True,
                "specialty": specialty,
                "confidence": None,
                "location": location,
                "doctors": doctors,
                "message": response_message
            })

        # ------------------------------------------
        # ORDINARY AI SYMPTOM CLASSIFICATION
        # ------------------------------------------

        specialty, confidence = predict_specialty(message)

        # ------------------------------------------
        # CHANGE 2: CONFIDENCE THRESHOLD
        # ------------------------------------------

        if confidence < CONFIDENCE_THRESHOLD:

            return jsonify({
                "success": True,
                "specialty": None,
                "confidence": confidence,
                "location": location,
                "doctors": [],
                "message": (
                    "I couldn't confidently identify the appropriate "
                    "specialty from your description. "
                    "Please describe your symptoms in more detail, "
                    "or search directly by medical specialty. "
                    "This tool does not provide a medical diagnosis."
                )
            })

        # ------------------------------------------
        # FETCH MATCHING DOCTORS
        # ------------------------------------------

        doctors = get_doctors_by_specialty(
            specialty,
            location
        )

        if doctors:
            response_message = (
                f"Based on the symptoms you described, "
                f"the suggested specialty is {specialty}. "
                f"AI confidence score: {confidence}%. "
                f"Here are the matching doctors."
            )
        else:
            response_message = (
                f"The suggested specialty is {specialty} "
                f"(AI confidence: {confidence}%), but no matching "
                f"doctors were found"
            )

            if location:
                response_message += f" in {location}."

            else:
                response_message += " in the current directory."

        return jsonify({
            "success": True,
            "specialty": specialty,
            "confidence": confidence,
            "location": location,
            "doctors": doctors,
            "message": response_message
        })

    except RuntimeError as error:
        logger.error("AI model error: %s", error)

        return jsonify({
            "success": False,
            "message": (
                "The AI recommendation system is currently unavailable. "
                "You can still search doctors directly using the "
                "doctor directory."
            ),
            "doctors": []
        }), 503

    except Exception as error:
        logger.exception("Chat recommendation failed: %s", error)

        return jsonify({
            "success": False,
            "message": "Something went wrong. Please try again.",
            "doctors": []
        }), 500


# --------------------------------------------------
# BOOK APPOINTMENT
# --------------------------------------------------

@app.route("/api/book", methods=["POST"])
def api_book():

    data = request.get_json(silent=True) or {}

    patient_name = str(data.get("patient_name", "")).strip()
    patient_email = str(data.get("patient_email", "")).strip()
    patient_phone = str(data.get("patient_phone", "")).strip()
    appt_date = str(data.get("appt_date", "")).strip()
    appt_time = str(data.get("appt_time", "")).strip()
    reason = str(data.get("reason", "")).strip()

    doctor_id = data.get("doctor_id")

    # Validate required fields.
    if not all([
        patient_name,
        patient_email,
        patient_phone,
        appt_date,
        appt_time,
        doctor_id
    ]):
        return jsonify({
            "success": False,
            "message": "Please fill in all required fields."
        }), 400

    try:
        doctor_id = int(doctor_id)

    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Invalid doctor ID."
        }), 400

    try:

        doctor = get_doctor_by_id(doctor_id)

        if not doctor:
            return jsonify({
                "success": False,
                "message": "Doctor not found."
            }), 404

        appointment_id = book_appointment(
            patient_name,
            patient_email,
            patient_phone,
            doctor_id,
            appt_date,
            appt_time,
            reason
        )

        if not appointment_id:
            return jsonify({
                "success": False,
                "message": "Unable to book appointment."
            }), 500

        return jsonify({
            "success": True,
            "message": "Appointment booked successfully!",
            "appt_id": appointment_id,
            "doctor": doctor
        })

    except Exception as error:
        logger.exception("Appointment booking failed: %s", error)

        return jsonify({
            "success": False,
            "message": "An error occurred while booking the appointment."
        }), 500


# --------------------------------------------------
# GET ALL APPOINTMENTS
# --------------------------------------------------

@app.route("/api/all-appointments", methods=["GET"])
def api_all_appointments():

    try:
        appointments = get_all_appointments()

        return jsonify({
            "success": True,
            "appointments": appointments
        })

    except Exception as error:
        logger.exception("Could not retrieve appointments: %s", error)

        return jsonify({
            "success": False,
            "appointments": [],
            "message": "Unable to retrieve appointments."
        }), 500


# --------------------------------------------------
# GET APPOINTMENTS BY PATIENT EMAIL
# --------------------------------------------------

@app.route("/api/my-appointments", methods=["GET"])
def api_my_appointments():

    email = request.args.get("email", "").strip()

    if not email:
        return jsonify({
            "success": False,
            "message": "Please provide your email address.",
            "appointments": []
        }), 400

    try:
        appointments = get_appointments_by_email(email)

        return jsonify({
            "success": True,
            "appointments": appointments
        })

    except Exception as error:
        logger.exception("Could not retrieve patient appointments: %s", error)

        return jsonify({
            "success": False,
            "appointments": [],
            "message": "Unable to retrieve your appointments."
        }), 500


# --------------------------------------------------
# GET AVAILABLE SPECIALTIES
# --------------------------------------------------

@app.route("/api/specialties", methods=["GET"])
def api_specialties():

    try:
        specialties = get_all_specialties()

        return jsonify({
            "success": True,
            "specialties": specialties
        })

    except Exception as error:
        logger.exception("Could not retrieve specialties: %s", error)

        return jsonify({
            "success": False,
            "specialties": [],
            "message": "Unable to retrieve specialties."
        }), 500


# --------------------------------------------------
# START APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    init_db()

    load_ai_model()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
