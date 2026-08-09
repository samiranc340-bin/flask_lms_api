from flask import Blueprint, request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token
from database import db
from models import User, Student, Teacher

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/signup', methods=['POST'])
def signup():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    role = data.get('role')
    name = data.get('name')

    if not email or not password or not role or not name:
        return jsonify({"error": "Missing required fields (email, password, role, name)"}), 400

    if role not in ['student', 'teacher']:
        return jsonify({"error": "Role must be 'student' or 'teacher'"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 400

    # 1. Create the Auth User with a hashed password
    hashed_password = generate_password_hash(password)
    new_user = User(email=email, password_hash=hashed_password, role=role)
    db.session.add(new_user)

    # 2. Automatically create their profile based on role
    if role == 'student':
        profile = Student(name=name, email=email, age=data.get('age', 18))
        db.session.add(profile)
    elif role == 'teacher':
        profile = Teacher(name=name, email=email, specialization=data.get('specialization', 'General'))
        db.session.add(profile)

    db.session.commit()
    return jsonify({"message": f"{role.capitalize()} registered successfully!"}), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')

    user = User.query.filter_by(email=email).first()

    # Verify user exists and password matches the hash
    if not user or not check_password_hash(user.password_hash, password):
        return jsonify({"error": "Invalid email or password"}), 401

    # Generate JWT Token and embed the user's role inside the token payload (claims)
    access_token = create_access_token(identity=user.email, additional_claims={"role": user.role})
    
    return jsonify({
        "message": "Login successful",
        "access_token": access_token,
        "role": user.role
    }), 200