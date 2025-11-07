from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session,
    jsonify,
    send_file,
)
from database import DatabaseManager
import cv2
import os
from datetime import datetime, date
import json
import random
from flask_mail import Mail, Message
import numpy as np
import face_recognition
from PIL import Image, ImageDraw, ImageFont
from io import BytesIO
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

try:
    from deepface import DeepFace

    DEEPFACE_AVAILABLE = True
except ImportError:
    DEEPFACE_AVAILABLE = False
    print("Warning: DeepFace not available. Anti-spoofing features will be disabled.")


app = Flask(__name__)
# Load secret key from environment variable, fallback to random if not set
app.secret_key = os.getenv("FLASK_SECRET_KEY", os.urandom(24).hex())

# Email configuration from environment variables
app.config["MAIL_SERVER"] = os.getenv("MAIL_SERVER", "smtp.gmail.com")
app.config["MAIL_PORT"] = int(os.getenv("MAIL_PORT", "587"))
app.config["MAIL_USE_TLS"] = os.getenv("MAIL_USE_TLS", "True").lower() == "true"
app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME", "")
app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD", "")
mail = Mail(app)


# Initialize database
db = DatabaseManager()


def login_required(f):
    """Decorator to require login for certain routes"""

    def decorated_function(*args, **kwargs):
        if "faculty_id" not in session:
            flash("Please login to access this page.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)

    decorated_function.__name__ = f.__name__
    return decorated_function


@app.route("/")
def home():
    """Homepage route"""
    return render_template("home.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Login page route"""
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        # Verify faculty credentials
        faculty_data = db.verify_faculty_login(email, password)

        if faculty_data:
            # Store faculty info in session
            session["faculty_id"] = faculty_data["faculty_id"]
            session["faculty_name"] = faculty_data["full_name"]
            session["faculty_email"] = faculty_data["email"]
            session["employee_id"] = faculty_data["employee_id"]
            session["department"] = faculty_data["department"]

            flash("Login successful! Welcome back!", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Invalid email or password. Please try again.", "error")

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register page route"""
    if request.method == "POST":
        full_name = request.form["full_name"]
        email = request.form["email"]
        employee_id = request.form["employee_id"]
        department = request.form["department"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        # Basic validation
        if password != confirm_password:
            flash("Passwords do not match!", "error")
            return render_template("register.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters long!", "error")
            return render_template("register.html")

        # Insert faculty into database
        faculty_id = db.insert_faculty(
            full_name, email, employee_id, department, password
        )

        if faculty_id:
            flash(
                "Registration successful! Please login with your credentials.",
                "success",
            )
            return redirect(url_for("login"))
        else:
            flash(
                "Registration failed. Email or Employee ID might already exist.",
                "error",
            )

    return render_template("register.html")


@app.route("/dashboard")
@login_required
def dashboard():
    """Faculty dashboard - requires login"""
    # Get faculty statistics
    stats = db.get_faculty_stats(session["faculty_id"])
    return render_template("dashboard.html", stats=stats)


@app.route("/classes")
@login_required
def view_classes():
    """View all classes"""
    classes = db.get_faculty_classes(session["faculty_id"])
    today_classes = db.get_today_classes(session["faculty_id"])
    return render_template("classes.html", classes=classes, today_classes=today_classes)


@app.route("/add-class", methods=["GET", "POST"])
@login_required
def add_class():
    """Add new class"""
    if request.method == "POST":
        class_name = request.form["class_name"]
        subject_code = request.form["subject_code"]
        academic_year = request.form["academic_year"]

        schedule_json = request.form.get("schedule", "{}")  # This is a JSON string
        try:
            schedule_data = json.loads(schedule_json)
        except json.JSONDecodeError:
            schedule_data = {}

        class_id = db.create_class(
            session["faculty_id"],
            class_name,
            subject_code,
            academic_year,
            schedule_data,
        )

        if class_id:
            flash("Class created successfully!", "success")
            return redirect(url_for("view_classes"))
        else:
            flash("Failed to create class. Please try again.", "error")

    return render_template("add_class.html")


# @app.route("/class/<int:class_id>")
# @login_required
# def class_details(class_id):
#     """View class details and students"""
#     class_data = db.get_class_details(class_id, session["faculty_id"])
#     if not class_data:
#         flash("Class not found or access denied.", "error")
#         return redirect(url_for("view_classes"))


#     students = db.get_class_students(class_id)
#     return render_template(
#         "class_details.html", class_data=class_data, students=students
#     )
@app.route("/class/<int:class_id>")
@login_required
def class_details(class_id):
    class_data = db.get_class_details(class_id, session["faculty_id"])
    if not class_data:
        flash("Class not found or access denied.", "error")
        return redirect(url_for("view_classes"))

    students = db.get_class_students(class_id)

    return render_template(
        "class_details.html", class_data=class_data, students=students
    )


@app.route("/add-student/<int:class_id>", methods=["GET", "POST"])
@login_required
def add_student_to_class(class_id):
    """Add student to specific class"""
    class_data = db.get_class_details(class_id, session["faculty_id"])
    if not class_data:
        flash("Class not found or access denied.", "error")
        return redirect(url_for("view_classes"))

    if request.method == "POST":
        student_roll_no = request.form["student_roll_no"]

        # Check if student exists
        existing_student = db.get_student_by_roll_no(student_roll_no)

        if existing_student:
            # Student exists, just add to class
            success = db.enroll_student_to_class(
                class_id, existing_student["student_id"], session["faculty_id"]
            )
            if success:
                flash(
                    f'Student {existing_student["full_name"]} added to class successfully!',
                    "success",
                )
            else:
                flash(
                    "Student is already enrolled in this class or enrollment failed.",
                    "error",
                )
        else:
            # New student, need full details
            full_name = request.form["full_name"]
            email = request.form.get("email", "")
            department = request.form.get("department", "")
            year_of_study = request.form.get("year_of_study", None)
            phone_number = request.form.get("phone_number", "")

            # Create student first
            student_id = db.insert_student(
                student_roll_no,
                full_name,
                email,
                department,
                year_of_study,
                phone_number,
            )
            if student_id:
                # Then enroll in class
                success = db.enroll_student_to_class(
                    class_id, student_id, session["faculty_id"]
                )
                if success:
                    flash(
                        f"New student {full_name} created and added to class!",
                        "success",
                    )
                else:
                    flash("Student created but enrollment failed.", "error")
            else:
                flash(
                    "Failed to create student. Roll number might already exist.",
                    "error",
                )

        return redirect(url_for("class_details", class_id=class_id))

    return render_template("add_student.html", class_data=class_data)


@app.route("/check-student/<roll_no>")
@login_required
def check_student_exists(roll_no):
    """API endpoint to check if student exists"""
    student = db.get_student_by_roll_no(roll_no)
    return jsonify(
        {"exists": student is not None, "student": student if student else None}
    )


@app.route("/remove-student/<int:class_id>/<int:student_id>")
@login_required
def remove_student_from_class(class_id, student_id):
    """Remove student from class (soft delete)"""
    success = db.remove_student_from_class(class_id, student_id)
    if success:
        flash("Student removed from class successfully!", "success")
    else:
        flash("Failed to remove student from class.", "error")

    return redirect(url_for("class_details", class_id=class_id))


@app.route("/reports")
@login_required
def reports():
    """Reports dashboard"""
    faculty_stats = db.get_detailed_faculty_stats(session["faculty_id"])
    all_student_ids = set()
    for cls in faculty_stats["class_summary"]:
        all_student_ids.update(cls.get("student_ids", []))

    # Store unique student count
    faculty_stats["unique_student_count"] = len(all_student_ids)
    print(faculty_stats)
    return render_template("reports.html", stats=faculty_stats)


# @app.route("/attendance/<int:class_id>")
# @login_required
# def attendance_page(class_id):
#     """Attendance page for specific class"""
#     class_data = db.get_class_details(class_id, session["faculty_id"])
#     if not class_data:
#         flash("Class not found or access denied.", "error")
#         return redirect(url_for("view_classes"))

#     students = db.get_class_students(class_id)
#     return render_template(
#         "attendance.html",
#         class_data=class_data,
#         students=students,
#         today=datetime.now(),
#     )


@app.route("/take_attendance/<int:class_id>")
@login_required
def take_attendance(class_id):
    """Start face recognition with anti-spoofing and mark attendance"""
    class_data = db.get_class_details(class_id, session["faculty_id"])
    if not class_data:
        flash("Class not found or access denied.", "error")
        return redirect(url_for("view_classes"))

    students = db.get_class_students(class_id)

    encodeListKnown = []
    studentIds = []

    # Load student images
    for student in students:
        student_id = student["student_id"]
        folder = os.path.join("data", "student_images", f"student-{student_id}")
        if os.path.exists(folder):
            for file in os.listdir(folder):
                img_path = os.path.join(folder, file)
                img = cv2.imread(img_path)
                if img is not None:
                    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                    encodes = face_recognition.face_encodings(img)
                    if len(encodes) > 0:
                        encodeListKnown.append(encodes[0])
                        studentIds.append(student_id)

    # Pre-load DeepFace models for anti-spoofing (if available)
    if DEEPFACE_AVAILABLE:
        print("Loading DeepFace models for anti-spoofing...")
        try:
            dummy_frame = np.zeros((100, 100, 3), dtype=np.uint8)
            DeepFace.extract_faces(
                dummy_frame, anti_spoofing=True, enforce_detection=False
            )
            print("DeepFace models loaded successfully.")
        except Exception as e:
            print(f"Warning: Could not pre-load DeepFace models: {e}")

    # Start camera
    cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cv2.namedWindow("Attendance - Press 'q' to quit", cv2.WINDOW_NORMAL)
    cv2.setWindowProperty("Attendance - Press 'q' to quit", cv2.WND_PROP_TOPMOST, 1)

    frame_count = 0
    analysis_interval = 5  # Analyze every 5 frames for performance
    last_results = []
    last_analysis_time = datetime.now()

    # Track already marked students to avoid duplicate marking
    marked_students_today = set()

    while True:
        success, img = cap.read()
        if not success:
            break

        frame_count += 1
        current_time = datetime.now()

        # Perform DeepFace anti-spoofing check on intervals
        if DEEPFACE_AVAILABLE and (
            frame_count % analysis_interval == 0
            or (current_time - last_analysis_time).total_seconds() > 1.0
        ):
            last_analysis_time = current_time
            try:
                results = DeepFace.extract_faces(
                    img, anti_spoofing=True, enforce_detection=False
                )
                if isinstance(results, list) and len(results) > 0:
                    last_results = results
                else:
                    last_results = []
            except Exception as e:
                print(f"DeepFace analysis error: {e}")
                last_results = []

        # Resize for face recognition
        imgS = cv2.resize(img, (0, 0), None, 0.25, 0.25)
        imgS = cv2.cvtColor(imgS, cv2.COLOR_BGR2RGB)

        facesCurFrame = face_recognition.face_locations(imgS)
        encodesCurFrame = face_recognition.face_encodings(imgS, facesCurFrame)

        # Create a mapping for quick lookup
        student_map = {s["student_id"]: s for s in students}

        # Process each detected face
        for encodeFace, faceLoc in zip(encodesCurFrame, facesCurFrame):
            matches = face_recognition.compare_faces(encodeListKnown, encodeFace)
            faceDis = face_recognition.face_distance(encodeListKnown, encodeFace)

            if len(faceDis) == 0:
                continue

            matchIndex = np.argmin(faceDis)

            y1, x2, y2, x1 = faceLoc
            y1, x2, y2, x1 = y1 * 4, x2 * 4, y2 * 4, x1 * 4

            # Set a confidence threshold
            threshold = 0.6
            if matches[matchIndex] and faceDis[matchIndex] < threshold:
                student_id = studentIds[matchIndex]
                student_info = student_map[student_id]

                # Check liveness with DeepFace if available
                is_live = True
                liveness_score = 1.0

                if DEEPFACE_AVAILABLE and last_results:
                    # Find matching face in DeepFace results
                    for face_data in last_results:
                        box = face_data.get("facial_area", {})
                        fx, fy, fw, fh = (
                            box.get("x", 0),
                            box.get("y", 0),
                            box.get("w", 0),
                            box.get("h", 0),
                        )

                        # Check if this DeepFace result overlaps with our detected face
                        if (
                            fx < x1 + (x2 - x1) // 2 < fx + fw
                            and fy < y1 + (y2 - y1) // 2 < fy + fh
                        ):
                            is_live = face_data.get("is_real", False)
                            liveness_score = face_data.get("confidence", 0.0)
                            break

                # Only mark attendance if face is live (or if DeepFace is not available)
                if is_live or not DEEPFACE_AVAILABLE:
                    # Check if we've already marked this student today
                    if student_id not in marked_students_today:
                        now = datetime.now()
                        attendance_date = now.date()
                        attendance_time = now.time()
                        confidence = 1 - faceDis[matchIndex]

                        db.mark_attendance(
                            student_id=student_id,
                            class_id=class_id,
                            attendance_date=attendance_date,
                            attendance_time=attendance_time,
                            status="Present",
                            method="FaceRecog",
                            confidence=confidence,
                            marked_by=session["faculty_id"],
                        )
                        marked_students_today.add(student_id)

                    display_text = f"{student_info['student_roll_no']}"
                    box_color = (0, 255, 0)  # Green for recognized and live
                else:
                    display_text = f"{student_info['student_roll_no']} (FAKE)"
                    box_color = (0, 165, 255)  # Orange for fake/spoof
            else:
                # Unknown face
                display_text = "Unknown"
                box_color = (0, 0, 255)  # Red for unknown

            # Draw box with liveness indicator
            cv2.rectangle(img, (x1, y1), (x2, y2), box_color, 2)

            # Add liveness label if DeepFace is available
            if DEEPFACE_AVAILABLE and last_results:
                label_text = display_text
                if "FAKE" in display_text:
                    label_text += f" ({liveness_score:.2f})"
                cv2.putText(
                    img,
                    label_text,
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    box_color,
                    2,
                )
            else:
                # Draw text using PIL for better rendering
                img_pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
                draw = ImageDraw.Draw(img_pil)
                try:
                    font_path = "C:/Windows/Fonts/arial.ttf"
                    font_size = 32
                    font = ImageFont.truetype(font_path, font_size)
                except:
                    font = ImageFont.load_default()
                draw.text(
                    (x1 + 6, y2 - 6), display_text, font=font, fill=(255, 255, 255)
                )
                img = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)

        cv2.imshow("Attendance - Press 'q' to quit", img)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()

    flash("Attendance has been recorded.", "success")
    return redirect(url_for("attendance_page", class_id=class_id))


# @app.route("/upload-photos/<int:student_id>")
# @login_required
# def upload_photos(student_id):
#     """Upload photos for face recognition"""
#     student = db.get_student_details(student_id)
#     if not student:
#         flash("Student not found.", "error")
#         return redirect(url_for("view_classes"))

#     return render_template("upload_photos.html", student=student)


# @app.route("/profile")
# @login_required
# def profile():
#     """Faculty profile page"""
#     return render_template("profile.html")


@app.route("/settings")
@login_required
def settings():
    """Settings page"""
    return render_template("settings.html")


@app.route("/api/student-count/<int:class_id>")
def api_student_count(class_id):
    count = db.get_student_count(class_id)  # use your DatabaseManager instance
    return jsonify({"count": count})


@app.route("/logout")
def logout():
    """Logout route"""
    session.clear()
    flash("You have been logged out successfully.", "info")
    return redirect(url_for("home"))


@app.route("/faculty_profile")
@login_required
def faculty_profile():
    faculty_id = session["faculty_id"]
    # print(
    #     "ID: ",
    #     faculty_id,
    # )
    if not faculty_id:
        flash("You must be logged in to view your profile.", "error")
        return redirect(url_for("login"))

    profile_data = db.get_faculty_profile(faculty_id)
    if not profile_data:
        flash("Profile not found.", "error")
        return redirect(url_for("dashboard"))

    return render_template("faculty_profile.html", profile=profile_data)


@app.route("/edit-profile-field/<field>", methods=["GET", "POST"])
@login_required
def edit_profile_field(field):
    allowed_fields = {
        "full_name": "Full Name",
        "email": "Email",
        "department": "Department",
    }

    if field not in allowed_fields:
        flash("Invalid field.", "danger")
        return redirect(url_for("faculty_profile"))

    faculty_id = session["faculty_id"]  # Assuming login manager
    profile = db.get_faculty_profile(faculty_id)  # From database.py

    if request.method == "POST":
        new_value = request.form.get("value").strip()
        if not new_value:
            flash("Value cannot be empty.", "danger")
            return redirect(request.url)

        db.update_faculty_field(faculty_id, field, new_value)  # DB update function
        flash(f"{allowed_fields[field]} updated successfully!", "success")
        return redirect(url_for("faculty_profile"))

    return render_template(
        "edit_field.html",
        field=field,
        field_label=allowed_fields[field],
        current_value=profile[field],
        cancel_url=url_for("faculty_profile"),
    )


@app.route("/change_password", methods=["GET", "POST"])
def change_password():
    if "faculty_id" not in session:
        flash("Please log in to change your password.", "error")
        return redirect(url_for("login"))

    if request.method == "POST":
        current_password = request.form["current_password"]
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        # Step 1: Verify current password
        faculty_data = db.verify_faculty_login(
            session["faculty_email"], current_password
        )
        if not faculty_data:
            flash("Current password is incorrect.", "error")
            return redirect(url_for("change_password"))

        # Step 2: Check if new passwords match
        if new_password != confirm_password:
            flash("New passwords do not match.", "error")
            return redirect(url_for("change_password"))

        # Step 3: Update in database
        hashed_pw = db.hash_password(new_password)
        updated = db.update_faculty_field(
            session["faculty_id"], "password_hash", hashed_pw
        )

        if updated:
            flash("Password changed successfully!", "success")
        else:
            flash("Error updating password.", "error")

        return redirect(url_for("faculty_profile"))

    return render_template("change_password.html")


# @app.route("/upload_photos/<int:student_id>", methods=["GET", "POST"])
# def upload_photos(student_id):
#     class_id = request.args.get("class_id")
#     faculty_id = session["faculty_id"]  # From login session

#     student = db.get_student_details(student_id)

#     # Create subfolder for this student
#     student_folder = os.path.join("data", "student_images", f"student-{student_id}")
#     os.makedirs(student_folder, exist_ok=True)
#     # class_id = session["class_id"]

#     if request.method == "POST":
#         face_classifier = cv2.CascadeClassifier("haarcascade_frontalface_default.xml")

#         def face_cropped(img):
#             gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
#             faces = face_classifier.detectMultiScale(gray, 1.3, 5)
#             if len(faces) == 0:
#                 return None
#             for x, y, w, h in faces:
#                 cropped_face = img[y : y + h, x : x + w]
#                 return cropped_face

#         cap = cv2.VideoCapture(0)
#         img_id = 0

#         while img_id < 10:
#             ret, frame = cap.read()
#             if not ret:
#                 break

#             cropped = face_cropped(frame)
#             if cropped is not None:
#                 img_id += 1
#                 face = cv2.resize(cropped, (200, 200))
#                 face = cv2.cvtColor(face, cv2.COLOR_BGR2GRAY)

#                 file_path = os.path.join(
#                     student_folder, f"user-{student_id}-{img_id:03}.jpg"
#                 )
#                 cv2.imwrite(file_path, face)

#                 cv2.putText(
#                     face,
#                     str(img_id),
#                     (50, 50),
#                     cv2.FONT_HERSHEY_COMPLEX,
#                     1,
#                     (0, 255, 0),
#                     2,
#                 )
#                 cv2.imshow("Capturing Face", face)

#             if cv2.waitKey(1) == 13:  # Enter key to stop early
#                 break

#         cap.release()
#         cv2.destroyAllWindows()

#         # Store in DB
#         db.insert_student_image(student_id, img_id, faculty_id)

#         return redirect(url_for("class_details", class_id=class_id))

#     return render_template("upload_photos.html", student_id=student_id, student=student)


@app.route("/upload_photos/<int:student_id>", methods=["GET", "POST"])
def upload_photos(student_id):
    class_id = request.args.get("class_id")
    faculty_id = session["faculty_id"]  # From login session

    student = db.get_student_details(student_id)

    # Create subfolder for this student
    student_folder = os.path.join("data", "student_images", f"student-{student_id}")
    os.makedirs(student_folder, exist_ok=True)

    if request.method == "POST":
        cap = cv2.VideoCapture(0)
        cv2.namedWindow("Capturing Face", cv2.WINDOW_NORMAL)
        cv2.setWindowProperty("Capturing Face", cv2.WND_PROP_TOPMOST, 1)

        img_id = 0
        required_images = 10  # <-- change this number if you want more/less

        while img_id < required_images:
            ret, frame = cap.read()
            if not ret:
                break

            # Convert BGR -> RGB (face_recognition works on RGB)
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # Detect face locations
            face_locations = face_recognition.face_locations(rgb_frame)

            if face_locations:
                for top, right, bottom, left in face_locations:
                    # ✅ Add padding around the face
                    pad_top = 40  # more padding above forehead
                    pad_bottom = 20  # less padding below chin
                    pad_sides = 20  # equal padding left & right

                    top = max(0, top - pad_top)
                    right = min(frame.shape[1], right + pad_sides)
                    bottom = min(frame.shape[0], bottom + pad_bottom)
                    left = max(0, left - pad_sides)

                    # Crop face with padding
                    face = frame[top:bottom, left:right]

                    if face.size == 0:
                        continue

                    # ✅ Resize to fixed size (consistency)
                    face = cv2.resize(face, (200, 200))

                    img_id += 1
                    file_path = os.path.join(
                        student_folder, f"user-{student_id}-{img_id:03}.jpg"
                    )
                    cv2.imwrite(file_path, face)  # save in COLOR

                    # Draw rectangle for preview
                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                    cv2.putText(
                        frame,
                        f"{img_id}/{required_images}",
                        (50, 50),
                        cv2.FONT_HERSHEY_COMPLEX,
                        1,
                        (0, 255, 0),
                        2,
                    )

                    cv2.imshow("Capturing Face", frame)

            if cv2.waitKey(1) == 13:  # Enter key to stop early
                break

        cap.release()
        cv2.destroyAllWindows()

        # Store in DB
        db.insert_student_image(student_id, img_id, faculty_id)

        return redirect(url_for("class_details", class_id=class_id))

    return render_template("upload_photos.html", student_id=student_id, student=student)


@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form["email"].strip()
        faculty = db.get_faculty_by_email(email)
        if not faculty:
            flash("Email not found.", "error")
            return redirect(url_for("forgot_password"))

        # Generate OTP
        otp = str(random.randint(100000, 999999))
        session["otp"] = otp
        session["otp_faculty_id"] = faculty["faculty_id"]

        # Send OTP
        msg = Message(
            "Password Reset OTP", sender=app.config["MAIL_USERNAME"], recipients=[email]
        )
        msg.body = f"""
        Hello,

        We received a request to reset the password for your Face Recognition Attendance System account.

        Your One-Time Password (OTP) is: {otp}

        Please use this OTP to reset your password. This OTP is valid for the next 10 minutes.

        If you did not request a password reset, please ignore this email.

        Thank you,
        Face Recognition Attendance System Team
        """

        mail.send(msg)

        flash("OTP sent to your email!", "success")
        return redirect(url_for("verify_otp"))

    return render_template("forgot_password.html")


@app.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():
    if request.method == "POST":
        entered_otp = request.form["otp"].strip()
        if session.get("otp") == entered_otp:
            flash("OTP verified! Please set your new password.", "success")
            return redirect(url_for("reset_password"))
        else:
            flash("Invalid OTP. Try again.", "error")
            return redirect(url_for("verify_otp"))

    return render_template("verify_otp.html")


@app.route("/reset-password", methods=["GET", "POST"])
def reset_password():
    if "otp_faculty_id" not in session:
        return redirect(url_for("forgot_password"))

    if request.method == "POST":
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        if new_password != confirm_password:
            flash("Passwords do not match!", "error")
            return redirect(url_for("reset_password"))

        hashed_pw = db.hash_password(new_password)
        faculty_id = session["otp_faculty_id"]
        updated = db.update_faculty_field(faculty_id, "password_hash", hashed_pw)

        # Clear session
        session.pop("otp", None)
        session.pop("otp_faculty_id", None)

        if updated:
            flash("Password updated successfully! Please login.", "success")
            return redirect(url_for("login"))
        else:
            flash("Error updating password.", "error")
            return redirect(url_for("reset_password"))

    return render_template("reset_password.html")


@app.route("/student/<int:student_id>")
def student_profile(student_id):
    student = db.get_student_details(student_id)  # fetch from DB
    return render_template("student_profile.html", student=student)


@app.route("/edit-student-field/<field>/<int:student_id>", methods=["GET", "POST"])
@login_required
def edit_student_field(field, student_id):
    allowed_fields = {
        "full_name": "Full Name",
        "email": "Email",
        "phone_number": "Phone",
        "department": "Department",
        "year_of_study": "Year of Study",
    }

    if field not in allowed_fields:
        flash("Invalid field.", "danger")
        return redirect(url_for("student_profile", student_id=student_id))

    student = db.get_student_profile(student_id)

    if request.method == "POST":
        new_value = request.form.get("value").strip()
        if not new_value:
            flash("Value cannot be empty.", "danger")
            return redirect(request.url)

        db.update_student_field(student_id, field, new_value)
        flash(f"{allowed_fields[field]} updated successfully!", "success")
        return redirect(url_for("student_profile", student_id=student_id))

    return render_template(
        "edit_field.html",
        field=field,
        field_label=allowed_fields[field],
        current_value=student[field],
        cancel_url=url_for("student_profile", student_id=student_id),
    )


@app.route("/mark_attendance_api", methods=["POST"])
@login_required
def mark_attendance_api():
    data = request.get_json()
    student_id = data.get("student_id")
    class_id = data.get("class_id")
    status = data.get("status")

    if not student_id or not class_id or not status:
        return jsonify({"success": False, "message": "Invalid data"}), 400

    try:
        today = datetime.today()
        # save attendance in DB
        db.mark_attendance(
            student_id=student_id,
            class_id=class_id,
            attendance_date=today.date(),
            attendance_time=today.strftime("%H:%M:%S"),
            status=status.capitalize(),
            method="Manual",
            marked_by=session["faculty_id"],
        )
        return jsonify({"success": True, "message": "Attendance saved"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@app.route("/download_attendance/<int:class_id>")
@login_required
def download_attendance(class_id):
    class_data = db.get_class_details(class_id, session["faculty_id"])
    if not class_data:
        flash("Class not found or access denied.", "error")
        return redirect(url_for("view_classes"))

    file_path = db.export_attendance_to_excel(class_id, class_data["class_name"])
    if not file_path:
        flash("No attendance records to export.", "warning")
    else:
        flash(f"Attendance saved successfully for today in {file_path}", "success")

    # ✅ No send_file — just redirect back
    return redirect(url_for("attendance_page", class_id=class_id))


@app.route("/email_attendance/<int:class_id>")
@login_required
def email_attendance(class_id):
    class_data = db.get_class_details(class_id, session["faculty_id"])
    if not class_data:
        flash("Class not found or access denied.", "error")
        return redirect(url_for("view_classes"))

    # Get today's attendance data
    df = db.get_attendance_dataframe(class_id)
    if df.empty:
        flash("No attendance data found for this class.", "warning")
        return redirect(url_for("attendance_page", class_id=class_id))

    # Convert to Excel in memory
    output = BytesIO()
    df.to_excel(output, index=False)
    output.seek(0)

    # Get faculty email
    faculty_data = db.get_faculty_profile(session["faculty_id"])
    if not faculty_data or not faculty_data["email"]:
        flash("Faculty email not found.", "error")
        return redirect(url_for("attendance_page", class_id=class_id))

    # Prepare email
    today = datetime.now().strftime("%d-%m-%Y")
    msg = Message(
        subject=f"Attendance Report - {class_data['class_name']} ({today})",
        sender=app.config["MAIL_USERNAME"],
        recipients=[faculty_data["email"]],
    )

    msg.body = f"""
    Dear {faculty_data['full_name']},

    Please find attached the attendance report for your class "{class_data['class_name']}" dated {today}.

    Best regards,
    Face Recognition Attendance System
    """

    msg.attach(
        f"{class_data['class_name']}_attendance_{today}.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        output.read(),
    )

    # Send email
    mail.send(msg)

    flash("Attendance report emailed successfully!", "success")
    return redirect(url_for("attendance_page", class_id=class_id))


@app.route("/attendance/<int:class_id>")
@login_required
def attendance_page(class_id):
    """Attendance page with date selection support"""
    class_data = db.get_class_details(class_id, session["faculty_id"])
    if not class_data:
        flash("Class not found or access denied.", "error")
        return redirect(url_for("view_classes"))

    # Get selected date from query parameter, default to today
    selected_date_str = request.args.get("date", None)
    if selected_date_str:
        try:
            selected_date = datetime.strptime(selected_date_str, "%Y-%m-%d").date()
        except ValueError:
            selected_date = datetime.now().date()
    else:
        selected_date = datetime.now().date()

    # Fetch attendance records for selected date
    records = db.get_attendance_records(class_id, selected_date)

    # Get all available attendance dates for this class
    available_dates = db.get_attendance_dates(class_id)

    # Get all students
    students = db.get_class_students(class_id)

    # Create a map of student_id -> attendance status for the selected date
    attendance_map = {r["student_id"]: r["status"] for r in records}

    return render_template(
        "attendance_page.html",
        class_id=class_id,
        class_data=class_data,
        records=records,
        today=datetime.today(),
        selected_date=selected_date,
        available_dates=available_dates,
        students=students,
        attendance_map=attendance_map,
    )


@app.route("/get_attendance_status/<int:class_id>")
@login_required
def get_attendance_status(class_id):
    """Get attendance status for a specific date (defaults to today)"""
    selected_date_str = request.args.get("date", None)
    if selected_date_str:
        try:
            selected_date = datetime.strptime(selected_date_str, "%Y-%m-%d").date()
        except ValueError:
            selected_date = date.today()
    else:
        selected_date = date.today()

    records = db.get_attendance_records(class_id, selected_date)

    result = {}
    for r in records:
        result[str(r["student_id"])] = r[
            "status"
        ].lower()  # Convert to lowercase for consistency

    return jsonify(result)


def initialize_app():
    """Initialize database and tables"""
    try:
        db.create_database()
        if db.connect():
            db.create_tables()

            # Create data folder for storing student images
            if not os.path.exists("data"):
                os.makedirs("data")
                os.makedirs("data/student_images")
                print("Data folders created for student images")
        else:
            print("Failed to connect to database. Please check your MySQL credentials.")
    except Exception as e:
        print(f"Error initializing app: {e}")


if __name__ == "__main__":
    # Initialize database before running the app
    initialize_app()
    app.run(debug=True)
