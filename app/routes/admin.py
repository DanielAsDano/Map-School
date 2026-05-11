"""
Admin panel routes: user management, buildings, spaces, schedules, notices.

All routes require admin role. Uses @admin_required decorator.
"""

import os
from functools import wraps
from werkzeug.utils import secure_filename
from flask import (Blueprint, render_template, redirect, url_for, flash,
                   request, current_app)
from flask_login import login_required, current_user
from app.extensions import db
from app.models import User, AuthorizedEmail, Building, Space, Schedule, Notice
from app.forms.admin_forms import (AuthorizeEmailForm, UserEditForm, BuildingForm,
                                    SpaceForm, ScheduleForm, CSVUploadForm, NoticeForm)
from app.utils import parse_schedule_csv

admin_bp = Blueprint('admin', __name__)


def admin_required(f):
    """Decorator that restricts access to admin users only."""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_admin():
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('notices.dashboard'))
        return f(*args, **kwargs)
    return decorated_function


# ─── Dashboard ────────────────────────────────────────────────────────────────

@admin_bp.route('/')
@admin_required
def dashboard():
    """Admin dashboard with statistics overview."""
    stats = {
        'total_users': User.query.filter(User.status != 'deleted').count(),
        'active_users': User.query.filter_by(status='active').count(),
        'students': User.query.filter_by(role='student', status='active').count(),
        'teachers': User.query.filter_by(role='teacher', status='active').count(),
        'buildings': Building.query.count(),
        'spaces': Space.query.count(),
        'active_schedules': Schedule.query.filter_by(is_active=True).count(),
        'active_notices': Notice.query.filter_by(is_active=True).count(),
    }
    return render_template('admin/dashboard.html', stats=stats)


# ─── User Management ─────────────────────────────────────────────────────────

@admin_bp.route('/users')
@admin_required
def users():
    """Paginated user list with search."""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    role_filter = request.args.get('role', '')
    status_filter = request.args.get('status', '')

    query = User.query

    if search:
        search_term = f'%{search}%'
        query = query.filter(
            db.or_(
                User.first_name.ilike(search_term),
                User.last_name.ilike(search_term),
                User.email.ilike(search_term),
                User.student_code.ilike(search_term)
            )
        )
    if role_filter:
        query = query.filter_by(role=role_filter)
    if status_filter:
        query = query.filter_by(status=status_filter)

    query = query.order_by(User.created_at.desc())
    pagination = query.paginate(page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False)

    return render_template('admin/users.html',
                           users=pagination.items,
                           pagination=pagination,
                           search=search,
                           role_filter=role_filter,
                           status_filter=status_filter)


@admin_bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@admin_required
def user_edit(user_id):
    """Edit a user's role, status, and profile details."""
    user = User.query.get_or_404(user_id)
    form = UserEditForm(obj=user)

    if form.validate_on_submit():
        user.first_name = form.first_name.data.strip()
        user.last_name = form.last_name.data.strip()
        user.role = form.role.data
        user.status = form.status.data
        user.student_code = form.student_code.data.strip() if form.student_code.data else None
        user.group_name = form.group_name.data.strip() if form.group_name.data else None
        db.session.commit()
        flash(f'User {user.full_name} updated successfully.', 'success')
        return redirect(url_for('admin.users'))

    return render_template('admin/user_edit.html', form=form, user=user)


