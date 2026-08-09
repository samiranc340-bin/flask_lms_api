from flask import Blueprint, request, jsonify
from marshmallow import ValidationError
from database import db
from models import Course
from schemas import course_schema, courses_schema

course_bp = Blueprint('courses', __name__)

@course_bp.route('/', methods=['POST'])
def create_course():
    try:
        data = course_schema.load(request.get_json())
    except ValidationError as err:
        return jsonify(err.messages), 400

    new_course = Course(**data)
    db.session.add(new_course)
    db.session.commit()
    
    return jsonify(course_schema.dump(new_course)), 201

@course_bp.route('/', methods=['GET'])
def get_courses():
    skip = request.args.get('skip', 0, type=int)
    limit = request.args.get('limit', 10, type=int)
    
    courses = Course.query.offset(skip).limit(limit).all()
    return jsonify(courses_schema.dump(courses)), 200