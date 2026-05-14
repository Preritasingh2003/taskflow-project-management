from flask import render_template, redirect, url_for, flash, request, jsonify, Blueprint
from flask_login import login_required, current_user
from app.extensions import db
from app.models import Project, TeamMember, User

projects_bp = Blueprint('projects', __name__, url_prefix='/projects')


@projects_bp.route('/')
@login_required
def list_projects():
    """List all projects the current user is a member of."""
    memberships = TeamMember.query.filter_by(user_id=current_user.id).all()
    project_ids = [m.project_id for m in memberships]
    projects = Project.query.filter(Project.id.in_(project_ids)).order_by(Project.updated_at.desc()).all()

    # Attach stats to each project
    for p in projects:
        p.task_count = p.tasks.count()
        p.member_count = p.members.count()
        p.done_count = p.tasks.filter_by(status='done').count()

    return render_template('projects/list.html', projects=projects)


@projects_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_project():
    """Create a new project. Creator becomes project admin."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()

        if not name:
            flash('Project name is required.', 'danger')
            return render_template('projects/create.html')

        if len(name) > 200:
            flash('Project name must be under 200 characters.', 'danger')
            return render_template('projects/create.html')

        project = Project(
            name=name,
            description=description,
            created_by=current_user.id
        )
        db.session.add(project)
        db.session.flush()  # Get project.id

        # Add creator as project admin
        member = TeamMember(
            project_id=project.id,
            user_id=current_user.id,
            role='admin'
        )
        db.session.add(member)
        db.session.commit()

        flash(f'Project "{name}" created successfully!', 'success')
        return redirect(url_for('projects.detail', project_id=project.id))

    return render_template('projects/create.html')


@projects_bp.route('/<int:project_id>')
@login_required
def detail(project_id):
    """View project detail with team members and tasks."""
    project = Project.query.get_or_404(project_id)

    if not project.is_member(current_user.id):
        flash('You do not have access to this project.', 'danger')
        return redirect(url_for('projects.list_projects'))

    members = TeamMember.query.filter_by(project_id=project.id).all()
    tasks = project.tasks.order_by(db.text('due_date ASC NULLS LAST')).all()
    is_admin = project.is_admin(current_user.id)

    # Get all users for the "add member" dropdown (exclude existing members)
    member_ids = [m.user_id for m in members]
    available_users = User.query.filter(User.id.notin_(member_ids)).all()

    return render_template('projects/detail.html',
                           project=project,
                           members=members,
                           tasks=tasks,
                           is_admin=is_admin,
                           available_users=available_users)


@projects_bp.route('/<int:project_id>/edit', methods=['POST'])
@login_required
def edit_project(project_id):
    """Update project name/description. Admin only."""
    project = Project.query.get_or_404(project_id)

    if not project.is_admin(current_user.id):
        flash('Only project admins can edit projects.', 'danger')
        return redirect(url_for('projects.detail', project_id=project.id))

    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()

    if not name:
        flash('Project name is required.', 'danger')
        return redirect(url_for('projects.detail', project_id=project.id))

    project.name = name
    project.description = description
    db.session.commit()

    flash('Project updated successfully!', 'success')
    return redirect(url_for('projects.detail', project_id=project.id))


@projects_bp.route('/<int:project_id>/delete', methods=['POST'])
@login_required
def delete_project(project_id):
    """Delete project. Admin only."""
    project = Project.query.get_or_404(project_id)

    if not project.is_admin(current_user.id):
        flash('Only project admins can delete projects.', 'danger')
        return redirect(url_for('projects.detail', project_id=project.id))

    db.session.delete(project)
    db.session.commit()

    flash('Project deleted successfully.', 'success')
    return redirect(url_for('projects.list_projects'))


@projects_bp.route('/<int:project_id>/members/add', methods=['POST'])
@login_required
def add_member(project_id):
    """Add a member to the project. Admin only."""
    project = Project.query.get_or_404(project_id)

    if not project.is_admin(current_user.id):
        flash('Only project admins can add members.', 'danger')
        return redirect(url_for('projects.detail', project_id=project.id))

    user_id = request.form.get('user_id', type=int)
    role = request.form.get('role', 'member')

    if not user_id:
        flash('Please select a user.', 'danger')
        return redirect(url_for('projects.detail', project_id=project.id))

    user = User.query.get(user_id)
    if not user:
        flash('User not found.', 'danger')
        return redirect(url_for('projects.detail', project_id=project.id))

    if project.is_member(user_id):
        flash('User is already a member of this project.', 'warning')
        return redirect(url_for('projects.detail', project_id=project.id))

    if role not in ('admin', 'member'):
        role = 'member'

    member = TeamMember(project_id=project.id, user_id=user_id, role=role)
    db.session.add(member)
    db.session.commit()

    flash(f'{user.username} added to the project as {role}.', 'success')
    return redirect(url_for('projects.detail', project_id=project.id))


@projects_bp.route('/<int:project_id>/members/<int:user_id>/remove', methods=['POST'])
@login_required
def remove_member(project_id, user_id):
    """Remove a member from the project. Admin only."""
    project = Project.query.get_or_404(project_id)

    if not project.is_admin(current_user.id):
        flash('Only project admins can remove members.', 'danger')
        return redirect(url_for('projects.detail', project_id=project.id))

    if user_id == current_user.id:
        flash('You cannot remove yourself from the project.', 'warning')
        return redirect(url_for('projects.detail', project_id=project.id))

    member = TeamMember.query.filter_by(project_id=project.id, user_id=user_id).first()
    if not member:
        flash('Member not found.', 'danger')
        return redirect(url_for('projects.detail', project_id=project.id))

    db.session.delete(member)
    db.session.commit()

    flash('Member removed from the project.', 'success')
    return redirect(url_for('projects.detail', project_id=project.id))
