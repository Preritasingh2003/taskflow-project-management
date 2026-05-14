from flask import render_template, jsonify, Blueprint
from flask_login import login_required, current_user
from datetime import datetime, timezone
from app.models import Project, TeamMember, Task

dashboard_bp = Blueprint('dashboard', __name__, url_prefix='/dashboard')


@dashboard_bp.route('/')
@login_required
def index():
    """Main dashboard page with stats and overview."""
    # Get user's projects
    memberships = TeamMember.query.filter_by(user_id=current_user.id).all()
    project_ids = [m.project_id for m in memberships]
    projects = Project.query.filter(Project.id.in_(project_ids)).all() if project_ids else []

    # Get all tasks from user's projects
    all_tasks = Task.query.filter(Task.project_id.in_(project_ids)).all() if project_ids else []
    my_tasks = [t for t in all_tasks if t.assigned_to == current_user.id]

    # Stats
    total_projects = len(projects)
    total_tasks = len(all_tasks)
    total_members = len(set(
        m.user_id for pid in project_ids
        for m in TeamMember.query.filter_by(project_id=pid).all()
    )) if project_ids else 0

    # Task stats
    todo_count = sum(1 for t in all_tasks if t.status == 'todo')
    in_progress_count = sum(1 for t in all_tasks if t.status == 'in_progress')
    review_count = sum(1 for t in all_tasks if t.status == 'review')
    done_count = sum(1 for t in all_tasks if t.status == 'done')

    # Overdue tasks
    now = datetime.utcnow()
    overdue_tasks = [t for t in all_tasks if t.due_date and t.status != 'done' and t.due_date.replace(tzinfo=None) < now]

    # My tasks breakdown
    my_todo = sum(1 for t in my_tasks if t.status == 'todo')
    my_in_progress = sum(1 for t in my_tasks if t.status == 'in_progress')
    my_review = sum(1 for t in my_tasks if t.status == 'review')
    my_done = sum(1 for t in my_tasks if t.status == 'done')

    # Recent tasks (last 10)
    recent_tasks = sorted(all_tasks, key=lambda t: t.created_at, reverse=True)[:10]

    return render_template('dashboard/index.html',
                           projects=projects,
                           total_projects=total_projects,
                           total_tasks=total_tasks,
                           total_members=total_members,
                           todo_count=todo_count,
                           in_progress_count=in_progress_count,
                           review_count=review_count,
                           done_count=done_count,
                           overdue_tasks=overdue_tasks,
                           overdue_count=len(overdue_tasks),
                           my_tasks=my_tasks,
                           my_todo=my_todo,
                           my_in_progress=my_in_progress,
                           my_review=my_review,
                           my_done=my_done,
                           recent_tasks=recent_tasks)


@dashboard_bp.route('/api/stats')
@login_required
def api_stats():
    """JSON endpoint for dashboard stats (for AJAX refresh)."""
    memberships = TeamMember.query.filter_by(user_id=current_user.id).all()
    project_ids = [m.project_id for m in memberships]
    all_tasks = Task.query.filter(Task.project_id.in_(project_ids)).all() if project_ids else []

    now = datetime.utcnow()

    return jsonify({
        'total_projects': len(project_ids),
        'total_tasks': len(all_tasks),
        'todo': sum(1 for t in all_tasks if t.status == 'todo'),
        'in_progress': sum(1 for t in all_tasks if t.status == 'in_progress'),
        'review': sum(1 for t in all_tasks if t.status == 'review'),
        'done': sum(1 for t in all_tasks if t.status == 'done'),
        'overdue': sum(1 for t in all_tasks if t.due_date and t.status != 'done' and t.due_date.replace(tzinfo=None) < now),
    })
