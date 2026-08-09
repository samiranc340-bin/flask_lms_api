from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from marshmallow import ValidationError
from functools import wraps
from datetime import datetime, timedelta
from database import db
from models import User, Course, Assignment, Submission, Enrollment, Attendance, Announcement, Exam, Question, ExamSubmission
from schemas import (
    courses_schema, 
    assignments_schema, 
    submissions_schema, 
    submission_schema,
    enrollments_schema,
    attendance_list_schema,
    announcements_schema,
    exams_schema,
    exam_submission_schema
)

student_bp = Blueprint('students', __name__)

def role_required(required_role):
    def wrapper(fn):
        @wraps(fn)
        @jwt_required()
        def decorator(*args, **kwargs):
            if get_jwt().get("role") != required_role:
                return jsonify({"error": f"Access denied: {required_role}s only"}), 403
            return fn(*args, **kwargs)
        return decorator
    return wrapper

def get_current_user():
    return User.query.filter_by(email=get_jwt_identity()).first()


# 1. List courses student is actively enrolled in
@student_bp.route('/me/courses', methods=['GET'])
@role_required('student')
def get_my_courses():
    user = get_current_user()
    enrollments = Enrollment.query.filter_by(student_id=user.id, status='active').all()
    return jsonify(enrollments_schema.dump(enrollments)), 200

# 2. List assignments for enrolled courses
@student_bp.route('/me/assignments', methods=['GET'])
@role_required('student')
def get_my_assignments():
    user = get_current_user()
    active_enrollments = Enrollment.query.filter_by(student_id=user.id, status='active').all()
    course_ids = [enrollment.course_id for enrollment in active_enrollments]
    
    assignments = Assignment.query.filter(Assignment.course_id.in_(course_ids)).all()
    return jsonify(assignments_schema.dump(assignments)), 200

# 3. Submit work for assignment
@student_bp.route('/me/assignments/<string:assignment_id>/submit', methods=['POST'])
@role_required('student')
def submit_assignment(assignment_id):
    user = get_current_user()
    
    assignment = Assignment.query.filter_by(id=assignment_id).first()
    if not assignment:
        return jsonify({"error": "Assignment not found"}), 404

    active_enrollment = Enrollment.query.filter_by(
        student_id=user.id, course_id=assignment.course_id, status='active'
    ).first()
    
    if not active_enrollment:
        return jsonify({"error": "You do not have an active enrollment in this course"}), 403

    if datetime.utcnow() > assignment.due_date:
        return jsonify({"error": "Cannot submit: Past due date"}), 400

    try:
        data = submission_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify(err.messages), 400

    existing_submission = Submission.query.filter_by(student_id=user.id, assignment_id=assignment.id).first()
    
    if existing_submission:
        existing_submission.content = data['content']
        existing_submission.submitted_at = datetime.utcnow()
        db.session.commit()
        return jsonify({"message": "Submission updated successfully", "submission": submission_schema.dump(existing_submission)}), 200

    new_submission = Submission(
        student_id=user.id, 
        assignment_id=assignment.id, 
        content=data['content']
    )
    db.session.add(new_submission)
    db.session.commit()

    return jsonify(submission_schema.dump(new_submission)), 201

# 4. List student's submissions
@student_bp.route('/me/submissions', methods=['GET'])
@role_required('student')
def get_my_submissions():
    user = get_current_user()
    submissions = Submission.query.filter_by(student_id=user.id).all()
    return jsonify(submissions_schema.dump(submissions)), 200

# 5. View grades for all submissions
@student_bp.route('/me/grades', methods=['GET'])
@role_required('student')
def get_my_grades():
    user = get_current_user()
    submissions = Submission.query.filter(Submission.student_id == user.id, Submission.grade.isnot(None)).all()
    
    grades_report = []
    for sub in submissions:
        grades_report.append({
            "assignment_title": sub.assignment.title,
            "course_name": sub.assignment.course.name,
            "grade": sub.grade
        })

    return jsonify(grades_report), 200

# 6. View own attendance records
@student_bp.route('/me/attendance', methods=['GET'])
@role_required('student')
def get_my_attendance():
    user = get_current_user()
    records = Attendance.query.filter_by(student_id=user.id).all()
    return jsonify(attendance_list_schema.dump(records)), 200

# 7. View announcements for a course
@student_bp.route('/me/courses/<string:course_id>/announcements', methods=['GET'])
@role_required('student')
def get_course_announcements(course_id):
    user = get_current_user()
    active_enrollment = Enrollment.query.filter_by(student_id=user.id, course_id=course_id, status='active').first()
    if not active_enrollment:
        return jsonify({"error": "You do not have active access to this course's announcements"}), 403

    announcements = Announcement.query.filter_by(course_id=course_id).all()
    return jsonify(announcements_schema.dump(announcements)), 200

# 8. View available exams for a course
@student_bp.route('/me/courses/<string:course_id>/exams', methods=['GET'])
@role_required('student')
def get_course_exams(course_id):
    user = get_current_user()
    active_enrollment = Enrollment.query.filter_by(student_id=user.id, course_id=course_id, status='active').first()
    
    if not active_enrollment:
        return jsonify({"error": "You do not have active access to this course"}), 403

    exams = Exam.query.filter_by(course_id=course_id).all()
    return jsonify(exams_schema.dump(exams)), 200

# 9. Submit exam answers (Auto-graded)
@student_bp.route('/me/exams/<string:exam_id>/submit', methods=['POST'])
@role_required('student')
def submit_exam(exam_id):
    user = get_current_user()
    exam = Exam.query.filter_by(id=exam_id).first()
    
    if not exam: return jsonify({"error": "Exam not found"}), 404

    active_enrollment = Enrollment.query.filter_by(student_id=user.id, course_id=exam.course_id, status='active').first()
    if not active_enrollment: return jsonify({"error": "You are not enrolled in this course"}), 403

    # Rule 1: Attempt only once
    if ExamSubmission.query.filter_by(student_id=user.id, exam_id=exam.id).first():
        return jsonify({"error": "You have already submitted this exam"}), 400

    # Rule 2: Lock submissions before start time or after duration expires
    now = datetime.utcnow()
    exam_end_time = exam.exam_date + timedelta(minutes=exam.duration_minutes)
    
    if now < exam.exam_date:
        return jsonify({"error": "The exam has not started yet"}), 403
    if now > exam_end_time:
        return jsonify({"error": "The exam submission period has closed"}), 403

    try:
        data = request.get_json()
        student_answers = data.get("answers", {})
    except Exception:
        return jsonify({"error": "Invalid JSON format"}), 400

    # Rule 3: Auto-grade the submission
    calculated_score = 0
    questions = Question.query.filter_by(exam_id=exam.id).all()
    
    for question in questions:
        student_answer = student_answers.get(question.id)
        if student_answer == question.correct_answer:
            calculated_score += question.marks

    new_submission = ExamSubmission(
        exam_id=exam.id,
        student_id=user.id,
        answers=student_answers,
        score=calculated_score
    )
    db.session.add(new_submission)
    db.session.commit()

    return jsonify({
        "message": "Exam submitted successfully",
        "score": calculated_score,
        "total_marks": exam.total_marks
    }), 201

# 10. View exam result (Score & Feedback)
@student_bp.route('/me/exams/<string:exam_id>/result', methods=['GET'])
@role_required('student')
def get_exam_result(exam_id):
    user = get_current_user()
    submission = ExamSubmission.query.filter_by(student_id=user.id, exam_id=exam_id).first()
    
    if not submission:
        return jsonify({"error": "No submission found for this exam"}), 404

    return jsonify(exam_submission_schema.dump(submission)), 200