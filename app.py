from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import date
from groq import Groq
from config import GROQ_API_KEY

# ── App & DB setup ──────────────────────────────────────────
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///patients.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# ── Groq AI Client ──────────────────────────────────────────
client = Groq(api_key=GROQ_API_KEY)

# ── Database Model ──────────────────────────────────────────
class Patient(db.Model):
    id          = db.Column(db.Integer, primary_key=True)
    full_name   = db.Column(db.String(100), nullable=False)
    dob         = db.Column(db.String(20),  nullable=False)
    email       = db.Column(db.String(120), nullable=False)
    glucose     = db.Column(db.Float,       nullable=False)
    haemoglobin = db.Column(db.Float,       nullable=False)
    cholesterol = db.Column(db.Float,       nullable=False)
    remarks     = db.Column(db.Text,        default="")

# ── Helper: Get AI Prediction ───────────────────────────────
def get_health_prediction(glucose, haemoglobin, cholesterol):
    prompt = f"""You are a medical AI assistant. Based on the following 
    blood test results, provide a brief health prediction in 2-3 sentences 
    mentioning possible health risks or conditions. Be informative but not alarming.

    Blood Test Results:
    - Glucose: {glucose} mg/dL
    - Haemoglobin: {haemoglobin} g/dL
    - Cholesterol: {cholesterol} mg/dL

    Provide a concise health prediction:"""
    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=150
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"ERROR: {str(e)}"

# ── Routes ───────────────────────────────────────────────────

@app.route('/')
def index():
    patients = Patient.query.all()
    return render_template('index.html', patients=patients)

@app.route('/add', methods=['GET', 'POST'])
def add_patient():
    error = None
    if request.method == 'POST':
        full_name   = request.form['full_name'].strip()
        dob         = request.form['dob']
        email       = request.form['email'].strip()
        glucose     = request.form['glucose']
        haemoglobin = request.form['haemoglobin']
        cholesterol = request.form['cholesterol']

        if not full_name or not dob or not email:
            error = "All fields are required."
        elif '@' not in email or '.' not in email:
            error = "Please enter a valid email address."
        elif dob >= str(date.today()):
            error = "Date of birth cannot be a future date."
        else:
            try:
                glucose     = float(glucose)
                haemoglobin = float(haemoglobin)
                cholesterol = float(cholesterol)
            except ValueError:
                error = "Glucose, Haemoglobin and Cholesterol must be numeric values."

        if not error:
            remarks = get_health_prediction(glucose, haemoglobin, cholesterol)
            new_patient = Patient(
                full_name=full_name, dob=dob, email=email,
                glucose=glucose, haemoglobin=haemoglobin,
                cholesterol=cholesterol, remarks=remarks
            )
            db.session.add(new_patient)
            db.session.commit()
            return redirect(url_for('index'))

    return render_template('add.html', error=error)

@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_patient(id):
    patient = Patient.query.get_or_404(id)
    error = None
    if request.method == 'POST':
        full_name   = request.form['full_name'].strip()
        dob         = request.form['dob']
        email       = request.form['email'].strip()
        glucose     = request.form['glucose']
        haemoglobin = request.form['haemoglobin']
        cholesterol = request.form['cholesterol']

        if not full_name or not dob or not email:
            error = "All fields are required."
        elif '@' not in email or '.' not in email:
            error = "Please enter a valid email address."
        elif dob >= str(date.today()):
            error = "Date of birth cannot be a future date."
        else:
            try:
                glucose     = float(glucose)
                haemoglobin = float(haemoglobin)
                cholesterol = float(cholesterol)
            except ValueError:
                error = "Glucose, Haemoglobin and Cholesterol must be numeric values."

        if not error:
            patient.full_name   = full_name
            patient.dob         = dob
            patient.email       = email
            patient.glucose     = glucose
            patient.haemoglobin = haemoglobin
            patient.cholesterol = cholesterol
            patient.remarks     = get_health_prediction(glucose, haemoglobin, cholesterol)
            db.session.commit()
            return redirect(url_for('index'))

    return render_template('edit.html', patient=patient, error=error)

@app.route('/delete/<int:id>')
def delete_patient(id):
    patient = Patient.query.get_or_404(id)
    db.session.delete(patient)
    db.session.commit()
    return redirect(url_for('index'))

# ── Run App ──────────────────────────────────────────────────
if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)