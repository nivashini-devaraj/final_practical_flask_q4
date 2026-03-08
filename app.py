from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from datetime import datetime, date
from functools import wraps

app = Flask(__name__)
app.secret_key = "clinic_secret_key"

# -----------------------------
# Database config
# -----------------------------
app.config["SQLALCHEMY_DATABASE_URI"] = "mysql+pymysql://devuser:Dev%401235@localhost:3306/clinic_booking_db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# -----------------------------
# Mail config (Gmail)
# -----------------------------
app.config["MAIL_SERVER"] = "smtp.gmail.com"
app.config["MAIL_PORT"] = 587
app.config["MAIL_USE_TLS"] = True
app.config["MAIL_USERNAME"] = "nivashini392@gmail.com"
app.config["MAIL_PASSWORD"] =  "cskltguaorojuiji"
app.config["MAIL_DEFAULT_SENDER"] = "nivashini392@gmail.com"
   
db = SQLAlchemy(app)
mail = Mail(app)

# -----------------------------
# Models
# -----------------------------
class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)

    appointments = db.relationship("Appointment", backref="patient", lazy=True)


class Doctor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)

    slots = db.relationship("Slot", backref="doctor", lazy=True)
    appointments = db.relationship("Appointment", backref="doctor", lazy=True)


class Slot(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor.id"), nullable=False)
    slot_date = db.Column(db.Date, nullable=False)
    slot_time = db.Column(db.String(20), nullable=False)
    is_booked = db.Column(db.Boolean, default=False)


class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctor.id"), nullable=False)
    slot_id = db.Column(db.Integer, db.ForeignKey("slot.id"), nullable=False, unique=True)

    reason = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(20), default="Booked")
    reminder_sent = db.Column(db.Boolean, default=False)

    slot = db.relationship("Slot", backref="appointment", uselist=False)


# -----------------------------
# Sample data
# -----------------------------
def insert_sample_data():
    if Doctor.query.count() == 0:
        d1 = Doctor(
            name="Dr. Arun Kumar",
            specialization="Cardiologist",
            email="doctor1@gmail.com",
            password="1234"
        )
        d2 = Doctor(
            name="Dr. Meena Ravi",
            specialization="Dermatologist",
            email="doctor2@gmail.com",
            password="1234"
        )

        db.session.add_all([d1, d2])
        db.session.commit()

    if Patient.query.count() == 0:
        p1 = Patient(
            name="Nivashini",
            email="nivashini392@gmail.com",
            password="1234"
        )
        p2 = Patient(
            name="Kaviya",
            email="patient2@gmail.com",
            password="1234"
        )

        db.session.add_all([p1, p2])
        db.session.commit()


# -----------------------------
# Role decorators
# -----------------------------
def patient_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "patient_id" not in session:
            flash("Please login as patient first.", "danger")
            return redirect(url_for("patient_login"))
        return f(*args, **kwargs)
    return decorated_function


def doctor_login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "doctor_id" not in session:
            flash("Please login as doctor first.", "danger")
            return redirect(url_for("doctor_login"))
        return f(*args, **kwargs)
    return decorated_function


# -----------------------------
# Home
# -----------------------------
@app.route("/")
def home():
    return render_template("home.html")


# -----------------------------
# Patient login
# -----------------------------
@app.route("/patient/login", methods=["GET", "POST"])
def patient_login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        patient = Patient.query.filter_by(email=email, password=password).first()

        if patient:
            session.clear()
            session["patient_id"] = patient.id
            session["patient_name"] = patient.name
            session["role"] = "patient"
            flash("Patient login successful.", "success")
            return redirect(url_for("patient_dashboard"))
        else:
            flash("Invalid patient credentials.", "danger")

    return render_template("patient_login.html")


# -----------------------------
# Doctor login
# -----------------------------
@app.route("/doctor/login", methods=["GET", "POST"])
def doctor_login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        doctor = Doctor.query.filter_by(email=email, password=password).first()

        if doctor:
            session.clear()
            session["doctor_id"] = doctor.id
            session["doctor_name"] = doctor.name
            session["role"] = "doctor"
            flash("Doctor login successful.", "success")
            return redirect(url_for("doctor_dashboard"))
        else:
            flash("Invalid doctor credentials.", "danger")

    return render_template("doctor_login.html")


# -----------------------------
# Logout
# -----------------------------
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("home"))


