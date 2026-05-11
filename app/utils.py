"""
Utility functions for MapSchool.

Includes CSV parsing, availability calculation, and token generation.
"""

import csv
import io
from datetime import datetime, time
from itsdangerous import URLSafeTimedSerializer
from flask import current_app


def get_space_availability(space):
    """Determine if a space is currently available or occupied.

    Compares the current weekday and time against all active Schedule
    records for the given space. Weekends are always 'available'.

    Args:
        space: A Space model instance.

    Returns:
        str: 'available' if no active schedule overlaps now, 'occupied' otherwise.
    """
    return 'available' if space.is_available_now else 'occupied'


def parse_schedule_csv(file_content):
    """Parse and validate a CSV file containing schedule data.

    Expected CSV columns:
        space_nomenclature, day_of_week, start_time, end_time, subject, group, teacher_email

    Args:
        file_content: String content of the CSV file (decoded UTF-8).

    Returns:
        tuple: (list of valid row dicts, list of error strings)

    Example row:
        E3A01,0,07:00,09:00,Cálculo,7A,teacher@school.edu.mx
    """
    rows = []
    errors = []
    required_columns = 7

    reader = csv.reader(io.StringIO(file_content))

    for line_num, row in enumerate(reader, start=1):
        # Skip empty lines
        if not row or all(cell.strip() == '' for cell in row):
            continue

        # Skip header row if it looks like one
        if line_num == 1 and row[0].strip().lower() in ('space_nomenclature', 'nomenclature', 'space'):
            continue

        if len(row) < required_columns:
            errors.append(f'Row {line_num}: Expected {required_columns} columns, got {len(row)}.')
            continue

        space_nom = row[0].strip()
        day_str = row[1].strip()
        start_str = row[2].strip()
        end_str = row[3].strip()
        subject = row[4].strip()
        group = row[5].strip()
        teacher_email = row[6].strip()

        # Validate day_of_week
        try:
            day_of_week = int(day_str)
            if day_of_week < 0 or day_of_week > 4:
                errors.append(f'Row {line_num}: day_of_week must be 0-4, got {day_of_week}.')
                continue
        except ValueError:
            errors.append(f'Row {line_num}: Invalid day_of_week "{day_str}".')
            continue

        # Validate times
        try:
            start_time = datetime.strptime(start_str, '%H:%M').time()
        except ValueError:
            errors.append(f'Row {line_num}: Invalid start_time "{start_str}". Use HH:MM format.')
            continue

        try:
            end_time = datetime.strptime(end_str, '%H:%M').time()
        except ValueError:
            errors.append(f'Row {line_num}: Invalid end_time "{end_str}". Use HH:MM format.')
            continue

        if start_time >= end_time:
            errors.append(f'Row {line_num}: start_time must be before end_time.')
            continue

        # Validate non-empty fields
        if not space_nom:
            errors.append(f'Row {line_num}: space_nomenclature is required.')
            continue
        if not subject:
            errors.append(f'Row {line_num}: subject is required.')
            continue
        if not group:
            errors.append(f'Row {line_num}: group is required.')
            continue

        rows.append({
            'space_nomenclature': space_nom,
            'day_of_week': day_of_week,
            'start_time': start_time,
            'end_time': end_time,
            'subject': subject,
            'group_name': group,
            'teacher_email': teacher_email,
        })

    return rows, errors


def generate_reset_token(email):
    """Generate a timed token for password reset.

    Args:
        email: User email to encode in the token.

    Returns:
        str: URL-safe token string.
    """
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    return serializer.dumps(email, salt='password-reset-salt')


def verify_reset_token(token, max_age=3600):
    """Verify a password reset token and extract the email.

    Args:
        token: The token string to verify.
        max_age: Maximum age in seconds (default 1 hour).

    Returns:
        str or None: The email address if valid, None if expired or invalid.
    """
    serializer = URLSafeTimedSerializer(current_app.config['SECRET_KEY'])
    try:
        email = serializer.loads(token, salt='password-reset-salt', max_age=max_age)
        return email
    except Exception:
        return None
