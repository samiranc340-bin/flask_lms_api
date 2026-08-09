from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt, get_jwt_identity
from marshmallow import ValidationError
from functools import wraps
from database import db
from models import User, Course, Assignment, Submission, Enrollment, Attendance, Announcement, Exam, Question, ExamSubmission
from schemas import (
    course_schema, courses_schema, 
    assignment_schema, assignments_schema, 
    submissions_schema, submission_schema, submission_grade_schema,
    enrollment_schema, enrollments_schema,
    attendance_list_schema, 
    announcement_schema, announcements_schema,
    exam_schema, exams_schema, question_schema, exam_submissions_schema
)

teacher_bp = Blueprint('teachers', __name__)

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

# 1. Create new course (Teacher assigns themselves as owner)
@teacher_bp.route('/me/courses', methods=['POST'])
@role_required('teacher')
def create_my_course():
    try:
        data = course_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify(err.messages), 400

    user = get_current_user()
    new_course = Course(**data, teacher_id=user.id)
    db.session.add(new_course)
    db.session.commit()
    
    return jsonify(course_schema.dump(new_course)), 201

# 2. List teacher's courses
@teacher_bp.route('/me/courses', methods=['GET'])
@role_required('teacher')
def get_my_courses():
    user = get_current_user()
    courses = Course.query.filter_by(teacher_id=user.id).all()
    return jsonify(courses_schema.dump(courses)), 200

# 3. Create assignment for a specific course (Must own the course)
@teacher_bp.route('/me/courses/<string:course_id>/assignments', methods=['POST'])
@role_required('teacher')
def create_assignment(course_id):
    user = get_current_user()
    course = Course.query.filter_by(id=course_id, teacher_id=user.id).first()
    
    if not course:
        return jsonify({"error": "Course not found or you do not have permission to manage it"}), 404

    try:
        data = assignment_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify(err.messages), 400

    new_assignment = Assignment(**data, course_id=course.id, created_by=user.id)
    db.session.add(new_assignment)
    db.session.commit()

    return jsonify(assignment_schema.dump(new_assignment)), 201

# 4. List all assignments created by this teacher
@teacher_bp.route('/me/assignments', methods=['GET'])
@role_required('teacher')
def get_my_assignments():
    user = get_current_user()
    assignments = Assignment.query.filter_by(created_by=user.id).all()
    return jsonify(assignments_schema.dump(assignments)), 200

# 5. View submissions for an assignment
@teacher_bp.route('/me/assignments/<string:assignment_id>/submissions', methods=['GET'])
@role_required('teacher')
def get_assignment_submissions(assignment_id):
    user = get_current_user()
    assignment = Assignment.query.filter_by(id=assignment_id, created_by=user.id).first()
    
    if not assignment:
        return jsonify({"error": "Assignment not found or unauthorized"}), 404

    return jsonify(submissions_schema.dump(assignment.submissions)), 200

# 6. Grade a submission (0-100)
@teacher_bp.route('/me/submissions/<string:submission_id>/grade', methods=['PUT'])
@role_required('teacher')
def grade_submission(submission_id):
    user = get_current_user()
    
    # Join to ensure the teacher owns the assignment this submission belongs to
    submission = Submission.query.join(Assignment).filter(
        Submission.id == submission_id,
        Assignment.created_by == user.id
    ).first()

    if not submission:
        return jsonify({"error": "Submission not found or unauthorized"}), 404

    try:
        data = submission_grade_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify(err.messages), 400

    submission.grade = data['grade']
    db.session.commit()

    return jsonify(submission_schema.dump(submission)), 200

# 7. Enroll a student in a course (Teacher controlled)
@teacher_bp.route('/me/courses/<string:course_id>/enroll/<int:student_id>', methods=['POST'])
@role_required('teacher')
def enroll_student(course_id, student_id):
    user = get_current_user()
    course = Course.query.filter_by(id=course_id, teacher_id=user.id).first()
    
    if not course:
        return jsonify({"error": "Course not found or unauthorized"}), 404

    # Ensure the user exists and is a student
    student_user = User.query.filter_by(id=student_id, role='student').first()
    if not student_user:
        return jsonify({"error": "Student ID is invalid or user is not a student"}), 404

    existing_enrollment = Enrollment.query.filter_by(student_id=student_id, course_id=course_id).first()
    if existing_enrollment:
        if existing_enrollment.status == 'dropped':
            existing_enrollment.status = 'active'
            db.session.commit()
            return jsonify({"message": "Re-enrolled student successfully"}), 200
        return jsonify({"error": "Student is already actively enrolled"}), 400

    new_enrollment = Enrollment(student_id=student_id, course_id=course_id)
    db.session.add(new_enrollment)
    db.session.commit()
    
    return jsonify(enrollment_schema.dump(new_enrollment)), 201

