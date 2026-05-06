from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Student(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    roll_no = db.Column(db.String(20), unique=True, nullable=False)
    class_num = db.Column(db.String(10), nullable=False)
    stream = db.Column(db.String(20), nullable=True)
    results = db.relationship('Result', backref='student', lazy=True)

class Result(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False)
    exam_type = db.Column(db.String(50), nullable=False)  # Unit Test, Mid Term, Final
    exam_date = db.Column(db.DateTime, default=datetime.utcnow)
    total_marks = db.Column(db.Integer)
    total_max = db.Column(db.Integer)
    percentage = db.Column(db.Float)
    division = db.Column(db.String(30))
    subjects = db.relationship('SubjectMark', backref='result', lazy=True)

class SubjectMark(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    result_id = db.Column(db.Integer, db.ForeignKey('result.id'), nullable=False)
    subject = db.Column(db.String(50), nullable=False)
    marks = db.Column(db.Integer, nullable=False)
    max_marks = db.Column(db.Integer, default=100)
    grade = db.Column(db.String(5))
    passed = db.Column(db.Boolean)