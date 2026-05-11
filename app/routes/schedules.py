"""
Schedule views: personal, group, and per-space weekly schedules.
"""

from flask import Blueprint, render_template, request
from flask_login import login_required, current_user
from app.models import Schedule, Space, User

schedules_bp = Blueprint('schedules', __name__)


@schedules_bp.route('/schedule/personal')
@login_required
def personal():
    """Show the current user's personal schedule.

    Students see their group's schedule.
    Teachers see all groups they teach.
    """
    if current_user.is_student() and current_user.group_name:
        schedules = Schedule.query.filter_by(
            group_name=current_user.group_name,
            is_active=True
        ).order_by(Schedule.day_of_week, Schedule.start_time).all()
        title = f'My Schedule — Group {current_user.group_name}'
    elif current_user.is_teacher():
        schedules = Schedule.query.filter_by(
            teacher_id=current_user.id,
            is_active=True
        ).order_by(Schedule.day_of_week, Schedule.start_time).all()
        title = 'My Teaching Schedule'
    elif current_user.is_admin():
        schedules = Schedule.query.filter_by(
            is_active=True
        ).order_by(Schedule.day_of_week, Schedule.start_time).all()
        title = 'All Schedules'
    else:
        schedules = []
        title = 'My Schedule'

    grid = _build_weekly_grid(schedules)
    return render_template('schedules/personal.html', grid=grid, title=title, schedules=schedules)


@schedules_bp.route('/schedule/group')
@login_required
def group():
    """Show schedule for a selected group."""
    # Get all distinct group names
    groups = [row[0] for row in
              Schedule.query.with_entities(Schedule.group_name)
              .filter_by(is_active=True)
              .distinct()
              .order_by(Schedule.group_name).all()]

    selected_group = request.args.get('group', '')
    schedules = []
    grid = {}

    if selected_group:
        schedules = Schedule.query.filter_by(
            group_name=selected_group,
            is_active=True
        ).order_by(Schedule.day_of_week, Schedule.start_time).all()
        grid = _build_weekly_grid(schedules)

    return render_template('schedules/group.html',
                           groups=groups,
                           selected_group=selected_group,
                           grid=grid,
                           schedules=schedules)


@schedules_bp.route('/schedule/space/<int:space_id>')
@login_required
def space_schedule(space_id):
    """Show the full weekly schedule for a specific space."""
    space = Space.query.get_or_404(space_id)
    schedules = Schedule.query.filter_by(
        space_id=space_id,
        is_active=True
    ).order_by(Schedule.day_of_week, Schedule.start_time).all()

    grid = _build_weekly_grid(schedules)
    return render_template('schedules/space.html',
                           space=space,
                           grid=grid,
                           schedules=schedules)


def _build_weekly_grid(schedules):
    """Build a structured grid for the weekly calendar component.

    Organizes schedule entries into a dict keyed by day (0-4),
    with each day containing sorted list of schedule blocks.

    Args:
        schedules: List of Schedule model instances.

    Returns:
        dict: {day_index: [schedule_blocks]} for days 0-4.
    """
    grid = {day: [] for day in range(5)}
    for sched in schedules:
        if 0 <= sched.day_of_week <= 4:
            grid[sched.day_of_week].append(sched)
    return grid