# 8. List students enrolled in a course
@teacher_bp.route('/me/courses/<string:course_id>/students', methods=['GET'])
@role_required('teacher')
def get_course_students(course_id):
    user = get_current_user()
    course = Course.query.filter_by(id=course_id, teacher_id=user.id).first()
    if not course: return jsonify({"error": "Course not found or unauthorized"}), 404

    enrollments = Enrollment.query.filter_by(course_id=course.id, status='active').all()
    return jsonify(enrollments_schema.dump(enrollments)), 200

# 9. Mark attendance for multiple students (Bulk)
@teacher_bp.route('/me/courses/<string:course_id>/attendance', methods=['POST'])
@role_required('teacher')
def mark_attendance(course_id):
    user = get_current_user()
    course = Course.query.filter_by(id=course_id, teacher_id=user.id).first()
    if not course: return jsonify({"error": "Course not found or unauthorized"}), 404

    try:
        data_list = attendance_list_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify(err.messages), 400

    for data in data_list:
        existing = Attendance.query.filter_by(
            student_id=data['student_id'], 
            course_id=course.id, 
            date=data['date']
        ).first()

        if existing:
            existing.status = data['status']
        else:
            new_record = Attendance(**data, course_id=course.id)
            db.session.add(new_record)

    db.session.commit()
    return jsonify({"message": "Attendance marked successfully"}), 200

# 10. View attendance records for a course
@teacher_bp.route('/me/courses/<string:course_id>/attendance', methods=['GET'])
@role_required('teacher')
def get_attendance(course_id):
    user = get_current_user()
    course = Course.query.filter_by(id=course_id, teacher_id=user.id).first()
    if not course: return jsonify({"error": "Course not found or unauthorized"}), 404

    records = Attendance.query.filter_by(course_id=course.id).all()
    return jsonify(attendance_list_schema.dump(records)), 200

# 11. Post announcement
@teacher_bp.route('/me/courses/<string:course_id>/announcements', methods=['POST'])
@role_required('teacher')
def create_announcement(course_id):
    user = get_current_user()
    course = Course.query.filter_by(id=course_id, teacher_id=user.id).first()
    if not course: return jsonify({"error": "Course not found or unauthorized"}), 404

    try:
        data = announcement_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify(err.messages), 400

    announcement = Announcement(**data, course_id=course.id, teacher_id=user.id)
    db.session.add(announcement)
    db.session.commit()
    
    return jsonify(announcement_schema.dump(announcement)), 201

# 12. View all announcements
@teacher_bp.route('/me/courses/<string:course_id>/announcements', methods=['GET'])
@role_required('teacher')
def get_announcements(course_id):
    user = get_current_user()
    course = Course.query.filter_by(id=course_id, teacher_id=user.id).first()
    if not course: return jsonify({"error": "Course not found or unauthorized"}), 404

    announcements = Announcement.query.filter_by(course_id=course.id).all()
    return jsonify(announcements_schema.dump(announcements)), 200

# 13. Create an exam
@teacher_bp.route('/me/courses/<string:course_id>/exams', methods=['POST'])
@role_required('teacher')
def create_exam(course_id):
    user = get_current_user()
    course = Course.query.filter_by(id=course_id, teacher_id=user.id).first()
    if not course: return jsonify({"error": "Course not found or unauthorized"}), 404

    try:
        data = exam_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify(err.messages), 400

    new_exam = Exam(**data, course_id=course.id, teacher_id=user.id)
    db.session.add(new_exam)
    db.session.commit()
    
    return jsonify(exam_schema.dump(new_exam)), 201

# 14. Add a question to an exam
@teacher_bp.route('/me/exams/<string:exam_id>/questions', methods=['POST'])
@role_required('teacher')
def add_question(exam_id):
    user = get_current_user()
    exam = Exam.query.filter_by(id=exam_id, teacher_id=user.id).first()
    if not exam: return jsonify({"error": "Exam not found or unauthorized"}), 404

    try:
        data = question_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify(err.messages), 400

    new_question = Question(**data, exam_id=exam.id)
    exam.total_marks += new_question.marks # Automatically update the exam's total possible score
    
    db.session.add(new_question)
    db.session.commit()

    return jsonify(question_schema.dump(new_question)), 201

# 15. View all submissions for an exam
@teacher_bp.route('/me/exams/<string:exam_id>/submissions', methods=['GET'])
@role_required('teacher')
def get_exam_submissions(exam_id):
    user = get_current_user()
    exam = Exam.query.filter_by(id=exam_id, teacher_id=user.id).first()
    if not exam: return jsonify({"error": "Exam not found or unauthorized"}), 404

    submissions = ExamSubmission.query.filter_by(exam_id=exam.id).all()
    return jsonify(exam_submissions_schema.dump(submissions)), 200