@admin_bp.route('/users/<int:user_id>/toggle-status', methods=['POST'])
@admin_required
def user_toggle_status(user_id):
    """Toggle user between active and inactive status."""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot deactivate your own account.', 'warning')
        return redirect(url_for('admin.users'))

    user.status = 'inactive' if user.status == 'active' else 'active'
    db.session.commit()
    flash(f'User {user.full_name} is now {user.status}.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def user_delete(user_id):
    """Soft-delete a user (set status to 'deleted')."""
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash('You cannot delete your own account.', 'warning')
        return redirect(url_for('admin.users'))

    user.status = 'deleted'
    db.session.commit()
    flash(f'User {user.full_name} has been deleted.', 'success')
    return redirect(url_for('admin.users'))


# ─── Email Authorization ─────────────────────────────────────────────────────

@admin_bp.route('/authorize-emails', methods=['GET', 'POST'])
@admin_required
def authorize_emails():
    """Authorize emails for registration (bulk, one per line)."""
    form = AuthorizeEmailForm()
    authorized = AuthorizedEmail.query.order_by(AuthorizedEmail.created_at.desc()).all()

    if form.validate_on_submit():
        emails_text = form.emails.data.strip()
        added = 0
        skipped = 0

        for line in emails_text.split('\n'):
            email = line.strip().lower()
            if not email or '@' not in email:
                continue

            existing = AuthorizedEmail.query.filter_by(email=email).first()
            if existing:
                skipped += 1
                continue

            auth_email = AuthorizedEmail(email=email, created_by_id=current_user.id)
            db.session.add(auth_email)
            added += 1

        db.session.commit()
        flash(f'Authorized {added} new email(s). {skipped} already existed.', 'success')
        return redirect(url_for('admin.authorize_emails'))

    return render_template('admin/authorize_emails.html', form=form, authorized=authorized)


@admin_bp.route('/authorize-emails/<int:email_id>/delete', methods=['POST'])
@admin_required
def delete_authorized_email(email_id):
    """Remove an authorized email."""
    auth_email = AuthorizedEmail.query.get_or_404(email_id)
    db.session.delete(auth_email)
    db.session.commit()
    flash(f'Email {auth_email.email} removed from authorized list.', 'success')
    return redirect(url_for('admin.authorize_emails'))


# ─── Buildings ────────────────────────────────────────────────────────────────

@admin_bp.route('/buildings')
@admin_required
def buildings():
    """List all buildings."""
    all_buildings = Building.query.order_by(Building.name).all()
    return render_template('admin/buildings.html', buildings=all_buildings)


@admin_bp.route('/buildings/new', methods=['GET', 'POST'])
@admin_required
def building_new():
    """Create a new building."""
    form = BuildingForm()
    if form.validate_on_submit():
        building = Building(
            name=form.name.data.strip(),
            number=form.number.data.strip() if form.number.data else None,
            description=form.description.data.strip() if form.description.data else None,
            floor_count=form.floor_count.data
        )
        db.session.add(building)
        db.session.commit()
        flash(f'Building "{building.name}" created.', 'success')
        return redirect(url_for('admin.buildings'))

    return render_template('admin/building_form.html', form=form, title='New Building')


@admin_bp.route('/buildings/<int:building_id>/edit', methods=['GET', 'POST'])
@admin_required
def building_edit(building_id):
    """Edit an existing building."""
    building = Building.query.get_or_404(building_id)
    form = BuildingForm(obj=building)

    if form.validate_on_submit():
        building.name = form.name.data.strip()
        building.number = form.number.data.strip() if form.number.data else None
        building.description = form.description.data.strip() if form.description.data else None
        building.floor_count = form.floor_count.data
        db.session.commit()
        flash(f'Building "{building.name}" updated.', 'success')
        return redirect(url_for('admin.buildings'))

    return render_template('admin/building_form.html', form=form, title='Edit Building', building=building)


@admin_bp.route('/buildings/<int:building_id>/delete', methods=['POST'])
@admin_required
def building_delete(building_id):
    """Delete a building and all its spaces."""
    building = Building.query.get_or_404(building_id)
    name = building.name
    db.session.delete(building)
    db.session.commit()
    flash(f'Building "{name}" and all its spaces deleted.', 'success')
    return redirect(url_for('admin.buildings'))


# ─── Spaces ──────────────────────────────────────────────────────────────────

@admin_bp.route('/spaces')
@admin_required
def spaces():
    """List all spaces with filters."""
    building_id = request.args.get('building', type=int)
    space_type = request.args.get('type', '')
    page = request.args.get('page', 1, type=int)

    query = Space.query.join(Building)
    if building_id:
        query = query.filter(Space.building_id == building_id)
    if space_type:
        query = query.filter(Space.type == space_type)

    query = query.order_by(Building.name, Space.nomenclature)
    pagination = query.paginate(page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False)

    buildings = Building.query.order_by(Building.name).all()
    return render_template('admin/spaces.html',
                           spaces=pagination.items,
                           pagination=pagination,
                           buildings=buildings,
                           current_building=building_id,
                           current_type=space_type)


@admin_bp.route('/spaces/new', methods=['GET', 'POST'])
@admin_required
def space_new():
    """Create a new space."""
    form = SpaceForm()
    form.building_id.choices = [(b.id, b.name) for b in Building.query.order_by(Building.name).all()]

    if form.validate_on_submit():
        space = Space(
            name=form.name.data.strip(),
            nomenclature=form.nomenclature.data.strip().upper(),
            building_id=form.building_id.data,
            floor=form.floor.data,
            type=form.type.data,
            description=form.description.data.strip() if form.description.data else None,
            location_hint=form.location_hint.data.strip() if form.location_hint.data else None,
        )

        # Handle photo upload
        if form.photo.data:
            space.photo_url = _save_photo(form.photo.data)

        db.session.add(space)
        db.session.commit()
        flash(f'Space "{space.nomenclature}" created.', 'success')
        return redirect(url_for('admin.spaces'))

    return render_template('admin/space_form.html', form=form, title='New Space')


@admin_bp.route('/spaces/<int:space_id>/edit', methods=['GET', 'POST'])
@admin_required
def space_edit(space_id):
    """Edit an existing space."""
    space = Space.query.get_or_404(space_id)
    form = SpaceForm(obj=space)
    form.building_id.choices = [(b.id, b.name) for b in Building.query.order_by(Building.name).all()]

    if form.validate_on_submit():
        space.name = form.name.data.strip()
        space.nomenclature = form.nomenclature.data.strip().upper()
        space.building_id = form.building_id.data
        space.floor = form.floor.data
        space.type = form.type.data
        space.description = form.description.data.strip() if form.description.data else None
        space.location_hint = form.location_hint.data.strip() if form.location_hint.data else None

        if form.photo.data:
            space.photo_url = _save_photo(form.photo.data)

        db.session.commit()
        flash(f'Space "{space.nomenclature}" updated.', 'success')
        return redirect(url_for('admin.spaces'))

    return render_template('admin/space_form.html', form=form, title='Edit Space', space=space)


@admin_bp.route('/spaces/<int:space_id>/delete', methods=['POST'])
@admin_required
def space_delete(space_id):
    """Delete a space and its schedules."""
    space = Space.query.get_or_404(space_id)
    nom = space.nomenclature
    db.session.delete(space)
    db.session.commit()
    flash(f'Space "{nom}" deleted.', 'success')
    return redirect(url_for('admin.spaces'))


def _save_photo(file_data):
    """Save an uploaded photo file and return its URL path.

    Args:
        file_data: FileStorage object from the form.

    Returns:
        str: URL path to the saved file relative to static directory.
    """
    filename = secure_filename(file_data.filename)
    upload_folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_folder, exist_ok=True)
    filepath = os.path.join(upload_folder, filename)
    file_data.save(filepath)
    return f'uploads/{filename}'


