from marshmallow import Schema, fields, validate

class CourseSchema(Schema):
    id = fields.Str(dump_only=True)
    name = fields.Str(required=True)
    description = fields.Str()
    credits = fields.Int(required=True)
    teacher_id = fields.Int(dump_only=True) # Added to track which teacher owns the course

class TeacherSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(required=True)
    email = fields.Email(required=True)
    specialization = fields.Str(required=True)
    hired_date = fields.DateTime(dump_only=True)
    is_active = fields.Bool(dump_only=True)
    courses = fields.Nested(CourseSchema, many=True, dump_only=True)

class StudentSchema(Schema):
    id = fields.Str(dump_only=True)
    name = fields.Str(required=True)
    email = fields.Email(required=True)
    age = fields.Int(required=True)
    enrolled_date = fields.DateTime(dump_only=True)
    is_active = fields.Bool(dump_only=True)
    courses = fields.Nested(CourseSchema, many=True, dump_only=True)

# --- NEW LMS SCHEMAS ---

class AssignmentSchema(Schema):
    id = fields.Str(dump_only=True)
    title = fields.Str(required=True)
    description = fields.Str()
    due_date = fields.DateTime(required=True) # Validates standard date-time formats
    course_id = fields.Str(dump_only=True)
    created_by = fields.Int(dump_only=True)

class SubmissionSchema(Schema):
    id = fields.Str(dump_only=True)
    student_id = fields.Int(dump_only=True)
    assignment_id = fields.Str(dump_only=True)
    submitted_at = fields.DateTime(dump_only=True)
    content = fields.Str(required=True)
    # Enforces grades to be strictly between 0 and 100 (and allows null for ungraded)
    grade = fields.Int(validate=validate.Range(min=0, max=100), allow_none=True)


class EnrollmentSchema(Schema):
    id = fields.Str(dump_only=True)
    student_id = fields.Int(required=True)
    course_id = fields.Str(dump_only=True)
    enrolled_at = fields.DateTime(dump_only=True)
    status = fields.Str(validate=validate.OneOf(["active", "dropped"]))

class AttendanceSchema(Schema):
    id = fields.Str(dump_only=True)
    student_id = fields.Int(required=True)
    course_id = fields.Str(dump_only=True)
    date = fields.Date(required=True)
    status = fields.Str(required=True, validate=validate.OneOf(["present", "absent", "late"]))

class AnnouncementSchema(Schema):
    id = fields.Str(dump_only=True)
    course_id = fields.Str(dump_only=True)
    teacher_id = fields.Int(dump_only=True)
    message = fields.Str(required=True)
    created_at = fields.DateTime(dump_only=True)

# --- EXAM SCHEMAS ---

class QuestionSchema(Schema):
    id = fields.Str(dump_only=True)
    exam_id = fields.Str(dump_only=True)
    text = fields.Str(required=True)
    options = fields.List(fields.Str(), required=True)
    correct_answer = fields.Str(required=True)
    marks = fields.Int(required=True)

class ExamSchema(Schema):
    id = fields.Str(dump_only=True)
    course_id = fields.Str(dump_only=True)
    teacher_id = fields.Int(dump_only=True)
    title = fields.Str(required=True)
    description = fields.Str()
    total_marks = fields.Int(dump_only=True)
    exam_date = fields.DateTime(required=True)
    duration_minutes = fields.Int(required=True)
    questions = fields.Nested(QuestionSchema, many=True, dump_only=True)

class ExamSubmissionSchema(Schema):
    id = fields.Str(dump_only=True)
    exam_id = fields.Str(dump_only=True)
    student_id = fields.Int(dump_only=True)
    answers = fields.Dict(keys=fields.Str(), values=fields.Str(), required=True)
    submitted_at = fields.DateTime(dump_only=True)
    score = fields.Int(dump_only=True)    



# --- SCHEMA INSTANCES ---

student_schema = StudentSchema()
students_schema = StudentSchema(many=True)
student_update_schema = StudentSchema(partial=True)

teacher_schema = TeacherSchema()
teachers_schema = TeacherSchema(many=True)
teacher_update_schema = TeacherSchema(partial=True)

course_schema = CourseSchema()
courses_schema = CourseSchema(many=True)

assignment_schema = AssignmentSchema()
assignments_schema = AssignmentSchema(many=True)

submission_schema = SubmissionSchema()
submissions_schema = SubmissionSchema(many=True)
submission_grade_schema = SubmissionSchema(only=("grade",)) # Specialized schema just for the Grading endpoint

enrollment_schema = EnrollmentSchema()
enrollments_schema = EnrollmentSchema(many=True)

attendance_schema = AttendanceSchema()
attendance_list_schema = AttendanceSchema(many=True)

announcement_schema = AnnouncementSchema()
announcements_schema = AnnouncementSchema(many=True)

exam_schema = ExamSchema()
exams_schema = ExamSchema(many=True)

question_schema = QuestionSchema()
questions_schema = QuestionSchema(many=True)

exam_submission_schema = ExamSubmissionSchema()
exam_submissions_schema = ExamSubmissionSchema(many=True)