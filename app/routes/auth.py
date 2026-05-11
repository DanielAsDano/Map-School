"""
Authentication routes: register, login, logout, password recovery.

Registration requires email to be pre-authorized by admin.
"""

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db, mail
from app.models import User, AuthorizedEmail
from app.forms.auth_forms import LoginForm, RegisterForm, ForgotPasswordForm, ResetPasswordForm
from app.utils import generate_reset_token, verify_reset_token

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login."""
    if current_user.is_authenticated:
        return redirect(url_for('notices.dashboard'))

    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower().strip()).first()

        if user is None or not user.check_password(form.password.data):
            flash('Invalid email or password.', 'danger')
            return render_template('auth/login.html', form=form)

        if user.status != 'active':
            flash('Your account is not active. Contact an administrator.', 'warning')
            return render_template('auth/login.html', form=form)

        login_user(user)
        flash(f'Welcome back, {user.first_name}!', 'success')

        next_page = request.args.get('next')
        if next_page and next_page.startswith('/'):
            return redirect(next_page)
        return redirect(url_for('notices.dashboard'))

    return render_template('auth/login.html', form=form)


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Handle new user registration. Email must be pre-authorized."""
    if current_user.is_authenticated:
        return redirect(url_for('notices.dashboard'))

    form = RegisterForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()

        # Check if email is authorized
        authorized = AuthorizedEmail.query.filter_by(email=email).first()
        if not authorized:
            flash('This email is not authorized for registration. Contact an administrator.', 'danger')
            return render_template('auth/register.html', form=form)

        # Check if user already exists
        existing = User.query.filter_by(email=email).first()
        if existing:
            flash('An account with this email already exists.', 'warning')
            return render_template('auth/register.html', form=form)

        user = User(
            first_name=form.first_name.data.strip(),
            last_name=form.last_name.data.strip(),
            email=email,
            role=form.role.data,
            student_code=form.student_code.data.strip() if form.student_code.data else None,
            group_name=form.group_name.data.strip() if form.group_name.data else None,
        )
        user.set_password(form.password.data)

        db.session.add(user)
        db.session.commit()

        flash('Account created successfully! You can now log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    """Log out the current user."""
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Handle password reset request — sends email with reset token."""
    if current_user.is_authenticated:
        return redirect(url_for('notices.dashboard'))

    form = ForgotPasswordForm()
    if form.validate_on_submit():
        email = form.email.data.lower().strip()
        user = User.query.filter_by(email=email).first()

        # Always show success to avoid email enumeration
        flash('If an account exists with that email, a reset link has been sent.', 'info')

        if user and user.status == 'active':
            token = generate_reset_token(email)
            reset_url = url_for('auth.reset_password', token=token, _external=True)

            try:
                from flask_mail import Message
                msg = Message(
                    'MapSchool - Password Reset',
                    recipients=[email]
                )
                msg.html = render_template('auth/email_reset.html',
                                           user=user, reset_url=reset_url)
                mail.send(msg)
            except Exception:
                # Log error but don't expose to user
                pass

        return redirect(url_for('auth.login'))

    return render_template('auth/forgot_password.html', form=form)


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Handle password reset using a valid token."""
    if current_user.is_authenticated:
        return redirect(url_for('notices.dashboard'))

    email = verify_reset_token(token)
    if email is None:
        flash('The reset link is invalid or has expired.', 'danger')
        return redirect(url_for('auth.forgot_password'))

    form = ResetPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=email).first()
        if user:
            user.set_password(form.password.data)
            db.session.commit()
            flash('Your password has been reset. You can now log in.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('User not found.', 'danger')
            return redirect(url_for('auth.forgot_password'))

    return render_template('auth/reset_password.html', form=form, token=token)
