from flask import Flask, render_template, request, jsonify, send_file
from models import db, Student, Result, SubjectMark
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from datetime import datetime
import os
import io
import warnings
warnings.filterwarnings('ignore')

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///school.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.secret_key = 'upboard2026'
db.init_app(app)

with app.app_context():
    db.create_all()

SUBJECTS = {
    '1': ['Hindi', 'English', 'Math', 'EVS', 'General Knowledge'],
    '2': ['Hindi', 'English', 'Math', 'EVS', 'General Knowledge'],
    '3': ['Hindi', 'English', 'Math', 'EVS', 'General Knowledge'],
    '4': ['Hindi', 'English', 'Math', 'EVS', 'General Knowledge'],
    '5': ['Hindi', 'English', 'Math', 'EVS', 'General Knowledge'],
    '6': ['Hindi', 'English', 'Math', 'Science', 'Social Science', 'Sanskrit'],
    '7': ['Hindi', 'English', 'Math', 'Science', 'Social Science', 'Sanskrit'],
    '8': ['Hindi', 'English', 'Math', 'Science', 'Social Science', 'Sanskrit'],
    '9': ['Hindi', 'English', 'Math', 'Science', 'Social Science', 'Sanskrit', 'Computer'],
    '10': ['Hindi', 'English', 'Math', 'Science', 'Social Science', 'Sanskrit', 'Computer'],
    '11_science': ['Hindi', 'English', 'Physics', 'Chemistry', 'Math', 'Biology'],
    '11_commerce': ['Hindi', 'English', 'Accountancy', 'Business Studies', 'Economics', 'Math'],
    '11_arts': ['Hindi', 'English', 'History', 'Geography', 'Civics', 'Economics'],
    '12_science': ['Hindi', 'English', 'Physics', 'Chemistry', 'Math', 'Biology'],
    '12_commerce': ['Hindi', 'English', 'Accountancy', 'Business Studies', 'Economics', 'Math'],
    '12_arts': ['Hindi', 'English', 'History', 'Geography', 'Civics', 'Economics'],
}

PASS_MARKS = 33

def get_grade(marks):
    if marks >= 75: return 'A+'
    elif marks >= 60: return 'A'
    elif marks >= 45: return 'B'
    elif marks >= 33: return 'C'
    else: return 'F'

def get_division(percentage):
    if percentage >= 60: return 'First Division'
    elif percentage >= 45: return 'Second Division'
    elif percentage >= 33: return 'Third Division'
    else: return 'Fail'

def get_feedback(subject, marks):
    if marks >= 75: return f"Excellent in {subject}!"
    elif marks >= 60: return f"Good in {subject}, keep it up!"
    elif marks >= 33: return f"{subject} mein aur mehnat karein."
    else: return f"{subject} mein improvement zaroori hai!"

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/teacher')
def teacher():
    return render_template('teacher.html')

@app.route('/get_subjects', methods=['POST'])
def get_subjects():
    data = request.json
    class_key = data.get('class_key', '1')
    return jsonify({'subjects': SUBJECTS.get(class_key, [])})

@app.route('/get_students', methods=['POST'])
def get_students():
    data = request.json
    class_key = data.get('class_key', '')
    cls = class_key.split('_')[0]
    stream = class_key.split('_')[1] if '_' in class_key else None
    query = Student.query.filter_by(class_num=cls)
    if stream:
        query = query.filter_by(stream=stream)
    students = query.all()
    return jsonify({'students': [{'id': s.id, 'name': s.name, 'roll_no': s.roll_no} for s in students]})

@app.route('/add_student', methods=['POST'])
def add_student():
    data = request.json
    existing = Student.query.filter_by(roll_no=data['roll_no']).first()
    if existing:
        return jsonify({'success': False, 'message': 'Roll number already exists!'})
    student = Student(
        name=data['name'],
        roll_no=data['roll_no'],
        class_num=data['class_num'],
        stream=data.get('stream')
    )
    db.session.add(student)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Student added!', 'id': student.id})

@app.route('/save_result', methods=['POST'])
def save_result():
    data = request.json
    student_id = data['student_id']
    exam_type = data['exam_type']
    marks_data = data['marks']
    class_key = data['class_key']
    subjects = SUBJECTS.get(class_key, [])

    total_marks = sum(int(marks_data.get(s, 0)) for s in subjects)
    total_max = len(subjects) * 100
    percentage = round((total_marks / total_max) * 100, 2)
    division = get_division(percentage)

    result = Result(
        student_id=student_id,
        exam_type=exam_type,
        total_marks=total_marks,
        total_max=total_max,
        percentage=percentage,
        division=division
    )
    db.session.add(result)
    db.session.flush()

    for subject in subjects:
        marks = int(marks_data.get(subject, 0))
        sm = SubjectMark(
            result_id=result.id,
            subject=subject,
            marks=marks,
            grade=get_grade(marks),
            passed=marks >= PASS_MARKS
        )
        db.session.add(sm)

    db.session.commit()
    return jsonify({'success': True, 'result_id': result.id})

