# database.py - Database connection and table creation

import mysql.connector
from mysql.connector import Error
from datetime import datetime
import hashlib
import os
import pandas as pd
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()




class DatabaseManager:
    def __init__(
        self,
        host=None,
        user=None,
        password=None,
        database=None,
    ):
        # Load from environment variables if not provided
        self.host = host or os.getenv("MYSQL_HOST", "localhost")
        self.user = user or os.getenv("MYSQL_USER", "root")
        self.password = password or os.getenv("MYSQL_PASSWORD", "")
        self.database = database or os.getenv("MYSQL_DATABASE", "attendance_system")
        self.connection = None

    def connect(self):
        """Establish database connection"""
        try:
            self.connection = mysql.connector.connect(
                host=self.host,
                user=self.user,
                password=self.password,
                database=self.database,
            )
            if self.connection.is_connected():
                print("Successfully connected to MySQL database")
                return True
        except Error as e:
            print(f"Error connecting to MySQL: {e}")
            return False

    def create_database(self):
        """Create the database if it doesn't exist"""
        try:
            connection = mysql.connector.connect(
                host=self.host, user=self.user, password=self.password
            )
            cursor = connection.cursor()
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.database}")
            cursor.close()
        except Error as e:
            print(f"Error creating database: {e}")

    def close_connection(self):
        """Close database connection"""
        try:
            if self.connection and self.connection.is_connected():
                self.connection.close()
                print("MySQL connection closed")
        except Error as e:
            print(f"Error closing database connection: {e}")

    def create_tables(self):
        """Create all necessary tables"""
        if not self.connection or not self.connection.is_connected():
            if not self.connect():
                print("Cannot create tables: No database connection")
                return False

        cursor = self.connection.cursor()

        # Table 1: Faculties
        faculty_table = """
        CREATE TABLE IF NOT EXISTS faculties (
            faculty_id INT AUTO_INCREMENT PRIMARY KEY,
            full_name VARCHAR(100) NOT NULL,
            email VARCHAR(100) UNIQUE NOT NULL,
            employee_id VARCHAR(50) UNIQUE NOT NULL,
            department VARCHAR(100) NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE
        )
        """

        # Table 2: Students (Global student repository)
        students_table = """
        CREATE TABLE IF NOT EXISTS students (
            student_id INT AUTO_INCREMENT PRIMARY KEY,
            student_roll_no VARCHAR(50) UNIQUE NOT NULL,
            full_name VARCHAR(100) NOT NULL,
            email VARCHAR(100),
            department VARCHAR(100),
            year_of_study INT,
            phone_number VARCHAR(15),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE
        )
        """

        # Table 3: Classes
        classes_table = """
        CREATE TABLE IF NOT EXISTS classes (
            class_id INT AUTO_INCREMENT PRIMARY KEY,
            faculty_id INT NOT NULL,
            class_name VARCHAR(100) NOT NULL,
            subject_code VARCHAR(20),
            academic_year VARCHAR(20),

            -- Schedule fields (optional)
            monday_start TIME NULL,
            monday_end TIME NULL,
            tuesday_start TIME NULL,
            tuesday_end TIME NULL,
            wednesday_start TIME NULL,
            wednesday_end TIME NULL,
            thursday_start TIME NULL,
            thursday_end TIME NULL,
            friday_start TIME NULL,
            friday_end TIME NULL,

            -- Store selected days as CSV or JSON if needed
            schedule_days TEXT NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE,

            FOREIGN KEY (faculty_id) REFERENCES faculties(faculty_id) ON DELETE CASCADE
        )
        """

        # Table 4: Class Enrollments (Many-to-many between classes and students)
        enrollments_table = """
        CREATE TABLE IF NOT EXISTS class_enrollments (
            enrollment_id INT AUTO_INCREMENT PRIMARY KEY,
            class_id INT NOT NULL,
            student_id INT NOT NULL,
            enrolled_by_faculty INT NOT NULL,
            enrollment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE,
            FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
            FOREIGN KEY (enrolled_by_faculty) REFERENCES faculties(faculty_id),
            UNIQUE KEY unique_enrollment (class_id, student_id)
        )
        """

        # Table 5: Student Images (For face recognition)
        student_images_table = """
        CREATE TABLE IF NOT EXISTS student_images (
            image_id INT AUTO_INCREMENT PRIMARY KEY,
            student_id INT NOT NULL,
            image_number INT NOT NULL,
            uploaded_by_faculty INT,
            upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
            FOREIGN KEY (uploaded_by_faculty) REFERENCES faculties(faculty_id),
            UNIQUE KEY unique_student_image (student_id, image_number)
        )
        """

        # Table 6: Attendance Records
        attendance_table = """
        CREATE TABLE IF NOT EXISTS attendance_records (
            attendance_id INT AUTO_INCREMENT PRIMARY KEY,
            class_id INT NOT NULL,
            student_id INT NOT NULL,
            attendance_date DATE NOT NULL,                -- ensures daily uniqueness
            attendance_time TIME NOT NULL,                -- capture actual time
            status ENUM('Present','Absent','Late') DEFAULT 'Present',
            method ENUM('FaceRecog','Manual') DEFAULT 'FaceRecog',
            confidence FLOAT NULL,
            marked_by_faculty INT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            
            -- Foreign keys
            FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE CASCADE,
            FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
            FOREIGN KEY (marked_by_faculty) REFERENCES faculties(faculty_id),
            
            -- Prevent duplicate attendance for same student in same class on same day
            UNIQUE KEY unique_daily_attendance (class_id, student_id, attendance_date)
        )
        """

        # Table 7: Sessions (Individual class sessions)
        sessions_table = """
        CREATE TABLE IF NOT EXISTS class_sessions (
            session_id INT AUTO_INCREMENT PRIMARY KEY,
            class_id INT NOT NULL,
            session_date DATE NOT NULL,
            start_time TIME,
            end_time TIME,
            session_topic VARCHAR(200),
            created_by_faculty INT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_active BOOLEAN DEFAULT TRUE,
            FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE CASCADE,
            FOREIGN KEY (created_by_faculty) REFERENCES faculties(faculty_id)
        )
        """

        tables = [
            faculty_table,
            students_table,
            classes_table,
            enrollments_table,
            student_images_table,
            attendance_table,
            sessions_table,
        ]

        try:
            for table in tables:
                cursor.execute(table)
                print(f"Table created successfully")

            self.connection.commit()
            print("All tables created successfully!")

        except Error as e:
            print(f"Error creating tables: {e}")
        finally:
            cursor.close()

    def hash_password(self, password):
        """Hash password using SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()

    def insert_faculty(self, full_name, email, employee_id, department, password):
        """Insert a new faculty member"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor()
        password_hash = self.hash_password(password)

        query = """
        INSERT INTO faculties (full_name, email, employee_id, department, password_hash)
        VALUES (%s, %s, %s, %s, %s)
        """

        try:
            cursor.execute(
                query, (full_name, email, employee_id, department, password_hash)
            )
            self.connection.commit()
            return cursor.lastrowid
        except Error as e:
            print(f"Error inserting faculty: {e}")
            return None
        finally:
            cursor.close()

    def verify_faculty_login(self, email, password):
        """Verify faculty login credentials"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor()
        password_hash = self.hash_password(password)

        query = """
        SELECT faculty_id, full_name, email, employee_id, department 
        FROM faculties 
        WHERE email = %s AND password_hash = %s AND is_active = TRUE
        """

        try:
            cursor.execute(query, (email, password_hash))
            result = cursor.fetchone()
            if result:
                return {
                    "faculty_id": result[0],
                    "full_name": result[1],
                    "email": result[2],
                    "employee_id": result[3],
                    "department": result[4],
                }
            return None
        except Error as e:
            print(f"Error verifying login: {e}")
            return None
        finally:
            cursor.close()

    def insert_student(
        self,
        roll_no,
        full_name,
        email=None,
        department=None,
        year_of_study=None,
        phone=None,
    ):
        """Insert a new student"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor()

        query = """
        INSERT INTO students (student_roll_no, full_name, email, department, year_of_study, phone_number)
        VALUES (%s, %s, %s, %s, %s, %s)
        """

        try:
            cursor.execute(
                query, (roll_no, full_name, email, department, year_of_study, phone)
            )
            self.connection.commit()
            return cursor.lastrowid
        except Error as e:
            print(f"Error inserting student: {e}")
            return None
        finally:
            cursor.close()

    def get_faculty_stats(self, faculty_id):
        """Get basic stats for faculty dashboard"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor()

        stats = {
            "total_classes": 0,
            "total_students": 0,
            "avg_attendance": 0,
            "monthly_sessions": 0,
        }

        try:
            # Total classes
            cursor.execute(
                "SELECT COUNT(*) FROM classes WHERE faculty_id = %s AND is_active = TRUE",
                (faculty_id,),
            )
            stats["total_classes"] = cursor.fetchone()[0]

            # Total students across all classes
            cursor.execute(
                """
                SELECT COUNT(DISTINCT ce.student_id) 
                FROM class_enrollments ce 
                JOIN classes c ON ce.class_id = c.class_id 
                WHERE c.faculty_id = %s AND ce.is_active = TRUE AND c.is_active = TRUE
            """,
                (faculty_id,),
            )
            stats["total_students"] = cursor.fetchone()[0]

            # Monthly sessions (this month)
            cursor.execute(
                """
                SELECT COUNT(*) 
                FROM class_sessions cs 
                JOIN classes c ON cs.class_id = c.class_id 
                WHERE c.faculty_id = %s 
                AND MONTH(cs.session_date) = MONTH(CURRENT_DATE())
                AND YEAR(cs.session_date) = YEAR(CURRENT_DATE())
            """,
                (faculty_id,),
            )
            stats["monthly_sessions"] = cursor.fetchone()[0]

            # Average attendance (placeholder calculation)
            stats["avg_attendance"] = 89  # You can implement actual calculation later

            return stats
        except Error as e:
            print(f"Error getting faculty stats: {e}")
            return stats
        finally:
            cursor.close()

    def get_faculty_classes(self, faculty_id):
        """Get all classes for a faculty"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor(dictionary=True)

        query = """
        SELECT class_id, class_name, subject_code,
            academic_year, created_at,
            monday_start, monday_end,
            tuesday_start, tuesday_end,
            wednesday_start, wednesday_end,
            thursday_start, thursday_end,
            friday_start, friday_end,
            schedule_days
        FROM classes 
        WHERE faculty_id = %s AND is_active = TRUE
        ORDER BY created_at DESC
        """

        try:
            cursor.execute(query, (faculty_id,))
            return cursor.fetchall()
        except Error as e:
            print(f"Error getting faculty classes: {e}")
            return []
        finally:
            cursor.close()

    def get_today_classes(self, faculty_id):
        """Get classes for today for a faculty"""
        # Get all classes for the faculty
        all_classes = self.get_faculty_classes(faculty_id)

        # Get current weekday name, e.g., 'monday'
        today = datetime.today().strftime("%A").lower()  # 'monday', 'tuesday', ...

        today_classes = []

        for cls in all_classes:
            start_time = cls.get(f"{today}_start")
            end_time = cls.get(f"{today}_end")
            if start_time and end_time:
                today_classes.append(cls)

        return today_classes

    def create_class(
        self,
        faculty_id,
        class_name,
        subject_code,
        academic_year,
        schedule_data=None,
        schedule_days=None,
    ):
        days = ["monday", "tuesday", "wednesday", "thursday", "friday"]
        times = {}

        if schedule_data is None:
            schedule_data = {}

        # Correctly extract start/end from nested dict
        for day in days:
            day_data = schedule_data.get(day, {})
            times[f"{day}_start"] = day_data.get("start")
            times[f"{day}_end"] = day_data.get("end")

        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor()

        query = """
        INSERT INTO classes (
            faculty_id, class_name, subject_code, academic_year,
            monday_start, monday_end,
            tuesday_start, tuesday_end,
            wednesday_start, wednesday_end,
            thursday_start, thursday_end,
            friday_start, friday_end,
            schedule_days
        ) VALUES (
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s
        )
        """

        try:
            cursor.execute(
                query,
                (
                    faculty_id,
                    class_name,
                    subject_code,
                    academic_year,
                    times["monday_start"],
                    times["monday_end"],
                    times["tuesday_start"],
                    times["tuesday_end"],
                    times["wednesday_start"],
                    times["wednesday_end"],
                    times["thursday_start"],
                    times["thursday_end"],
                    times["friday_start"],
                    times["friday_end"],
                    schedule_days,
                ),
            )
            self.connection.commit()
            return cursor.lastrowid
        except Error as e:
            print(f"Error creating class: {e}")
            return None
        finally:
            cursor.close()

    def get_class_details(self, class_id, faculty_id):
        """Get class details if faculty owns the class"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor(dictionary=True)

        query = """
        SELECT * FROM classes 
        WHERE class_id = %s AND faculty_id = %s AND is_active = TRUE
        """

        try:
            cursor.execute(query, (class_id, faculty_id))
            return cursor.fetchone()
        except Error as e:
            print(f"Error getting class details: {e}")
            return None
        finally:
            cursor.close()

    def get_class_students(self, class_id):
        """Get all students enrolled in a class along with their image count"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor(dictionary=True)

        query = """
        SELECT s.student_id, s.student_roll_no, s.full_name, s.email, 
            s.department, s.year_of_study, s.phone_number,
            ce.enrollment_date,
            COALESCE(si.latest_image_number, 0) AS num_images
        FROM students s
        JOIN class_enrollments ce ON s.student_id = ce.student_id
        LEFT JOIN (
            SELECT student_id, MAX(image_number) AS latest_image_number
            FROM student_images
            GROUP BY student_id
        ) si ON s.student_id = si.student_id
        WHERE ce.class_id = %s AND ce.is_active = TRUE
        ORDER BY s.student_roll_no
        """

        try:
            cursor.execute(query, (class_id,))
            return cursor.fetchall()
        except Error as e:
            print(f"Error getting class students: {e}")
            return []
        finally:
            cursor.close()

    def get_student_by_roll_no(self, roll_no):
        """Get student by roll number"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor(dictionary=True)

        query = """
        SELECT student_id, student_roll_no, full_name, email, 
               department, year_of_study, phone_number
        FROM students 
        WHERE student_roll_no = %s AND is_active = TRUE
        """

        try:
            cursor.execute(query, (roll_no,))
            return cursor.fetchone()
        except Error as e:
            print(f"Error getting student by roll no: {e}")
            return None
        finally:
            cursor.close()

    def get_student_count(self, class_id):
        if not self.connection or not self.connection.is_connected():
            self.connect()
        cursor = self.connection.cursor()

        # Count how many students are enrolled in the given class
        cursor.execute(
            """
            SELECT COUNT(*) 
            FROM class_enrollments 
            WHERE class_id = %s AND is_active = 1
        """,
            (class_id,),
        )

        count = cursor.fetchone()[0]
        cursor.close()
        return count

    def enroll_student_to_class(self, class_id, student_id, faculty_id):
        """Enroll student to a class"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor()

        query = """
        INSERT INTO class_enrollments (class_id, student_id, enrolled_by_faculty)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE is_active = TRUE
        """

        try:
            cursor.execute(query, (class_id, student_id, faculty_id))
            self.connection.commit()
            return cursor.rowcount > 0
        except Error as e:
            print(f"Error enrolling student: {e}")
            return False
        finally:
            cursor.close()

    def remove_student_from_class(self, class_id, student_id):
        """Remove student from class (soft delete)"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor()

        query = """
        UPDATE class_enrollments 
        SET is_active = FALSE 
        WHERE class_id = %s AND student_id = %s
        """

        try:
            cursor.execute(query, (class_id, student_id))
            self.connection.commit()
            return cursor.rowcount > 0
        except Error as e:
            print(f"Error removing student from class: {e}")
            return False
        finally:
            cursor.close()

    def get_student_details(self, student_id):
        """Get student details by ID"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor(dictionary=True)

        # query = """
        # SELECT * FROM students WHERE student_id = %s AND is_active = TRUE
        # """

        query = """
        SELECT s.*, i.image_number AS num_images FROM students s LEFT JOIN student_images i ON s.student_id = i.student_id WHERE s.student_id = %s AND s.is_active = TRUE
        """

        try:
            cursor.execute(query, (student_id,))
            return cursor.fetchone()
        except Error as e:
            print(f"Error getting student details: {e}")
            return None
        finally:
            cursor.close()

    def get_detailed_faculty_stats(self, faculty_id):
        """Get detailed statistics for reports"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor(dictionary=True)

        stats = {}

        try:
            # Classes with student counts
            cursor.execute(
                """
                SELECT c.class_name, COUNT(ce.student_id) as student_count
                FROM classes c
                LEFT JOIN class_enrollments ce ON c.class_id = ce.class_id AND ce.is_active = TRUE
                WHERE c.faculty_id = %s AND c.is_active = TRUE
                GROUP BY c.class_id, c.class_name
                ORDER BY c.class_name
            """,
                (faculty_id,),
            )
            stats["class_summary"] = cursor.fetchall()

            return stats
        except Error as e:
            print(f"Error getting detailed stats: {e}")
            return {}
        finally:
            cursor.close()

    def get_faculty_profile(self, faculty_id):
        """Get basic profile details for a faculty"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                    SELECT 
                        f.full_name,
                        f.employee_id,
                        f.email,
                        f.department,
                        f.faculty_id,
                        CASE 
                            WHEN f.is_active = 1 THEN 'Active'
                            ELSE 'Inactive'
                        END AS account_status,
                        DATE_FORMAT(f.created_at, '%M %d, %Y') AS created_date,
                        DATE_FORMAT(f.updated_at, '%M %d, %Y') AS updated_date
                    FROM faculties f
                    WHERE f.faculty_id = %s
                    """,
                (faculty_id,),
            )
            return cursor.fetchone()
        except Error as e:
            print(f"Error getting faculty profile: {e}")
            return None
        finally:
            cursor.close()

    def update_faculty_field(self, faculty_id, field, value):
        """Update a specific field for a faculty profile"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor()

        query = f"""
        UPDATE faculties
        SET {field} = %s, updated_at = NOW()
        WHERE faculty_id = %s
        """

        try:
            cursor.execute(query, (value, faculty_id))
            self.connection.commit()
            return cursor.rowcount > 0
        except Error as e:
            print(f"Error updating faculty field '{field}': {e}")
            return False
        finally:
            cursor.close()

    def insert_student_image(
        self, student_id, image_number, uploaded_by_faculty, is_active=1
    ):
        """
        Inserts or updates a student image record in the student_images table.
        If the student_id already has entries, overwrite them.
        """
        cursor = self.connection.cursor()

        # First delete any existing records for this student
        cursor.execute(
            "DELETE FROM student_images WHERE student_id = %s", (student_id,)
        )

        # Insert the new record
        cursor.execute(
            """
            INSERT INTO student_images (
                student_id, image_number, uploaded_by_faculty, upload_timestamp, is_active
            ) VALUES (%s, %s, %s, %s, %s)
        """,
            (student_id, image_number, uploaded_by_faculty, datetime.now(), is_active),
        )

        self.connection.commit()
        cursor.close()

    # def get_student_image_count(self, student_id):
    #     """Return the latest image_number for a student"""
    #     cursor = self.connection.cursor()
    #     cursor.execute(
    #         "SELECT image_number FROM student_images WHERE student_id = %s",
    #         (student_id,),
    #     )
    #     result = cursor.fetchone()
    #     return result if result else 0

    def get_faculty_by_email(self, email):
        """Get faculty details by email"""
        if not self.connection or not self.connection.is_connected():
            self.connect()
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute("SELECT * FROM faculties WHERE email = %s", (email,))
        result = cursor.fetchone()
        cursor.close()
        return result

    def get_student_profile(self, student_id):
        """Get basic profile details for a student"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT 
                    s.full_name,
                    s.student_roll_no,
                    s.email,
                    s.department,
                    s.phone_number,
                    s.year_of_study,
                    s.student_id,
                    CASE 
                        WHEN s.is_active = 1 THEN 'Active'
                        ELSE 'Inactive'
                    END AS account_status,
                    DATE_FORMAT(s.created_at, '%M %d, %Y') AS created_date,
                    DATE_FORMAT(s.updated_at, '%M %d, %Y') AS updated_date
                FROM students s
                WHERE s.student_id = %s
                """,
                (student_id,),
            )
            return cursor.fetchone()
        except Error as e:
            print(f"Error getting student profile: {e}")
            return None
        finally:
            cursor.close()

    def update_student_field(self, student_id, field, value):
        """Update a specific field for a student profile"""
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor()

        query = f"""
        UPDATE students
        SET {field} = %s, updated_at = NOW()
        WHERE student_id = %s
        """

        try:
            cursor.execute(query, (value, student_id))
            self.connection.commit()
            return cursor.rowcount > 0
        except Error as e:
            print(f"Error updating student field '{field}': {e}")
            return False
        finally:
            cursor.close()


    def mark_attendance(self, student_id, class_id, attendance_date, attendance_time,
                    status="Present", method="FaceRecog", confidence=None, marked_by=None):
        if not self.connection or not self.connection.is_connected():
            self.connect()

        cursor = self.connection.cursor()

        try:
            # Prevent duplicate for same day
            cursor.execute("""
                INSERT INTO attendance_records 
                    (class_id, student_id, attendance_date, attendance_time, status, method, confidence, marked_by_faculty) 
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE 
                    status = VALUES(status),
                    method = VALUES(method),
                    confidence = VALUES(confidence),
                    marked_by_faculty = VALUES(marked_by_faculty)
            """, (class_id, student_id, attendance_date, attendance_time, status, method, confidence, marked_by))

            self.connection.commit()
        finally:
            cursor.close()

    def get_attendance_records(self, class_id, attendance_date=None):
        """Get attendance records for a class, optionally filtered by date"""
        if not self.connection or not self.connection.is_connected():
            self.connect()
        
        if attendance_date is None:
            attendance_date = datetime.now().date()
        elif isinstance(attendance_date, str):
            attendance_date = datetime.strptime(attendance_date, "%Y-%m-%d").date()

        query = """
            SELECT s.student_roll_no, a.student_id, s.full_name, a.status, a.method, a.attendance_date, a.attendance_time
            FROM attendance_records a
            JOIN students s ON a.student_id = s.student_id
            WHERE a.class_id = %s and attendance_date = %s
            ORDER BY s.student_roll_no
        """
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute(query, (class_id, attendance_date,))
        records = cursor.fetchall()
        cursor.close()
        return records

    def get_attendance_dates(self, class_id):
        """Get all dates for which attendance has been recorded for a class"""
        if not self.connection or not self.connection.is_connected():
            self.connect()
        
        query = """
            SELECT DISTINCT attendance_date
            FROM attendance_records
            WHERE class_id = %s
            ORDER BY attendance_date DESC
        """
        cursor = self.connection.cursor(dictionary=True)
        cursor.execute(query, (class_id,))
        dates = cursor.fetchall()
        cursor.close()
        return [str(d['attendance_date']) for d in dates]



    # def export_attendance_to_excel(self, class_id, class_name):
    #     records = self.get_attendance_records(class_id)  # implement query
        
    #     if not records:
    #         return None

    #     folder = f"data/classes/class-{class_name}-{class_id}"
    #     os.makedirs(folder, exist_ok=True)

    #     file_path = os.path.join(folder, f"attendance_{datetime.now().date()}.xlsx")

    #     df = pd.DataFrame(records)
    #     df = df.sort_values(by=["student_roll_no"])  # sort by roll/reg no
    #     df.to_excel(file_path, index=False)

    #     return file_path

    def export_attendance_to_excel(self, class_id, class_name):
        today = datetime.now().date()
        
        # Fetch only today's attendance records
        records = self.get_attendance_records(class_id)
        
        if not records:
            # print("No records found — file not created")
            return None

        folder = f"data/classes/class-{class_name}-{class_id}"
        os.makedirs(folder, exist_ok=True)
        # print(f"Saving file to: {os.path.abspath(folder)}")  # 🔍 DEBUG


        # File name includes the current date
        file_path = os.path.join(folder, f"attendance_{today}.xlsx")

        df = pd.DataFrame(records)
        df = df.sort_values(by=["student_roll_no"])  # sort by roll/reg no
        df.to_excel(file_path, index=False)

        return file_path
    

    def get_attendance_dataframe(self, class_id):
        records = self.get_attendance_records(class_id)
        return pd.DataFrame(records)


    


# Initialize database
def initialize_database():
    """Initialize database and create tables"""
    db = DatabaseManager()
    db.create_database()
    db.connect()
    db.create_tables()
    return db


if __name__ == "__main__":
    # Test the database setup
    db = initialize_database()
    print("Database setup complete!")
    db.close_connection()
