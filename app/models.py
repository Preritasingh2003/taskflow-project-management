from datetime import datetime, timezone
from flask_login import UserMixin
from app.extensions import db, login_manager


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='member')  # admin | member
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    # Relationships
    created_projects = db.relationship('Project', backref='creator', lazy='dynamic',
                                       foreign_keys='Project.created_by')
    team_memberships = db.relationship('TeamMember', backref='user', lazy='dynamic',
                                       cascade='all, delete-orphan')
    assigned_tasks = db.relationship('Task', backref='assignee', lazy='dynamic',
                                     foreign_keys='Task.assigned_to')

    def __repr__(self):
        return f'<User {self.username}>'


class Project(db.Model):
    __tablename__ = 'projects'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationships
    members = db.relationship('TeamMember', backref='project', lazy='dynamic',
                              cascade='all, delete-orphan')
    tasks = db.relationship('Task', backref='project', lazy='dynamic',
                            cascade='all, delete-orphan')

    def get_member(self, user_id):
        """Get a team member record for a specific user."""
        return TeamMember.query.filter_by(project_id=self.id, user_id=user_id).first()

    def is_admin(self, user_id):
        """Check if user is an admin of this project."""
        member = self.get_member(user_id)
        return member and member.role == 'admin'

    def is_member(self, user_id):
        """Check if user is a member (any role) of this project."""
        return self.get_member(user_id) is not None

    def __repr__(self):
        return f'<Project {self.name}>'


class TeamMember(db.Model):
    __tablename__ = 'team_members'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='member')  # admin | member
    joined_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint('project_id', 'user_id', name='unique_project_member'),
    )

    def __repr__(self):
        return f'<TeamMember project={self.project_id} user={self.user_id}>'


class Task(db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    description = db.Column(db.Text, default='')
    status = db.Column(db.String(20), nullable=False, default='todo')  # todo | in_progress | review | done
    priority = db.Column(db.String(20), nullable=False, default='medium')  # low | medium | high | critical
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    due_date = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    # Relationship for created_by
    creator = db.relationship('User', foreign_keys=[created_by], backref='created_tasks')

    @property
    def is_overdue(self):
        if self.due_date and self.status != 'done':
            now = datetime.utcnow()
            due = self.due_date.replace(tzinfo=None) if self.due_date.tzinfo else self.due_date
            return now > due
        return False

    def __repr__(self):
        return f'<Task {self.title}>'
