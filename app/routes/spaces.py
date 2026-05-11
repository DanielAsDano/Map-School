"""
Spaces routes: space listing with live availability and JSON status API.
"""

from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required
from app.models import Space, Building
from app.utils import get_space_availability

spaces_bp = Blueprint('spaces', __name__)


@spaces_bp.route('/spaces')
@login_required
def index():
    """Display paginated and filterable spaces table with live availability badges."""
    # Get filter parameters
    building_id = request.args.get('building', type=int)
    floor = request.args.get('floor', type=int)
    space_type = request.args.get('type', '')
    status_filter = request.args.get('status', '')
    page = request.args.get('page', 1, type=int)

    # Build query
    query = Space.query.join(Building)

    if building_id:
        query = query.filter(Space.building_id == building_id)
    if floor is not None and request.args.get('floor'):
        query = query.filter(Space.floor == floor)
    if space_type:
        query = query.filter(Space.type == space_type)

    # Order by building name, then nomenclature
    query = query.order_by(Building.name, Space.nomenclature)
    spaces = query.all()

    # Apply status filter after loading (availability is computed in Python)
    if status_filter:
        spaces = [s for s in spaces if get_space_availability(s) == status_filter]

    # Get buildings for filter dropdown
    buildings = Building.query.order_by(Building.name).all()

    # Get distinct floors
    floors = sorted(set(s.floor for s in Space.query.all()))

    return render_template('spaces/index.html',
                           spaces=spaces,
                           buildings=buildings,
                           floors=floors,
                           current_building=building_id,
                           current_floor=floor if request.args.get('floor') else None,
                           current_type=space_type,
                           current_status=status_filter,
                           get_availability=get_space_availability)


@spaces_bp.route('/api/spaces/status')
@login_required
def api_spaces_status():
    """JSON API returning current availability status for all spaces.

    Polled by the frontend every 60 seconds to update status badges
    without a full page reload.

    Returns:
        JSON object with space IDs as keys and status/nomenclature as values.
    """
    spaces = Space.query.all()
    result = {}
    for space in spaces:
        result[space.id] = {
            'status': get_space_availability(space),
            'nomenclature': space.nomenclature,
        }
    return jsonify(result)
