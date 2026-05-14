from flask import render_template, redirect, url_for, flash, request, jsonify, Blueprint
from flask_login import login_required, current_user
from datetime import datetime, timezone
from app.extensions import db, csrf
from app.models import Project, Task, TeamMember, User

tasks_bp = Blueprint('tasks', __name__, url_prefix='/tasks')


@tasks_bp.route('/project/<int:project_id>')
@login_required
def task_board(project_id):
    """Kanban-style task board for a project."""
    project = Project.query.get_or_404(project_id)

    if not project.is_member(current_user.id):
        flash('You do not have access to this project.', 'danger')
        return redirect(url_for('projects.list_projects'))

    tasks = project.tasks.all()
    is_admin = project.is_admin(current_user.id)
    members = TeamMember.query.filter_by(project_id=project.id).all()
    member_users = [User.query.get(m.user_id) for m in members]

    # Group tasks by status
    board = {
        'todo': [t for t in tasks if t.status == 'todo'],
        'in_progress': [t for t in tasks if t.status == 'in_progress'],
        'review': [t for t in tasks if t.status == 'review'],
        'done': [t for t in tasks if t.status == 'done'],
    }

    return render_template('tasks/board.html',
                           project=project,
                           board=board,
                           is_admin=is_admin,
                           member_users=member_users)


@tasks_bp.route('/project/<int:project_id>/create', methods=['POST'])
@login_required
def create_task(project_id):
    """Create a new task in a project. Admin only."""
    project = Project.query.get_or_404(project_id)

    if not project.is_admin(current_user.id):
        flash('Only project admins can create tasks.', 'danger')
        return redirect(url_for('tasks.task_board', project_id=project.id))

    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    priority = request.form.get('priority', 'medium')
    assigned_to = request.form.get('assigned_to', type=int)
    due_date_str = request.form.get('due_date', '').strip()

    if not title:
        flash('Task title is required.', 'danger')
        return redirect(url_for('tasks.task_board', project_id=project.id))

    if priority not in ('low', 'medium', 'high', 'critical'):
        priority = 'medium'

    due_date = None
    if due_date_str:
        try:
            due_date = datetime.strptime(due_date_str, '%Y-%m-%d').replace(tzinfo=timezone.utc)
        except ValueError:
            flash('Invalid date format.', 'danger')
            return redirect(url_for('tasks.task_board', project_id=project.id))

    # Validate assigned_to is a project member
    if assigned_to:
        if not project.is_member(assigned_to):
            flash('Assigned user is not a member of this project.', 'danger')
            return redirect(url_for('tasks.task_board', project_id=project.id))

    task = Task(
        title=title,
        description=description,
        status='todo',
        priority=priority,
        project_id=project.id,
        assigned_to=assigned_to if assigned_to else None,
        created_by=current_user.id,
        due_date=due_date
    )
    db.session.add(task)
    db.session.commit()

    flash(f'Task "{title}" created successfully!', 'success')
    return redirect(url_for('tasks.task_board', project_id=project.id))


@tasks_bp.route('/<int:task_id>/update', methods=['POST'])
@login_required
def update_task(task_id):
    """Update a task. Admin can update everything, members can update their assigned tasks."""
    task = Task.query.get_or_404(task_id)
    project = Project.query.get_or_404(task.project_id)

    is_admin = project.is_admin(current_user.id)
    is_assigned = task.assigned_to == current_user.id

    if not is_admin and not is_assigned:
        flash('You do not have permission to update this task.', 'danger')
        return redirect(url_for('tasks.task_board', project_id=project.id))

    if is_admin:
        title = request.form.get('title', '').strip()
        if title:
            task.title = title
        description = request.form.get('description', '').strip()
        task.description = description

        priority = request.form.get('priority')
        if priority in ('low', 'medium', 'high', 'critical'):
            task.priority = priority

        assigned_to = request.form.get('assigned_to', type=int)
        if assigned_to and project.is_member(assigned_to):
            task.assigned_to = assigned_to
        elif assigned_to == 0 or assigned_to is None:
            task.assigned_to = None

        due_date_str = request.form.get('due_date', '').strip()
        if due_date_str:
            try:
                task.due_date = datetime.strptime(due_date_str, '%Y-%m-%d').replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        else:
            task.due_date = None

    # Both admin and assigned members can change status
    status = request.form.get('status')
    if status in ('todo', 'in_progress', 'review', 'done'):
        task.status = status

    db.session.commit()
    flash('Task updated successfully!', 'success')
    return redirect(url_for('tasks.task_board', project_id=project.id))


@tasks_bp.route('/<int:task_id>/status', methods=['POST'])
@login_required
def update_status(task_id):
    """Quick status change via AJAX. Returns JSON."""
    task = Task.query.get_or_404(task_id)
    project = Project.query.get_or_404(task.project_id)

    is_admin = project.is_admin(current_user.id)
    is_assigned = task.assigned_to == current_user.id

    if not is_admin and not is_assigned:
        return jsonify({'error': 'Permission denied'}), 403

    data = request.get_json()
    if not data:
        # Fall back to form data
        status = request.form.get('status')
    else:
        status = data.get('status')

    if status not in ('todo', 'in_progress', 'review', 'done'):
        return jsonify({'error': 'Invalid status'}), 400

    task.status = status
    db.session.commit()

    return jsonify({'success': True, 'task_id': task.id, 'status': status})


@tasks_bp.route('/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_task(task_id):
    """Delete a task. Admin only."""
    task = Task.query.get_or_404(task_id)
    project = Project.query.get_or_404(task.project_id)

    if not project.is_admin(current_user.id):
        flash('Only project admins can delete tasks.', 'danger')
        return redirect(url_for('tasks.task_board', project_id=project.id))

    project_id = task.project_id
    db.session.delete(task)
    db.session.commit()

    flash('Task deleted successfully.', 'success')
    return redirect(url_for('tasks.task_board', project_id=project_id))
