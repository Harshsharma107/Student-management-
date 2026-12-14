"""Idempotent database seed service for demo & SRE lab initialization."""

import logging
from datetime import date, timedelta
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models import Attendance, Course, Mark, Student, Teacher, User

logger = logging.getLogger(__name__)
settings = get_settings()


def calculate_grade(percentage: float) -> str:
    """Map numeric percentage to a standard academic letter grade."""
    if percentage >= 90:
        return "A+"
    if percentage >= 80:
        return "A"
    if percentage >= 70:
        return "B"
    if percentage >= 60:
        return "C"
    if percentage >= 50:
        return "D"
    return "F"


def seed_initial_data(db: Session) -> None:
    """Populate initial admin account and sample academic data if DB is empty."""
    # Create default admin user when DEFAULT_ADMIN_PASSWORD is provided via env
    admin = db.query(User).filter(User.username == settings.DEFAULT_ADMIN_USERNAME).first()
    if admin is None:
        if settings.DEFAULT_ADMIN_PASSWORD:
            admin = User(
                username=settings.DEFAULT_ADMIN_USERNAME,
                email=settings.DEFAULT_ADMIN_EMAIL,
                full_name="System Administrator",
                hashed_password=hash_password(settings.DEFAULT_ADMIN_PASSWORD),
                role="admin",
                is_active=True,
            )
            db.add(admin)
            db.flush()
            logger.info("Created default admin user '%s'", settings.DEFAULT_ADMIN_USERNAME)
        else:
            logger.warning(
                "DEFAULT_ADMIN_PASSWORD is not set; skipping automatic admin user creation."
            )

    if not settings.SEED_DEMO_DATA:
        db.commit()
        return

    # Optional secondary staff user for RBAC labs when DEFAULT_STAFF_PASSWORD is set
    if settings.DEFAULT_STAFF_PASSWORD:
        staff = db.query(User).filter(User.username == settings.DEFAULT_STAFF_USERNAME).first()
        if staff is None:
            db.add(
                User(
                    username=settings.DEFAULT_STAFF_USERNAME,
                    email=settings.DEFAULT_STAFF_EMAIL,
                    full_name="Academic Registrar",
                    hashed_password=hash_password(settings.DEFAULT_STAFF_PASSWORD),
                    role="staff",
                    is_active=True,
                )
            )

    # Seed academic records only when teachers & students tables are empty
    if db.query(Teacher).count() > 0 or db.query(Student).count() > 0:
        db.commit()
        return

    logger.info("Seeding initial teachers, courses, students, attendance, and marks...")

    teachers = [
        Teacher(
            employee_id="FAC-101",
            full_name="Dr. Elena Vance",
            email="elena.vance@edupulse.edu",
            phone="+1-555-0101",
            department="Computer Science",
            specialization="Distributed Systems & SRE",
            hire_date=date(2020, 8, 15),
        ),
        Teacher(
            employee_id="FAC-102",
            full_name="Prof. Marcus Chen",
            email="marcus.chen@edupulse.edu",
            phone="+1-555-0102",
            department="Data Science",
            specialization="Machine Learning & Analytics",
            hire_date=date(2021, 1, 10),
        ),
        Teacher(
            employee_id="FAC-103",
            full_name="Dr. Priya Nair",
            email="priya.nair@edupulse.edu",
            phone="+1-555-0103",
            department="Cloud Engineering",
            specialization="Kubernetes & Cloud Infrastructure",
            hire_date=date(2022, 3, 22),
        ),
        Teacher(
            employee_id="FAC-104",
            full_name="Prof. David Miller",
            email="david.miller@edupulse.edu",
            phone="+1-555-0104",
            department="Cybersecurity",
            specialization="Network & Application Security",
            hire_date=date(2019, 9, 5),
        ),
    ]
    db.add_all(teachers)
    db.flush()

    courses = [
        Course(
            code="CS-101",
            name="Software Engineering & APIs",
            description="RESTful APIs, relational databases, testing, and clean architecture.",
            credits=4,
            department="Computer Science",
            teacher_id=teachers[0].id,
        ),
        Course(
            code="SRE-301",
            name="Site Reliability Engineering",
            description="Observability, Prometheus, Grafana, SLOs, Docker, and Kubernetes.",
            credits=4,
            department="Cloud Engineering",
            teacher_id=teachers[2].id,
        ),
        Course(
            code="DS-202",
            name="Applied Data Analytics",
            description="Statistical modeling, SQL analytics, and Python data pipelines.",
            credits=3,
            department="Data Science",
            teacher_id=teachers[1].id,
        ),
        Course(
            code="SEC-401",
            name="Cloud & App Security",
            description="Authentication, JWT, RBAC, secrets management, and threat modeling.",
            credits=3,
            department="Cybersecurity",
            teacher_id=teachers[3].id,
        ),
    ]
    db.add_all(courses)
    db.flush()

    today = date.today()
    sample_students = [
        ("STU-2026-001", "Aarav Sharma", "aarav.sharma@student.edu", "+1-555-1001", date(2004, 3, 14), "Male", "42 Oakridge Ave, Austin, TX", courses[0].id, today - timedelta(days=45), "Active"),
        ("STU-2026-002", "Sophia Martinez", "sophia.m@student.edu", "+1-555-1002", date(2003, 11, 2), "Female", "118 Pine St, Seattle, WA", courses[1].id, today - timedelta(days=38), "Active"),
        ("STU-2026-003", "Liam O'Connor", "liam.oconnor@student.edu", "+1-555-1003", date(2004, 7, 21), "Male", "77 Harbor Blvd, Boston, MA", courses[1].id, today - timedelta(days=30), "Active"),
        ("STU-2026-004", "Maya Patel", "maya.patel@student.edu", "+1-555-1004", date(2004, 1, 9), "Female", "205 Cedar Ln, San Jose, CA", courses[2].id, today - timedelta(days=25), "Active"),
        ("STU-2026-005", "Noah Williams", "noah.w@student.edu", "+1-555-1005", date(2003, 5, 19), "Male", "910 Maple Dr, Denver, CO", courses[0].id, today - timedelta(days=20), "Active"),
        ("STU-2026-006", "Zoe Kim", "zoe.kim@student.edu", "+1-555-1006", date(2004, 9, 28), "Female", "33 Birch Ct, Chicago, IL", courses[3].id, today - timedelta(days=14), "Active"),
        ("STU-2026-007", "Ethan Brooks", "ethan.brooks@student.edu", "+1-555-1007", date(2003, 12, 5), "Male", "640 Elm St, Atlanta, GA", courses[2].id, today - timedelta(days=10), "Active"),
        ("STU-2026-008", "Olivia Rossi", "olivia.rossi@student.edu", "+1-555-1008", date(2004, 4, 17), "Female", "15 Sunset Way, Miami, FL", courses[1].id, today - timedelta(days=5), "Active"),
    ]

    students = []
    for code, name, email, phone, dob, gender, addr, cid, adm, st in sample_students:
        student = Student(
            student_id=code,
            full_name=name,
            email=email,
            phone_number=phone,
            date_of_birth=dob,
            gender=gender,
            address=addr,
            course_id=cid,
            admission_date=adm,
            status=st,
        )
        students.append(student)
    db.add_all(students)
    db.flush()

    # Seed 5 recent days of attendance
    attendance_rows = []
    for day_offset in range(4, -1, -1):
        att_date = today - timedelta(days=day_offset)
        for idx, stu in enumerate(students):
            if stu.course_id is None:
                continue
            # Realistic ~88% attendance pattern
            status_val = "Absent" if (idx + day_offset) % 7 == 0 else "Present"
            attendance_rows.append(
                Attendance(
                    student_id=stu.id,
                    course_id=stu.course_id,
                    attendance_date=att_date,
                    status=status_val,
                    remarks="On time" if status_val == "Present" else "Notified absence",
                    recorded_by=admin.id if admin else None,
                )
            )
    db.add_all(attendance_rows)

    # Seed marks for each student
    subjects_by_course = {
        courses[0].id: [("Backend Architecture", 88, 100), ("Database Design", 92, 100)],
        courses[1].id: [("Prometheus & Grafana", 94, 100), ("Kubernetes Operations", 86, 100)],
        courses[2].id: [("Statistical Inference", 81, 100), ("Python Data Pipelines", 90, 100)],
        courses[3].id: [("Auth & Cryptography", 91, 100), ("Cloud Security", 85, 100)],
    }

    marks_rows = []
    for idx, stu in enumerate(students):
        if stu.course_id is None:
            continue
        for subj, base_score, max_score in subjects_by_course.get(stu.course_id, []):
            adjusted = min(max_score, max(45.0, float(base_score - (idx % 4) * 3)))
            marks_rows.append(
                Mark(
                    student_id=stu.id,
                    course_id=stu.course_id,
                    subject_name=subj,
                    exam_type="Midterm" if "Design" in subj or "Operations" in subj else "Final",
                    marks_obtained=adjusted,
                    max_marks=float(max_score),
                    exam_date=today - timedelta(days=3),
                    remarks="Good progress",
                    recorded_by=admin.id if admin else None,
                )
            )
    db.add_all(marks_rows)
    db.commit()
    logger.info("Initial seed data populated successfully.")
