import os
import uuid
from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from models import db, User
from markupsafe import Markup, escape


class _FormField:
    def __init__(self, name, label, data='', field_type='text'):
        self.name = name
        self.label = Markup(f'<label for="{name}">{escape(label)}</label>')
        self.data = data
        self.field_type = field_type

    def __call__(self, **attrs):
        attributes = {'type': self.field_type, 'name': self.name, 'id': self.name}
        if self.field_type != 'file' and self.data:
            attributes['value'] = self.data
        attributes.update(attrs)
        rendered_attrs = ' '.join(
            f'{key.replace("_", "-")}="{escape(value)}"'
            for key, value in attributes.items()
        )
        return Markup(f'<input {rendered_attrs}>')


class ProfileForm:
    """Minimal profile form implementation, avoiding a missing local forms module."""

    def __init__(self, obj=None):
        display_name = request.form.get(
            'display_name', getattr(obj, 'display_name', '') or ''
        )
        self.display_name = _FormField('display_name', 'Display name', display_name)
        self.profile_pic = _FormField('profile_pic', 'Profile picture', field_type='file')
        self.profile_pic.data = request.files.get('profile_pic')
        self.errors = {}

    def validate_on_submit(self):
        if request.method != 'POST':
            return False
        if not self.display_name.data.strip():
            self.errors['display_name'] = ['This field is required.']
            return False
        return True

    def hidden_tag(self):
        return Markup('')

app = Flask(__name__, instance_relative_config=True)
app.config['SECRET_KEY'] = 'profile-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(app.instance_path, 'app.db')
app.config['UPLOAD_FOLDER'] = os.path.join(app.static_folder, 'uploads')

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png'}
ALLOWED_MIMES = {'image/jpeg', 'image/png'}

db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

def valid_image(file):
    ext = file.filename.rsplit('.', 1)[-1].lower() if '.' in file.filename else ''
    return ext in ALLOWED_EXTENSIONS and file.mimetype in ALLOWED_MIMES

@app.route('/')
def index():
    return redirect(url_for('dashboard'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash("Invalid email or password.")

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("You have been logged out.")
    return redirect(url_for('login'))

@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    user = User.query.get_or_404(current_user.id)
    form = ProfileForm(obj=user)

    if form.validate_on_submit():
        user.display_name = form.display_name.data.strip()
        file = form.profile_pic.data
        if file and file.filename:
            if not valid_image(file):
                flash("Invalid file type. Only JPG, JPEG, and PNG images are allowed.")
                return redirect(url_for('dashboard'))
            safe_name = secure_filename(file.filename)
            unique_name = f"user_{current_user.id}_{uuid.uuid4().hex[:8]}_{safe_name}"
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
            user.image_filename = unique_name

        db.session.commit()
        flash("Profile updated successfully!")
        return redirect(url_for('dashboard'))

    return render_template('dashboard.html', form=form, user=user)

if __name__ == '__main__':
    os.makedirs(app.instance_path, exist_ok=True)
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    with app.app_context():
        db.create_all()
        if not User.query.filter_by(email='kurt@tup.edu.ph').first():
            test_user = User(
                email='kurt@tup.edu.ph',
                password=generate_password_hash('password123'),
                display_name='Kurt'
            )
            db.session.add(test_user)
            db.session.commit()

    app.run(debug=True)