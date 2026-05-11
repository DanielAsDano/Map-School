"""
Applicant guide routes: public pages for prospective students.

All routes are accessible without authentication.
"""

from flask import Blueprint, render_template
from app.models import Space, Building

applicant_bp = Blueprint('applicant', __name__)


@applicant_bp.route('/guide')
def landing():
    """Public landing page with school presentation."""
    return render_template('applicant/landing.html')


@applicant_bp.route('/guide/programs')
def programs():
    """Academic offerings page with program descriptions."""
    return render_template('applicant/programs.html')


@applicant_bp.route('/guide/admission')
def admission():
    """Admission requirements and process page."""
    return render_template('applicant/admission.html')


@applicant_bp.route('/guide/spaces')
def spaces_public():
    """Read-only spaces listing (no availability info)."""
    buildings = Building.query.order_by(Building.name).all()
    spaces = Space.query.join(Building).order_by(Building.name, Space.nomenclature).all()
    return render_template('applicant/spaces_public.html', spaces=spaces, buildings=buildings)


@applicant_bp.route('/guide/tips')
def tips():
    """General recommendations for new students."""
    return render_template('applicant/tips.html')