# -----------------------------
# Patient dashboard / booking
# -----------------------------
@app.route("/patient/dashboard", methods=["GET", "POST"])
@patient_login_required
def patient_dashboard():
    patient_id = session["patient_id"]

    if request.method == "POST":
        slot_id = request.form["slot_id"]
        reason = request.form["reason"]

        slot = Slot.query.get(slot_id)

        if not slot:
            flash("Slot not found.", "danger")
            return redirect(url_for("patient_dashboard"))

        if slot.is_booked:
            flash("This slot is already booked.", "danger")
            return redirect(url_for("patient_dashboard"))

        appointment = Appointment(
            patient_id=patient_id,
            doctor_id=slot.doctor_id,
            slot_id=slot.id,
            reason=reason,
            status="Booked",
            reminder_sent=False
        )

        slot.is_booked = True
        db.session.add(appointment)
        db.session.commit()

        flash("Appointment booked successfully.", "success")
        return redirect(url_for("patient_dashboard"))

    today = date.today()

    available_slots = (
        Slot.query
        .filter(Slot.is_booked == False, Slot.slot_date >= today)
        .order_by(Slot.slot_date, Slot.slot_time)
        .all()
    )

    my_appointments = (
        Appointment.query
        .filter_by(patient_id=patient_id)
        .join(Slot, Appointment.slot_id == Slot.id)
        .order_by(Slot.slot_date, Slot.slot_time)
        .all()
    )

    return render_template(
        "patient_dashboard.html",
        available_slots=available_slots,
        my_appointments=my_appointments
    )


# -----------------------------
# Doctor dashboard
# -----------------------------
@app.route("/doctor/dashboard")
@doctor_login_required
def doctor_dashboard():
    doctor_id = session["doctor_id"]

    free_slots = (
        Slot.query
        .filter_by(doctor_id=doctor_id, is_booked=False)
        .order_by(Slot.slot_date, Slot.slot_time)
        .all()
    )

    appointments = (
        Appointment.query
        .filter_by(doctor_id=doctor_id)
        .join(Slot, Appointment.slot_id == Slot.id)
        .order_by(Slot.slot_date, Slot.slot_time)
        .all()
    )

    return render_template(
        "doctor_dashboard.html",
        free_slots=free_slots,
        appointments=appointments
    )


# -----------------------------
# Add slot
# -----------------------------
@app.route("/doctor/add-slot", methods=["POST"])
@doctor_login_required
def add_slot():
    doctor_id = session["doctor_id"]
    slot_date = request.form["slot_date"]
    slot_time = request.form["slot_time"]

    try:
        new_slot = Slot(
            doctor_id=doctor_id,
            slot_date=datetime.strptime(slot_date, "%Y-%m-%d").date(),
            slot_time=slot_time,
            is_booked=False
        )
        db.session.add(new_slot)
        db.session.commit()
        flash("Slot added successfully.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error adding slot: {str(e)}", "danger")

    return redirect(url_for("doctor_dashboard"))


# -----------------------------
# Delete slot
# -----------------------------
@app.route("/doctor/delete-slot/<int:slot_id>")
@doctor_login_required
def delete_slot(slot_id):
    doctor_id = session["doctor_id"]
    slot = Slot.query.filter_by(id=slot_id, doctor_id=doctor_id).first_or_404()

    if slot.is_booked:
        flash("Booked slot cannot be deleted.", "danger")
        return redirect(url_for("doctor_dashboard"))

    db.session.delete(slot)
    db.session.commit()
    flash("Slot deleted successfully.", "success")
    return redirect(url_for("doctor_dashboard"))


# -----------------------------
# Update appointment status
# -----------------------------
@app.route("/doctor/update-status/<int:appointment_id>/<string:new_status>")
@doctor_login_required
def update_status(appointment_id, new_status):
    doctor_id = session["doctor_id"]
    appointment = Appointment.query.filter_by(id=appointment_id, doctor_id=doctor_id).first_or_404()

    if new_status in ["Booked", "Completed", "Cancelled"]:
        appointment.status = new_status
        db.session.commit()
        flash("Appointment status updated.", "success")
    else:
        flash("Invalid status.", "danger")

    return redirect(url_for("doctor_dashboard"))


# -----------------------------
# Send email reminder
# -----------------------------
@app.route("/doctor/send-reminder/<int:appointment_id>")
@doctor_login_required
def send_reminder(appointment_id):
    doctor_id = session["doctor_id"]
    appointment = Appointment.query.filter_by(id=appointment_id, doctor_id=doctor_id).first_or_404()

    try:
        msg = Message(
            subject="Clinic Appointment Reminder",
            recipients=[appointment.patient.email]
        )

        msg.body = f"""
Hello {appointment.patient.name},

This is a reminder for your appointment.

Doctor: {appointment.doctor.name}
Specialization: {appointment.doctor.specialization}
Date: {appointment.slot.slot_date}
Time: {appointment.slot.slot_time}
Reason: {appointment.reason}
Status: {appointment.status}

Please be available on time.

Thank you,
Clinic Team
"""

        mail.send(msg)

        appointment.reminder_sent = True
        db.session.commit()

        flash("Reminder email sent successfully.", "success")

    except Exception as e:
        flash(f"Email sending failed: {str(e)}", "danger")

    return redirect(url_for("doctor_dashboard"))


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        insert_sample_data()

    app.run(debug=True)