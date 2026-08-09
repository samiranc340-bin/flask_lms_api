from flask import Flask, jsonify
from flask_jwt_extended import JWTManager
from database import db
import models

# Import Blueprints
from blueprints.students import student_bp
from blueprints.courses import course_bp
from blueprints.teachers import teacher_bp
from blueprints.auth import auth_bp

app = Flask(__name__)

# Configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///students.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# IMPORTANT: You must set a secret key for JWT to work!
app.config['JWT_SECRET_KEY'] = 'my-super-secret-key' 

# Initialize database and JWT manager
db.init_app(app)
jwt = JWTManager(app)

# Register Blueprints
app.register_blueprint(student_bp, url_prefix='/students')
app.register_blueprint(course_bp, url_prefix='/courses')
app.register_blueprint(teacher_bp, url_prefix='/teachers')
app.register_blueprint(auth_bp, url_prefix='/auth')  # <-- This fixes the 404 error!

# Auto-create database tables
with app.app_context():
    db.create_all()

@app.route('/', methods=['GET'])
def root():
    return jsonify({"message": "Welcome to the Flask Student & Teacher Management API"}), 200

if __name__ == '__main__':
    app.run(debug=True, port=5000)