"""
SQLAlchemy database models for MapSchool.

Defines all entities: User, AuthorizedEmail, Building, Space, Schedule, Notice.
"""

from datetime import datetime, date, time
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app.extensions import db


class AuthorizedEmail(db.Model):
    """Pre-authorized emails that are allowed to register."""

    __tablename__ = 'authorized_emails'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    created_by = db.relationship('User', backref='authorized_emails', foreign_keys=[created_by_id])

    def __repr__(self):
        return f'<AuthorizedEmail {self.email}>'


class User(UserMixin, db.Model):
    """Application user with role-based access control."""

    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum('student', 'teacher', 'admin', name='user_role'), nullable=False, default='student')
    status = db.Column(db.Enum('active', 'inactive', 'deleted', name='user_status'), nullable=False, default='active')
    student_code = db.Column(db.String(50), nullable=True)
    group_name = db.Column(db.String(50), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    taught_schedules = db.relationship('Schedule', backref='teacher', lazy='dynamic')
    authored_notices = db.relationship('Notice', backref='author', lazy='dynamic')

    def set_password(self, password):
        """Hash and set the user's password.

        Args:
            password: Plain text password to hash.
        """
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify a password against the stored hash.

        Args:
            password: Plain text password to verify.

        Returns:
            True if the password matches, False otherwise.
        """
        return check_password_hash(self.password_hash, password)

    def is_admin(self):
        """Check if user has admin role."""
        return self.role == 'admin'

    def is_teacher(self):
        """Check if user has teacher role."""
        return self.role == 'teacher'

    def is_student(self):
        """Check if user has student role."""
        return self.role == 'student'

    @property
    def full_name(self):
        """Return user's full name."""
        return f'{self.first_name} {self.last_name}'

    @property
    def is_active_account(self):
        """Check if account is active (not inactive or deleted)."""
        return self.status == 'active'

    def get_id(self):
        """Override Flask-Login to check account status."""
        return str(self.id)

    def __repr__(self):
        return f'<User {self.email}>'


class Building(db.Model):
    """Physical building in the school campus."""

    __tablename__ = 'buildings'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    number = db.Column(db.String(20), nullable=True)
    description = db.Column(db.Text, nullable=True)
    floor_count = db.Column(db.Integer, default=1)

    # Relationships
    spaces = db.relationship('Space', backref='building', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Building {self.name}>'


class Space(db.Model):
    """Physical space (classroom, lab, office) within a building."""

    __tablename__ = 'spaces'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    nomenclature = db.Column(db.String(50), unique=True, nullable=False, index=True)
    building_id = db.Column(db.Integer, db.ForeignKey('buildings.id'), nullable=False)
    floor = db.Column(db.Integer, default=0)
    type = db.Column(db.Enum('classroom', 'laboratory', 'office', 'other', name='space_type'), nullable=False, default='classroom')
    description = db.Column(db.Text, nullable=True)
    photo_url = db.Column(db.String(500), nullable=True)
    location_hint = db.Column(db.String(255), nullable=True)

    # Relationships
    schedules = db.relationship('Schedule', backref='space', lazy='dynamic', cascade='all, delete-orphan')

    @property
    def is_available_now(self):
        """Check if the space is currently available.

        Compares current weekday and time against all active schedules
        for this space. Returns True if no schedule currently occupies
        the space.

        Returns:
            bool: True if available, False if occupied.
        """
        now = datetime.now()
        current_day = now.weekday()  # 0=Monday, 4=Friday
        current_time = now.time()

        # Weekends are always available
        if current_day > 4:
            return True

        occupied = Schedule.query.filter(
            Schedule.space_id == self.id,
            Schedule.day_of_week == current_day,
            Schedule.start_time <= current_time,
            Schedule.end_time > current_time,
            Schedule.is_active == True
        ).first()

        return occupied is None

    def __repr__(self):
        return f'<Space {self.nomenclature}>'


class Schedule(db.Model):
    """Class schedule block linking a space, teacher, and time slot."""

    __tablename__ = 'schedules'

    id = db.Column(db.Integer, primary_key=True)
    space_id = db.Column(db.Integer, db.ForeignKey('spaces.id'), nullable=False)
    day_of_week = db.Column(db.Integer, nullable=False)  # 0=Monday, 4=Friday
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    group_name = db.Column(db.String(50), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    semester = db.Column(db.String(20), nullable=True)
    is_active = db.Column(db.Boolean, default=True)

    @property
    def day_name(self):
        """Return the human-readable name for the day of week."""
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
        if 0 <= self.day_of_week <= 4:
            return days[self.day_of_week]
        return 'Unknown'

    @property
    def time_range(self):
        """Return formatted time range string."""
        return f'{self.start_time.strftime("%H:%M")} - {self.end_time.strftime("%H:%M")}'

    def __repr__(self):
        return f'<Schedule {self.subject} {self.day_name} {self.time_range}>'


class Notice(db.Model):
    """Announcement or notice published by admin/teachers."""

    __tablename__ = 'notices'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    body = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    priority = db.Column(db.Enum('normal', 'urgent', name='notice_priority'), nullable=False, default='normal')

    def __repr__(self):
        return f'<Notice {self.title}>'
