# FaceAttend - Face Recognition Attendance System

A modern, web-based attendance management system that uses facial recognition technology to automate and streamline attendance tracking for educational institutions. Built with Flask and powered by advanced computer vision libraries.

## 🎯 Features

### Core Functionality

- **Face Recognition Attendance**: Automated attendance marking using real-time face recognition
- **Anti-Spoofing Protection**: DeepFace integration to prevent photo/video spoofing attacks
- **Class Management**: Create and manage multiple classes with schedule tracking
- **Student Enrollment**: Add students to classes with comprehensive profile management
- **Dual Attendance Methods**:
  - Automatic face recognition
  - Manual attendance marking (backup option)

### Additional Features

- **Attendance Reports**: View attendance records by date with detailed analytics
- **Excel Export**: Download attendance reports in Excel format
- **Email Integration**:
  - Password reset via OTP
  - Email attendance reports directly to faculty
- **Profile Management**: Edit faculty and student profiles
- **Dashboard Analytics**: Real-time statistics and insights
- **Secure Authentication**: SHA-256 password hashing with session management

## 🛠️ Technology Stack

- **Backend**: Flask (Python)
- **Database**: MySQL
- **Face Recognition**: `face_recognition` library (dlib)
- **Anti-Spoofing**: DeepFace with TensorFlow
- **Computer Vision**: OpenCV
- **Email**: Flask-Mail
- **Data Processing**: Pandas, OpenPyXL

## 📋 Prerequisites

Before you begin, ensure you have the following installed:

- Python 3.10 or higher
- MySQL Server 5.7 or higher
- Webcam (for face recognition)
- pip (Python package manager)

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/FaceAttend.git
cd FaceAttend
```

### 2. Create Virtual Environment

```bash
python -m venv myenv
```

**Windows:**

```bash
myenv\Scripts\activate
```

**Linux/Mac:**

```bash
source myenv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Environment Configuration

1. **Create `.env` file:**

   Copy the example environment file and fill in your credentials:

   ```bash
   # Windows
   copy .env.example .env

   # Linux/Mac
   cp .env.example .env
   ```

2. **Update `.env` file with your credentials:**

   Open `.env` and update the following values:

   ```env
   # MySQL Database Configuration
   MYSQL_HOST=localhost
   MYSQL_USER=root
   MYSQL_PASSWORD=your_mysql_password_here
   MYSQL_DATABASE=attendance_system

   # Flask Configuration
   FLASK_SECRET_KEY=your-super-secret-key-change-this-in-production
   FLASK_DEBUG=True

   # Email Configuration (for password reset and attendance reports)
   MAIL_SERVER=smtp.gmail.com
   MAIL_PORT=587
   MAIL_USE_TLS=True
   MAIL_USERNAME=your_email@gmail.com
   MAIL_PASSWORD=your_gmail_app_password_here
   ```

   > **Important**:
   >
   > - Never commit the `.env` file to version control (it's already in `.gitignore`)
   > - For Gmail, you need to generate an [App Password](https://support.google.com/accounts/answer/185833) instead of your regular password
   > - Generate a strong random string for `FLASK_SECRET_KEY` (you can use `python -c "import secrets; print(secrets.token_hex(32))"`)

### 5. Database Setup

1. **Create MySQL Database:**

   ```sql
   CREATE DATABASE attendance_system;
   ```

2. **Initialize Database:**
   - The database tables will be created automatically when you run the application
   - Or manually run `schema.sql` if needed

### 6. Run the Application

```bash
python app.py
```

The application will be available at `http://localhost:5000`

## 📖 Usage Guide

### For Faculty

1. **Registration/Login**

   - Register a new faculty account or login with existing credentials
   - Access the dashboard to view statistics

2. **Create Classes**

   - Navigate to "Classes" → "Add New Class"
   - Enter class name, subject code, academic year
   - Optionally set class schedule

3. **Add Students**

   - Open a class → "Add Student"
   - Enter student roll number (system checks if student exists)
   - For new students, provide full details
   - Upload 10 photos per student for face recognition

4. **Take Attendance**

   - Open class → "Take Attendance"
   - Webcam will activate
   - System automatically recognizes faces and marks attendance
   - Press 'q' to quit attendance mode

5. **View Reports**
   - Access attendance records by date
   - Export to Excel or email reports
   - View detailed analytics in Reports section

### For Students

- Students are managed by faculty members
- Each student needs 10 photos uploaded for accurate face recognition
- Attendance is automatically marked when face is detected

## 📁 Project Structure

```
FaceAttend/
├── app.py                 # Main Flask application
├── config.py              # Configuration settings
├── database.py            # Database manager and operations
├── schema.sql             # Database schema
├── requirements.txt       # Python dependencies
├── README.md             # This file
├── data/                 # Data storage
│   ├── student_images/   # Student face photos
│   └── classes/         # Attendance Excel files
└── templates/           # HTML templates
    ├── base.html
    ├── dashboard.html
    ├── login.html
    ├── classes.html
    └── ...
```

## 🔒 Security Features

- Password hashing using SHA-256
- Session-based authentication
- Anti-spoofing detection (DeepFace)
- SQL injection prevention (parameterized queries)
- Access control (faculty can only access their own classes)

## ⚙️ Configuration

### Environment Variables

All sensitive configuration is managed through the `.env` file. See the [Installation](#-installation) section for setup instructions.

**Required Variables:**

- `MYSQL_HOST`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE` - Database connection
- `FLASK_SECRET_KEY` - Session encryption key
- `MAIL_USERNAME`, `MAIL_PASSWORD` - Email credentials (optional, for password reset and reports)

**Optional Variables:**

- `FLASK_DEBUG` - Set to `True` for development, `False` for production
- `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USE_TLS` - Email server settings (defaults provided)

### Face Recognition Settings

- Confidence threshold: 0.6 (adjustable in `app.py` line 446)
- Number of student photos: 10 (adjustable in `app.py` line 769)
- Frame analysis interval: Every 5 frames (adjustable in `app.py` line 389)

## 🐛 Troubleshooting

### Common Issues

1. **Database Connection Error**

   - Verify MySQL is running
   - Check credentials in `config.py` or `database.py`
   - Ensure database exists

2. **Face Recognition Not Working**

   - Ensure webcam is connected and accessible
   - Check that students have photos uploaded
   - Verify `face_recognition` library is properly installed

3. **DeepFace Import Error**

   - DeepFace is optional but recommended for anti-spoofing
   - If not available, system will work without anti-spoofing
   - Install TensorFlow and PyTorch if needed

4. **Email Not Sending**
   - Verify email credentials
   - For Gmail, use App Password (not regular password)
   - Check firewall/network settings

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📝 License

This project is open source and available under the [MIT License](LICENSE).

## 👨‍💻 Author

Developed as a software engineering project for educational purposes.

## 🙏 Acknowledgments

- `face_recognition` library by Adam Geitgey
- DeepFace for anti-spoofing capabilities
- Flask community for excellent documentation
- OpenCV for computer vision tools

## 📧 Support

For issues, questions, or contributions, please open an issue on GitHub.

---

**Note**: This system is designed for educational use. Ensure compliance with privacy laws and regulations (such as GDPR, FERPA) when deploying in production environments.
