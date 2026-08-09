import uuid
from datetime import datetime
from database import db

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    email = db.Column(db.String, unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String, nullable=False)
    role = db.Column(db.String, nullable=False)

class Student(db.Model):
    __tablename__ = "students"
    id = db.Column(db.String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    name = db.Column(db.String, index=True, nullable=False)
    email = db.Column(db.String, unique=True, index=True, nullable=False)
    age = db.Column(db.Integer, nullable=False)
    enrolled_date = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

class Teacher(db.Model):
    __tablename__ = "teachers"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String, index=True, nullable=False)
    email = db.Column(db.String, unique=True, index=True, nullable=False)
    specialization = db.Column(db.String, nullable=False)
    hired_date = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

class Course(db.Model):
    __tablename__ = "courses"
    id = db.Column(db.String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    name = db.Column(db.String, index=True, nullable=False)
    description = db.Column(db.String)
    credits = db.Column(db.Integer, nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    assignments = db.relationship("Assignment", back_populates="course", cascade="all, delete-orphan")
    enrollments = db.relationship("Enrollment", back_populates="course", cascade="all, delete-orphan")
    announcements = db.relationship("Announcement", back_populates="course", cascade="all, delete-orphan")
    exams = db.relationship("Exam", back_populates="course", cascade="all, delete-orphan")

class Assignment(db.Model):
    __tablename__ = "assignments"
    id = db.Column(db.String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    title = db.Column(db.String, nullable=False)
    description = db.Column(db.String)
    due_date = db.Column(db.DateTime, nullable=False)
    course_id = db.Column(db.String, db.ForeignKey('courses.id'), nullable=False)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)

    course = db.relationship("Course", back_populates="assignments")
    submissions = db.relationship("Submission", back_populates="assignment", cascade="all, delete-orphan")

class Submission(db.Model):
    __tablename__ = "submissions"
    id = db.Column(db.String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    assignment_id = db.Column(db.String, db.ForeignKey('assignments.id'), nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    content = db.Column(db.Text, nullable=False)
    grade = db.Column(db.Integer, nullable=True) 
    assignment = db.relationship("Assignment", back_populates="submissions")

class Enrollment(db.Model):
    __tablename__ = "enrollments"
    id = db.Column(db.String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id = db.Column(db.String, db.ForeignKey('courses.id'), nullable=False)
    enrolled_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String, default="active")
    course = db.relationship("Course", back_populates="enrollments")

class Attendance(db.Model):
    __tablename__ = "attendance"
    id = db.Column(db.String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    course_id = db.Column(db.String, db.ForeignKey('courses.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String, nullable=False)

class Announcement(db.Model):
    __tablename__ = "announcements"
    id = db.Column(db.String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    course_id = db.Column(db.String, db.ForeignKey('courses.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    course = db.relationship("Course", back_populates="announcements")

# --- NEW EXAM MODELS ---

class Exam(db.Model):
    __tablename__ = "exams"
    id = db.Column(db.String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    course_id = db.Column(db.String, db.ForeignKey('courses.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String, nullable=False)
    description = db.Column(db.Text)
    total_marks = db.Column(db.Integer, default=0) # Auto-updates when questions are added
    exam_date = db.Column(db.DateTime, nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)

    course = db.relationship("Course", back_populates="exams")
    questions = db.relationship("Question", back_populates="exam", cascade="all, delete-orphan")
    submissions = db.relationship("ExamSubmission", back_populates="exam", cascade="all, delete-orphan")

class Question(db.Model):
    __tablename__ = "questions"
    id = db.Column(db.String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    exam_id = db.Column(db.String, db.ForeignKey('exams.id'), nullable=False)
    text = db.Column(db.String, nullable=False)
    options = db.Column(db.JSON, nullable=False) # Stores list of options e.g. ["A", "B", "C"]
    correct_answer = db.Column(db.String, nullable=False) 
    marks = db.Column(db.Integer, nullable=False, default=1)

    exam = db.relationship("Exam", back_populates="questions")

class ExamSubmission(db.Model):
    __tablename__ = "exam_submissions"
    id = db.Column(db.String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    exam_id = db.Column(db.String, db.ForeignKey('exams.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    answers = db.Column(db.JSON, nullable=False) # Format: {"question_id": "selected_option"}
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    score = db.Column(db.Integer, nullable=False, default=0)

    exam = db.relationship("Exam", back_populates="submissions")