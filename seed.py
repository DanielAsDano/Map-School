"""
Seed script for MapSchool.

Creates sample data: 1 admin, 2 teachers, 3 students, 3 buildings,
10 spaces, sample schedules, and sample notices for testing.

Usage:
    python seed.py
"""

from datetime import time
from app import create_app
from app.extensions import db
from app.models import User, AuthorizedEmail, Building, Space, Schedule, Notice


def seed():
    """Populate the database with sample data."""
    app = create_app()

    with app.app_context():
        db.create_all()

        # Check if already seeded
        if User.query.first():
            print('Database already contains data. Skipping seed.')
            return

        print('Seeding database...')

        # ─── Users ────────────────────────────────────────────
        emails = [
            'admin@mapschool.edu.mx',
            'teacher1@mapschool.edu.mx',
            'teacher2@mapschool.edu.mx',
            'student1@mapschool.edu.mx',
            'student2@mapschool.edu.mx',
            'student3@mapschool.edu.mx',
        ]

        # Authorize all emails
        for email in emails:
            db.session.add(AuthorizedEmail(email=email))

        admin = User(
            first_name='Admin', last_name='Principal',
            email='admin@mapschool.edu.mx', role='admin', status='active'
        )
        admin.set_password('admin123')

        t1 = User(
            first_name='Carlos', last_name='García',
            email='teacher1@mapschool.edu.mx', role='teacher', status='active'
        )
        t1.set_password('teacher123')

        t2 = User(
            first_name='María', last_name='López',
            email='teacher2@mapschool.edu.mx', role='teacher', status='active'
        )
        t2.set_password('teacher123')

        s1 = User(
            first_name='Juan', last_name='Hernández',
            email='student1@mapschool.edu.mx', role='student', status='active',
            student_code='20231001', group_name='7A'
        )
        s1.set_password('student123')

        s2 = User(
            first_name='Ana', last_name='Martínez',
            email='student2@mapschool.edu.mx', role='student', status='active',
            student_code='20231002', group_name='7A'
        )
        s2.set_password('student123')

        s3 = User(
            first_name='Luis', last_name='Rodríguez',
            email='student3@mapschool.edu.mx', role='student', status='active',
            student_code='20231003', group_name='7B'
        )
        s3.set_password('student123')

        db.session.add_all([admin, t1, t2, s1, s2, s3])
        db.session.flush()

        # ─── Buildings ────────────────────────────────────────
        b1 = Building(name='Engineering Building', number='E1', description='Main engineering faculty', floor_count=4)
        b2 = Building(name='Sciences Building', number='E2', description='Physics and chemistry labs', floor_count=3)
        b3 = Building(name='Administration Building', number='A1', description='Administrative offices and auditorium', floor_count=2)
        db.session.add_all([b1, b2, b3])
        db.session.flush()

        # ─── Spaces ──────────────────────────────────────────
        spaces = [
            Space(name='Classroom 101', nomenclature='E1A01', building_id=b1.id, floor=1, type='classroom', location_hint='First floor, left wing'),
            Space(name='Classroom 102', nomenclature='E1A02', building_id=b1.id, floor=1, type='classroom', location_hint='First floor, right wing'),
            Space(name='Computer Lab', nomenclature='E1L01', building_id=b1.id, floor=2, type='laboratory', location_hint='Second floor'),
            Space(name='Electronics Lab', nomenclature='E1L02', building_id=b1.id, floor=2, type='laboratory'),
            Space(name='Physics Lab', nomenclature='E2L01', building_id=b2.id, floor=1, type='laboratory'),
            Space(name='Chemistry Lab', nomenclature='E2L02', building_id=b2.id, floor=1, type='laboratory'),
            Space(name='Lecture Hall 201', nomenclature='E2A01', building_id=b2.id, floor=2, type='classroom'),
            Space(name='Study Room', nomenclature='E2A02', building_id=b2.id, floor=2, type='other'),
            Space(name='Director Office', nomenclature='A1O01', building_id=b3.id, floor=1, type='office'),
            Space(name='Conference Room', nomenclature='A1O02', building_id=b3.id, floor=1, type='other', location_hint='Next to main entrance'),
        ]
        db.session.add_all(spaces)
        db.session.flush()

        # ─── Schedules ───────────────────────────────────────
        schedules_data = [
            # Monday
            (spaces[0].id, 0, '07:00', '09:00', 'Calculus I', '7A', t1.id),
            (spaces[1].id, 0, '07:00', '09:00', 'Physics I', '7B', t2.id),
            (spaces[2].id, 0, '09:00', '11:00', 'Programming', '7A', t1.id),
            (spaces[0].id, 0, '11:00', '13:00', 'Linear Algebra', '7A', t2.id),
            # Tuesday
            (spaces[4].id, 1, '07:00', '09:00', 'Physics Lab', '7A', t2.id),
            (spaces[3].id, 1, '09:00', '11:00', 'Electronics', '7B', t1.id),
            (spaces[6].id, 1, '11:00', '13:00', 'Chemistry', '7A', t2.id),
            # Wednesday
            (spaces[0].id, 2, '07:00', '09:00', 'Calculus I', '7A', t1.id),
            (spaces[2].id, 2, '09:00', '11:00', 'Programming', '7B', t1.id),
            (spaces[5].id, 2, '11:00', '13:00', 'Chemistry Lab', '7A', t2.id),
            # Thursday
            (spaces[1].id, 3, '07:00', '09:00', 'Physics I', '7A', t2.id),
            (spaces[0].id, 3, '09:00', '11:00', 'Linear Algebra', '7B', t1.id),
            (spaces[6].id, 3, '11:00', '13:00', 'Statistics', '7A', t2.id),
            # Friday
            (spaces[2].id, 4, '07:00', '09:00', 'Programming', '7A', t1.id),
            (spaces[0].id, 4, '09:00', '11:00', 'Calculus I', '7B', t2.id),
            (spaces[3].id, 4, '11:00', '13:00', 'Electronics Lab', '7A', t1.id),
        ]

        for space_id, day, start, end, subject, group, teacher_id in schedules_data:
            db.session.add(Schedule(
                space_id=space_id,
                day_of_week=day,
                start_time=time(*map(int, start.split(':'))),
                end_time=time(*map(int, end.split(':'))),
                subject=subject,
                group_name=group,
                teacher_id=teacher_id,
                semester='2026-A',
                is_active=True
            ))

        # ─── Notices ─────────────────────────────────────────
        db.session.add(Notice(
            title='System Maintenance Scheduled',
            body='The MapSchool system will undergo maintenance this Saturday from 2:00 AM to 6:00 AM. Please save your work accordingly.',
            author_id=admin.id, is_active=True, priority='urgent'
        ))
        db.session.add(Notice(
            title='Library Hours Extended',
            body='The campus library will extend its hours until 10:00 PM for the remainder of the semester to support exam preparation.',
            author_id=admin.id, is_active=True, priority='normal'
        ))
        db.session.add(Notice(
            title='Welcome to the New Semester',
            body='We are excited to welcome all students and faculty to the 2026-A semester. Check your schedules and explore the campus using MapSchool.',
            author_id=admin.id, is_active=True, priority='normal'
        ))

        db.session.commit()
        print('Seed complete!')
        print()
        print('Login credentials:')
        print('  Admin:    admin@mapschool.edu.mx / admin123')
        print('  Teacher:  teacher1@mapschool.edu.mx / teacher123')
        print('  Teacher:  teacher2@mapschool.edu.mx / teacher123')
        print('  Student:  student1@mapschool.edu.mx / student123 (Group 7A)')
        print('  Student:  student2@mapschool.edu.mx / student123 (Group 7A)')
        print('  Student:  student3@mapschool.edu.mx / student123 (Group 7B)')


if __name__ == '__main__':
    seed()