# ─── Schedules ────────────────────────────────────────────────────────────────

@admin_bp.route('/schedules')
@admin_required
def schedules():
    """List all schedules with filters."""
    space_id = request.args.get('space', type=int)
    page = request.args.get('page', 1, type=int)

    query = Schedule.query.join(Space)
    if space_id:
        query = query.filter(Schedule.space_id == space_id)

    query = query.order_by(Space.nomenclature, Schedule.day_of_week, Schedule.start_time)
    pagination = query.paginate(page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False)

    all_spaces = Space.query.order_by(Space.nomenclature).all()
    return render_template('admin/schedules.html',
                           schedules=pagination.items,
                           pagination=pagination,
                           spaces=all_spaces,
                           current_space=space_id)


@admin_bp.route('/schedules/new', methods=['GET', 'POST'])
@admin_required
def schedule_new():
    """Create a new schedule entry."""
    form = ScheduleForm()
    form.space_id.choices = [(s.id, f'{s.nomenclature} — {s.name}') for s in Space.query.order_by(Space.nomenclature).all()]
    form.teacher_id.choices = [(0, '— None —')] + [
        (t.id, t.full_name) for t in User.query.filter(
            User.role.in_(['teacher', 'admin']), User.status == 'active'
        ).order_by(User.last_name).all()
    ]

    if form.validate_on_submit():
        schedule = Schedule(
            space_id=form.space_id.data,
            day_of_week=form.day_of_week.data,
            start_time=form.start_time.data,
            end_time=form.end_time.data,
            subject=form.subject.data.strip(),
            group_name=form.group_name.data.strip(),
            teacher_id=form.teacher_id.data if form.teacher_id.data else None,
            semester=form.semester.data.strip() if form.semester.data else None,
            is_active=form.is_active.data,
        )
        db.session.add(schedule)
        db.session.commit()
        flash('Schedule entry created.', 'success')
        return redirect(url_for('admin.schedules'))

    return render_template('admin/schedule_form.html', form=form, title='New Schedule')


@admin_bp.route('/schedules/<int:schedule_id>/edit', methods=['GET', 'POST'])
@admin_required
def schedule_edit(schedule_id):
    """Edit an existing schedule entry."""
    schedule = Schedule.query.get_or_404(schedule_id)
    form = ScheduleForm(obj=schedule)
    form.space_id.choices = [(s.id, f'{s.nomenclature} — {s.name}') for s in Space.query.order_by(Space.nomenclature).all()]
    form.teacher_id.choices = [(0, '— None —')] + [
        (t.id, t.full_name) for t in User.query.filter(
            User.role.in_(['teacher', 'admin']), User.status == 'active'
        ).order_by(User.last_name).all()
    ]

    if form.validate_on_submit():
        schedule.space_id = form.space_id.data
        schedule.day_of_week = form.day_of_week.data
        schedule.start_time = form.start_time.data
        schedule.end_time = form.end_time.data
        schedule.subject = form.subject.data.strip()
        schedule.group_name = form.group_name.data.strip()
        schedule.teacher_id = form.teacher_id.data if form.teacher_id.data else None
        schedule.semester = form.semester.data.strip() if form.semester.data else None
        schedule.is_active = form.is_active.data
        db.session.commit()
        flash('Schedule entry updated.', 'success')
        return redirect(url_for('admin.schedules'))

    return render_template('admin/schedule_form.html', form=form, title='Edit Schedule', schedule=schedule)


