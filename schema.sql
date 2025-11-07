-- Face Recognition Attendance System Database Schema

CREATE DATABASE IF NOT EXISTS attendance_system;
USE attendance_system;

-- Table 1: Faculties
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
);

-- Table 2: Students (Global repository - never deleted)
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
);

-- Table 3: Classes created by faculties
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

-- Table 4: Class Enrollments (Many-to-many: Classes ↔ Students)
-- When faculty "deletes" a student, we set is_active = FALSE
CREATE TABLE IF NOT EXISTS class_enrollments (
    enrollment_id INT AUTO_INCREMENT PRIMARY KEY,
    class_id INT NOT NULL,
    student_id INT NOT NULL,
    enrolled_by_faculty INT NOT NULL,
    enrollment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,  -- FALSE when faculty "removes" student
    FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (enrolled_by_faculty) REFERENCES faculties(faculty_id),
    UNIQUE KEY unique_enrollment (class_id, student_id)
);

-- Table 5: Student Images for Face Recognition
-- Stores paths to images: data/student_images/userid_1_1.jpg to userid_1_10.jpg
CREATE TABLE IF NOT EXISTS student_images (
    image_id INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    image_number INT NOT NULL,  -- 1 to 10 for each student
    uploaded_by_faculty INT,
    upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (uploaded_by_faculty) REFERENCES faculties(faculty_id),
    UNIQUE KEY unique_student_image (student_id, image_number)
);

-- Table 6: Attendance Records
CREATE TABLE IF NOT EXISTS attendance_records (
    attendance_id INT AUTO_INCREMENT PRIMARY KEY,
    class_id INT NOT NULL,
    student_id INT NOT NULL,
    attendance_date DATE NOT NULL,
    attendance_time TIME NOT NULL,
    status ENUM('present', 'absent', 'late') DEFAULT 'present',
    marked_by_faculty INT,
    recognition_confidence DECIMAL(5,4),  -- Face recognition confidence score
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (class_id) REFERENCES classes(class_id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE,
    FOREIGN KEY (marked_by_faculty) REFERENCES faculties(faculty_id),
    UNIQUE KEY unique_daily_attendance (class_id, student_id, attendance_date)
);

-- Table 7: Class Sessions (Individual class meetings)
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
);

-- Indexes for better performance
CREATE INDEX idx_faculty_email ON faculties(email);
CREATE INDEX idx_student_roll ON students(student_roll_no);
CREATE INDEX idx_class_faculty ON classes(faculty_id);
CREATE INDEX idx_enrollment_class ON class_enrollments(class_id);
CREATE INDEX idx_enrollment_student ON class_enrollments(student_id);
CREATE INDEX idx_attendance_date ON attendance_records(attendance_date);
CREATE INDEX idx_student_images_student ON student_images(student_id);