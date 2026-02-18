from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
import joblib
import numpy as np
import os
import sqlite3

main = Blueprint('main', __name__)

# Load model, encoder, and features
model_dir = os.path.join(os.path.dirname(__file__), 'models')
model = joblib.load(os.path.join(model_dir, 'xgb_modell.pkl'))
label_encoder = joblib.load(os.path.join(model_dir, 'label_encoder.pkl'))
with open(os.path.join(model_dir, 'model_features.txt')) as f:
    model_features = [line.strip() for line in f]

# List for rendering checkboxes
symptom_list = [
    'body ache', 'chills', 'cough', 'fatigue', 'fever', 'headache',
    'nausea', 'runny nose', 'sneezing', 'sore throat', 'vomiting'
]

@main.route('/')
def index():
    return render_template('index.html', symptom_list=symptom_list)

@main.route('/profile')
@login_required
def profile():
    return render_template('profile.html')

@main.route('/predict', methods=['POST'])
@login_required
def predict():
    # Get form inputs
    symptoms_input = request.form.get('symptoms', '')
    checkboxes = request.form.getlist('symptom_checkboxes')
    severity = request.form.get('severity', '').lower()
    duration_days = int(request.form.get('duration_days', 0))
    age_group = request.form.get('age_group', '').lower()
    gender = request.form.get('gender_specific', '').lower()

    # Merge and clean symptom inputs
    selected_symptoms = set([s.strip().lower() for s in symptoms_input.split(',') if s.strip()] + checkboxes)
    input_dict = {feature: 0 for feature in model_features}

    # Set symptoms
    for symptom in selected_symptoms:
        if symptom in input_dict:
            input_dict[symptom] = 1

    # Set other fields
    input_dict['duration_days'] = duration_days
    if f'severity_{severity}' in input_dict:
        input_dict[f'severity_{severity}'] = 1
    if f'age_group_{age_group}' in input_dict:
        input_dict[f'age_group_{age_group}'] = 1
    if f'gender_{gender}' in input_dict:
        input_dict[f'gender_{gender}'] = 1

    # Predict
    input_vector = [input_dict[feature] for feature in model_features]
    y_encoded = model.predict([input_vector])[0]
    predicted_disease = label_encoder.inverse_transform([y_encoded])[0]

    # Fetch details from DB
    conn = sqlite3.connect('database/doctor_lk.db')
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT medications, precautions, side_effects
        FROM symptom_data
        WHERE LOWER(disease) = LOWER(?)
    """, (predicted_disease,))
    result = cursor.fetchone()
    conn.close()

    medications, precautions, side_effects = result if result else ("N/A", "N/A", "N/A")

    return render_template(
        'result.html',
        disease=predicted_disease,
        medications=medications,
        precautions=precautions,
        side_effects=side_effects
    )
