"""Admin panel forms with validation."""

from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import (StringField, TextAreaField, SelectField, IntegerField,
                     SubmitField, TimeField, BooleanField)
from wtforms.validators import DataRequired, Email, Length, Optional, NumberRange


class AuthorizeEmailForm(FlaskForm):
    """Form to authorize emails for registration."""

    emails = TextAreaField('Email Addresses', validators=[
        DataRequired(message='Enter at least one email address.')
    ], render_kw={'placeholder': 'Enter one email per line', 'rows': 5})
    submit = SubmitField('Authorize Emails')


class UserEditForm(FlaskForm):
    """Form to edit user details (admin)."""

    first_name = StringField('First Name', validators=[
        DataRequired(), Length(min=2, max=100)
    ])
    last_name = StringField('Last Name', validators=[
        DataRequired(), Length(min=2, max=100)
    ])
    role = SelectField('Role', choices=[
        ('student', 'Student'),
        ('teacher', 'Teacher'),
        ('admin', 'Admin')
    ], validators=[DataRequired()])
    status = SelectField('Status', choices=[
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('deleted', 'Deleted')
    ], validators=[DataRequired()])
    student_code = StringField('Student Code', validators=[Optional(), Length(max=50)])
    group_name = StringField('Group', validators=[Optional(), Length(max=50)])
    submit = SubmitField('Save Changes')


class BuildingForm(FlaskForm):
    """Form for creating/editing buildings."""

    name = StringField('Building Name', validators=[
        DataRequired(), Length(min=2, max=150)
    ])
    number = StringField('Building Number', validators=[Optional(), Length(max=20)])
    description = TextAreaField('Description', validators=[Optional()])
    floor_count = IntegerField('Number of Floors', validators=[
        DataRequired(), NumberRange(min=1, max=50)
    ], default=1)
    submit = SubmitField('Save Building')


class SpaceForm(FlaskForm):
    """Form for creating/editing spaces."""

    name = StringField('Space Name', validators=[
        DataRequired(), Length(min=2, max=150)
    ])
    nomenclature = StringField('Nomenclature (unique code)', validators=[
        DataRequired(), Length(min=2, max=50)
    ])
    building_id = SelectField('Building', coerce=int, validators=[DataRequired()])
    floor = IntegerField('Floor', validators=[
        DataRequired(), NumberRange(min=0, max=50)
    ], default=0)
    type = SelectField('Type', choices=[
        ('classroom', 'Classroom'),
        ('laboratory', 'Laboratory'),
        ('office', 'Office'),
        ('other', 'Other')
    ], validators=[DataRequired()])
    description = TextAreaField('Description', validators=[Optional()])
    location_hint = StringField('Location Hint', validators=[Optional(), Length(max=255)])
    photo = FileField('Photo', validators=[
        Optional(),
        FileAllowed(['jpg', 'jpeg', 'png', 'webp'], 'Images only (jpg, png, webp).')
    ])
    submit = SubmitField('Save Space')


class ScheduleForm(FlaskForm):
    """Form for creating/editing individual schedule blocks."""

    space_id = SelectField('Space', coerce=int, validators=[DataRequired()])
    day_of_week = SelectField('Day', coerce=int, choices=[
        (0, 'Monday'), (1, 'Tuesday'), (2, 'Wednesday'),
        (3, 'Thursday'), (4, 'Friday')
    ], validators=[DataRequired()])
    start_time = TimeField('Start Time', validators=[DataRequired()])
    end_time = TimeField('End Time', validators=[DataRequired()])
    subject = StringField('Subject', validators=[DataRequired(), Length(min=2, max=200)])
    group_name = StringField('Group', validators=[DataRequired(), Length(min=1, max=50)])
    teacher_id = SelectField('Teacher', coerce=int, validators=[Optional()])
    semester = StringField('Semester', validators=[Optional(), Length(max=20)])
    is_active = BooleanField('Active', default=True)
    submit = SubmitField('Save Schedule')


class CSVUploadForm(FlaskForm):
    """Form for bulk CSV schedule upload."""

    csv_file = FileField('CSV File', validators=[
        DataRequired(message='Please select a CSV file.'),
        FileAllowed(['csv'], 'CSV files only.')
    ])
    semester = StringField('Semester', validators=[Optional(), Length(max=20)])
    submit = SubmitField('Upload & Import')


class NoticeForm(FlaskForm):
    """Form for creating/editing notices."""

    title = StringField('Title', validators=[
        DataRequired(), Length(min=3, max=200)
    ])
    body = TextAreaField('Body', validators=[
        DataRequired(), Length(min=10)
    ], render_kw={'rows': 6})
    priority = SelectField('Priority', choices=[
        ('normal', 'Normal'),
        ('urgent', 'Urgent')
    ], validators=[DataRequired()])
    is_active = BooleanField('Active', default=True)
    submit = SubmitField('Save Notice')