@admin_bp.route('/schedules/<int:schedule_id>/delete', methods=['POST'])
@admin_required
def schedule_delete(schedule_id):
    """Delete a schedule entry."""
    schedule = Schedule.query.get_or_404(schedule_id)
    db.session.delete(schedule)
    db.session.commit()
    flash('Schedule entry deleted.', 'success')
    return redirect(url_for('admin.schedules'))


@admin_bp.route('/schedules/upload', methods=['GET', 'POST'])
@admin_required
def schedule_upload():
    """Bulk upload schedules from CSV file."""
    form = CSVUploadForm()

    if form.validate_on_submit():
        file = form.csv_file.data
        try:
            content = file.read().decode('utf-8-sig')
        except UnicodeDecodeError:
            flash('Could not read file. Please ensure it is UTF-8 encoded.', 'danger')
            return render_template('admin/csv_upload.html', form=form)

        rows, errors = parse_schedule_csv(content)

        if errors:
            for err in errors[:10]:  # Show max 10 errors
                flash(err, 'warning')
            if len(errors) > 10:
                flash(f'... and {len(errors) - 10} more errors.', 'warning')

        created = 0
        for row in rows:
            space = Space.query.filter_by(nomenclature=row['space_nomenclature']).first()
            if not space:
                flash(f'Space "{row["space_nomenclature"]}" not found. Skipped.', 'warning')
                continue

            teacher = None
            if row['teacher_email']:
                teacher = User.query.filter_by(email=row['teacher_email'].lower()).first()

            schedule = Schedule(
                space_id=space.id,
                day_of_week=row['day_of_week'],
                start_time=row['start_time'],
                end_time=row['end_time'],
                subject=row['subject'],
                group_name=row['group_name'],
                teacher_id=teacher.id if teacher else None,
                semester=form.semester.data.strip() if form.semester.data else None,
                is_active=True,
            )
            db.session.add(schedule)
            created += 1

        db.session.commit()
        flash(f'Successfully imported {created} schedule(s).', 'success')
        return redirect(url_for('admin.schedules'))

    return render_template('admin/csv_upload.html', form=form)


# ─── Notices ──────────────────────────────────────────────────────────────────

@admin_bp.route('/notices')
@admin_required
def notices():
    """List all notices."""
    page = request.args.get('page', 1, type=int)
    query = Notice.query.order_by(Notice.created_at.desc())
    pagination = query.paginate(page=page, per_page=current_app.config['ITEMS_PER_PAGE'], error_out=False)
    return render_template('admin/notices.html', notices=pagination.items, pagination=pagination)


@admin_bp.route('/notices/new', methods=['GET', 'POST'])
@admin_required
def notice_new():
    """Create a new notice."""
    form = NoticeForm()
    if form.validate_on_submit():
        notice = Notice(
            title=form.title.data.strip(),
            body=form.body.data.strip(),
            priority=form.priority.data,
            is_active=form.is_active.data,
            author_id=current_user.id,
        )
        db.session.add(notice)
        db.session.commit()
        flash('Notice created.', 'success')
        return redirect(url_for('admin.notices'))

    return render_template('admin/notice_form.html', form=form, title='New Notice')


@admin_bp.route('/notices/<int:notice_id>/edit', methods=['GET', 'POST'])
@admin_required
def notice_edit(notice_id):
    """Edit a notice."""
    notice = Notice.query.get_or_404(notice_id)
    form = NoticeForm(obj=notice)

    if form.validate_on_submit():
        notice.title = form.title.data.strip()
        notice.body = form.body.data.strip()
        notice.priority = form.priority.data
        notice.is_active = form.is_active.data
        db.session.commit()
        flash('Notice updated.', 'success')
        return redirect(url_for('admin.notices'))

    return render_template('admin/notice_form.html', form=form, title='Edit Notice', notice=notice)


@admin_bp.route('/notices/<int:notice_id>/toggle', methods=['POST'])
@admin_required
def notice_toggle(notice_id):
    """Toggle notice active/inactive status."""
    notice = Notice.query.get_or_404(notice_id)
    notice.is_active = not notice.is_active
    db.session.commit()
    status = 'activated' if notice.is_active else 'deactivated'
    flash(f'Notice "{notice.title}" {status}.', 'success')
    return redirect(url_for('admin.notices'))