@app.route('/get_result/<int:result_id>')
def get_result(result_id):
    result = Result.query.get_or_404(result_id)
    student = result.student
    subjects_data = []
    for sm in result.subjects:
        subjects_data.append({
            'subject': sm.subject,
            'marks': sm.marks,
            'max': sm.max_marks,
            'grade': sm.grade,
            'passed': sm.passed,
            'feedback': get_feedback(sm.subject, sm.marks)
        })

    sorted_s = sorted(subjects_data, key=lambda x: x['marks'])
    weak = sorted_s[0]['subject'] if sorted_s else ''
    strong = sorted_s[-1]['subject'] if sorted_s else ''

    # Trend - past results
    all_results = Result.query.filter_by(student_id=student.id).order_by(Result.exam_date).all()
    trend = [{'exam': r.exam_type, 'percentage': r.percentage, 'date': r.exam_date.strftime('%d %b')} for r in all_results]

    # Class rank
    cls = student.class_num
    stream = student.stream
    class_students = Student.query.filter_by(class_num=cls, stream=stream).all()
    student_percentages = []
    for s in class_students:
        latest = Result.query.filter_by(student_id=s.id, exam_type=result.exam_type).order_by(Result.exam_date.desc()).first()
        if latest:
            student_percentages.append((s.id, latest.percentage))
    student_percentages.sort(key=lambda x: x[1], reverse=True)
    rank = next((i+1 for i, (sid, _) in enumerate(student_percentages) if sid == student.id), 'N/A')
    class_avg = round(sum(p for _, p in student_percentages) / len(student_percentages), 2) if student_percentages else 0

    return jsonify({
        'student': {'name': student.name, 'roll_no': student.roll_no, 'class': cls, 'stream': stream or ''},
        'result': {
            'exam_type': result.exam_type,
            'total_marks': result.total_marks,
            'total_max': result.total_max,
            'percentage': result.percentage,
            'division': result.division,
            'overall_pass': all(sm.passed for sm in result.subjects)
        },
        'subjects': subjects_data,
        'weak_subject': weak,
        'strong_subject': strong,
        'rank': rank,
        'class_avg': class_avg,
        'trend': trend
    })

@app.route('/teacher_data', methods=['POST'])
def teacher_data():
    data = request.json
    class_key = data.get('class_key', '')
    exam_type = data.get('exam_type', 'Final')
    cls = class_key.split('_')[0]
    stream = class_key.split('_')[1] if '_' in class_key else None

    students = Student.query.filter_by(class_num=cls, stream=stream).all()
    student_list = []
    for s in students:
        latest = Result.query.filter_by(student_id=s.id, exam_type=exam_type).order_by(Result.exam_date.desc()).first()
        if latest:
            student_list.append({
                'name': s.name,
                'roll_no': s.roll_no,
                'percentage': latest.percentage,
                'division': latest.division,
                'pass': all(sm.passed for sm in latest.subjects)
            })

    student_list.sort(key=lambda x: x['percentage'], reverse=True)
    class_avg = round(sum(s['percentage'] for s in student_list) / len(student_list), 2) if student_list else 0
    weak_students = [s for s in student_list if s['percentage'] < 33]

    return jsonify({
        'students': student_list,
        'class_avg': class_avg,
        'total': len(student_list),
        'passed': len([s for s in student_list if s['pass']]),
        'weak_students': weak_students
    })

@app.route('/download_pdf/<int:result_id>')
def download_pdf(result_id):
    result = Result.query.get_or_404(result_id)
    student = result.student

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch)
    styles = getSampleStyleSheet()
    story = []

    # Title
    title_style = ParagraphStyle('title', fontSize=18, fontName='Helvetica-Bold', alignment=1, spaceAfter=6)
    sub_style = ParagraphStyle('sub', fontSize=11, alignment=1, spaceAfter=4, textColor=colors.grey)
    story.append(Paragraph("UP Board Result Card", title_style))
    story.append(Paragraph(f"Exam: {result.exam_type}  |  Date: {result.exam_date.strftime('%d %B %Y')}", sub_style))
    story.append(Spacer(1, 10))

    # Student Info
    info_data = [
        ['Student Name', student.name, 'Roll No', student.roll_no],
        ['Class', student.class_num, 'Stream', student.stream or 'N/A'],
    ]
    info_table = Table(info_data, colWidths=[1.3*inch, 2*inch, 1.3*inch, 2*inch])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#0f3460')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#0f3460')),
        ('TEXTCOLOR', (0,0), (0,-1), colors.white),
        ('TEXTCOLOR', (2,0), (2,-1), colors.white),
        ('FONTNAME', (0,0), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('PADDING', (0,0), (-1,-1), 8),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 14))

    # Subject Table
    subject_data = [['Subject', 'Marks', 'Max', 'Grade', 'Status']]
    for sm in result.subjects:
        subject_data.append([sm.subject, str(sm.marks), '100', sm.grade, 'Pass' if sm.passed else 'Fail'])

    subject_table = Table(subject_data, colWidths=[2.2*inch, 1*inch, 0.8*inch, 0.8*inch, 1*inch])
    subject_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f3460')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
        ('PADDING', (0,0), (-1,-1), 8),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8f9ff')]),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
        ('ALIGN', (1,0), (-1,-1), 'CENTER'),
    ]))
    story.append(subject_table)
    story.append(Spacer(1, 14))

    # Summary
    summary_data = [
        ['Total Marks', f"{result.total_marks}/{result.total_max}"],
        ['Percentage', f"{result.percentage}%"],
        ['Division', result.division],
        ['Result', 'PASS' if all(sm.passed for sm in result.subjects) else 'FAIL'],
    ]
    summary_table = Table(summary_data, colWidths=[2.5*inch, 2*inch])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f0f4ff')),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTNAME', (1,0), (1,-1), 'Helvetica'),
        ('FONTSIZE', (0,0), (-1,-1), 11),
        ('PADDING', (0,0), (-1,-1), 9),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
    ]))
    story.append(summary_table)

    doc.build(story)
    buffer.seek(0)
    return send_file(buffer, as_attachment=True,
                     download_name=f"result_{student.name}_{result.exam_type}.pdf",
                     mimetype='application/pdf')

if __name__ == '__main__':
    app.run(debug=True)