"""
Notices routes: dashboard, notices feed, and active notices API.
"""

from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from app.models import Notice, Schedule
from datetime import datetime

notices_bp = Blueprint('notices', __name__)


@notices_bp.route('/')
@notices_bp.route('/dashboard')
@login_required
def dashboard():
    """Main authenticated user dashboard.

    Shows active notices feed and today's personal schedule summary.
    """
    # Get active notices
    active_notices = Notice.query.filter_by(is_active=True)\
        .order_by(Notice.priority.desc(), Notice.created_at.desc()).all()

    urgent_notices = [n for n in active_notices if n.priority == 'urgent']
    normal_notices = [n for n in active_notices if n.priority == 'normal']

    # Get today's schedule
    today = datetime.now().weekday()
    today_schedules = []

    if today <= 4:  # Weekday
        if current_user.is_student() and current_user.group_name:
            today_schedules = Schedule.query.filter_by(
                group_name=current_user.group_name,
                day_of_week=today,
                is_active=True
            ).order_by(Schedule.start_time).all()
        elif current_user.is_teacher():
            today_schedules = Schedule.query.filter_by(
                teacher_id=current_user.id,
                day_of_week=today,
                is_active=True
            ).order_by(Schedule.start_time).all()
        elif current_user.is_admin():
            today_schedules = Schedule.query.filter_by(
                day_of_week=today,
                is_active=True
            ).order_by(Schedule.start_time).limit(20).all()

    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    today_name = days[today] if today < 7 else ''

    return render_template('notices/dashboard.html',
                           urgent_notices=urgent_notices,
                           normal_notices=normal_notices,
                           today_schedules=today_schedules,
                           today_name=today_name)


@notices_bp.route('/api/notices/active')
@login_required
def api_active_notices():
    """JSON API returning all active notices.

    Polled by the frontend every 2 minutes to update notice feed.

    Returns:
        JSON array of active notices.
    """
    notices = Notice.query.filter_by(is_active=True)\
        .order_by(Notice.priority.desc(), Notice.created_at.desc()).all()

    result = [{
        'id': n.id,
        'title': n.title,
        'body': n.body,
        'priority': n.priority,
        'author': n.author.full_name if n.author else 'System',
        'created_at': n.created_at.strftime('%b %d, %Y %H:%M'),
    } for n in notices]

    return jsonify(result)
