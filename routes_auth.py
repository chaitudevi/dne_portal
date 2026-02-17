from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app, session
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from models import User, AllowedUser
from app import db, mail
from flask_mail import Message
import os
import random
import string
import datetime

auth = Blueprint('auth', __name__)

# Kept for seeding purposes in init_db.py
AUTHORIZED_PERSONNEL = {
    '114031': 'VANISRI J',
    '119482': 'ASHOK CHAKRAVARTHY S',
    '119735': 'CS RATHORE',
    '119705': 'MONIKANDAN R',
    '120288': 'ABHAY DHURDE',
    '120286': 'MUDDA VASAVI MRUDULA',
    '110830': 'PAMIDESWARA RAO Ch',
    '121099': 'YANDAMURI UDAY VAMSI',
    '121104': 'Y V N N SANTOSH',
    '121141': 'PILAKA SANTOSH REDDY',
    '121143': 'SIVAKOTI SIVA PRASAD',
    '115735': 'NARASIMHA MURTHY Y',
    '122701': 'SIRIGUDI AVINASH',
    '123073': 'DEVI CHAITANYA AGURU',
    '120275': 'RAYAVARAPU NAGALAKSHMI',
    '120278': 'BADIREDDI SREE HARI',
    '120279': 'ROKHAYA SABARIN',
    '123421': 'KRISHNA GOPISETTI',
    '122154': 'BUDHA VARAHA NAGAMANI',
    '122840': 'MULAGAPAKA JAYALAKSHMI',
    'MGR001': 'System Manager', # Default Manager
    'EMP001': 'Test Employee'   # Default Test User
}

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        employee_id = request.form.get('employee_id', '').strip()
        password = request.form.get('password', '').strip()
        
        # 1. Check if allowed/active
        allowed = AllowedUser.query.filter_by(employee_id=employee_id).first()
        if not allowed:
            flash(f'Access Denied: Employee ID {employee_id} is not authorized.')
            return render_template('login.html')

        # 2. Authenticate
        user = User.query.filter_by(employee_id=employee_id).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('main.home'))
        else:
            flash('Invalid Employee ID or Password')
            
    return render_template('login.html')

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        employee_id = request.form.get('employee_id', '').strip()
        password = request.form.get('password')
        designation = request.form.get('designation')
        section = request.form.get('section')
        email = request.form.get('email') # Collect email during registration
        
        # Whitelist Validation (DB Check)
        allowed_entry = AllowedUser.query.filter_by(employee_id=employee_id).first()
        if not allowed_entry:
            flash(f'Employee ID {employee_id} is not authorized to register.')
            return redirect(url_for('auth.register'))
            
        if User.query.filter_by(employee_id=employee_id).first():
            flash('Employee ID already registered.')
            return redirect(url_for('auth.login'))
            
        # Auto-retrieve name from whitelist DB
        full_name = allowed_entry.name
        
        # specific admin/manager IDs
        is_manager = 'MGR' in employee_id or employee_id == '114031'

        new_user = User(
            employee_id=employee_id,
            password=generate_password_hash(password),
            name=full_name,
            designation=designation,
            section=section,
            department='D&E',
            role='manager' if is_manager else 'user',
            email=email
        )
        db.session.add(new_user)
        db.session.commit()
        flash(f'Registration successful! Welcome, {full_name}. Please login.')
        return redirect(url_for('auth.login'))
        
    return render_template('register.html')

@auth.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        
        # Update text fields
        if name:
            current_user.name = name
        if email:
            current_user.email = email
            
        # Handle Profile Pic Upload
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and file.filename != '' and allowed_file(file.filename):
                filename = secure_filename(f"{current_user.employee_id}_{file.filename}")
                upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'])
                
                # Ensure directory exists
                if not os.path.exists(upload_path):
                    os.makedirs(upload_path)
                    
                file.save(os.path.join(upload_path, filename))
                current_user.profile_pic = filename
                
        db.session.commit()
        flash('Profile updated successfully!')
        return redirect(url_for('auth.profile'))
        
    return render_template('profile.html')

@auth.route('/manage_users')
@login_required
def manage_users():
    if current_user.role != 'manager':
        flash('Unauthorized')
        return redirect(url_for('main.dashboard'))
    
    users = AllowedUser.query.all()
    return render_template('manage_users.html', users=users)

@auth.route('/manage_users/add', methods=['POST'])
@login_required
def add_allowed_user():
    if current_user.role != 'manager':
        return redirect(url_for('main.dashboard'))
        
    emp_id = request.form.get('employee_id')
    name = request.form.get('name') or "Authorized Personnel"
    
    if AllowedUser.query.filter_by(employee_id=emp_id).first():
        flash('User already allowed.')
    else:
        db.session.add(AllowedUser(employee_id=emp_id, name=name))
        db.session.commit()
        flash(f'Added {name} ({emp_id}) to whitelist.')
        
    return redirect(url_for('auth.manage_users'))

@auth.route('/manage_users/delete/<int:id>')
@login_required
def delete_allowed_user(id):
    if current_user.role != 'manager':
        return redirect(url_for('main.dashboard'))
        
    user = AllowedUser.query.get_or_404(id)
    name = user.name
    db.session.delete(user)
    db.session.commit()
    flash(f'Removed {name} from whitelist. They can no longer login.')
    return redirect(url_for('auth.manage_users'))

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))

@auth.route('/seed_db')
def seed_db():
    count = 0
    for emp_id, name in AUTHORIZED_PERSONNEL.items():
        if not AllowedUser.query.filter_by(employee_id=emp_id).first():
            db.session.add(AllowedUser(employee_id=emp_id, name=name))
            count += 1
    db.session.commit()
    return f"Seeded {count} new users to the allowlist."

# --- FORGOT PASSWORD / OTP LOGIC ---

@auth.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        employee_id = request.form.get('employee_id').strip()
        user = User.query.filter_by(employee_id=employee_id).first()
        
        if not user:
            flash('Employee ID not found.')
            return redirect(url_for('auth.forgot_password'))
            
        if not user.email:
            flash('No email linked to this account. Please contact admin to reset password.')
            return redirect(url_for('auth.login'))
            
        # Generate OTP
        otp = ''.join(random.choices(string.digits, k=6))
        
        # Store in session
        session['reset_otp'] = otp
        session['reset_emp_id'] = employee_id
        session['reset_expiry'] = (datetime.datetime.now() + datetime.timedelta(minutes=10)).isoformat()
        
        # Send Email
        try:
            msg = Message("Password Reset OTP", recipients=[user.email])
            msg.body = f"Your OTP for password reset is: {otp}\nIt expires in 10 minutes."
            mail.send(msg)
            flash(f'OTP sent to {user.email}')
            return redirect(url_for('auth.verify_otp'))
        except Exception as e:
            print(f"Mail Send Error: {e}")
            flash('Failed to send email. Please check server logs.')
            return redirect(url_for('auth.forgot_password'))
            
    return render_template('forgot_password.html')

@auth.route('/verify_otp', methods=['GET', 'POST'])
def verify_otp():
    if 'reset_otp' not in session:
        flash('Session expired. Please request OTP again.')
        return redirect(url_for('auth.forgot_password'))
        
    if request.method == 'POST':
        entered_otp = request.form.get('otp').strip()
        
        # Check expiry
        expiry = datetime.datetime.fromisoformat(session.get('reset_expiry'))
        if datetime.datetime.now() > expiry:
            flash('OTP has expired.')
            return redirect(url_for('auth.forgot_password'))
            
        if entered_otp == session.get('reset_otp'):
            session['reset_verified'] = True
            return redirect(url_for('auth.reset_password_new'))
        else:
            flash('Invalid OTP')
            
    return render_template('verify_otp.html')

@auth.route('/reset_password_new', methods=['GET', 'POST'])
def reset_password_new():
    if not session.get('reset_verified'):
        flash('Unauthorized access.')
        return redirect(url_for('auth.login'))
        
    if request.method == 'POST':
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if password != confirm_password:
            flash('Passwords do not match.')
            return redirect(url_for('auth.reset_password_new'))
            
        emp_id = session.get('reset_emp_id')
        user = User.query.filter_by(employee_id=emp_id).first()
        
        if user:
            user.password = generate_password_hash(password)
            db.session.commit()
            
            # Clear session
            session.pop('reset_otp', None)
            session.pop('reset_emp_id', None)
            session.pop('reset_expiry', None)
            session.pop('reset_verified', None)
            
            flash('Password reset successful. Please login.')
            return redirect(url_for('auth.login'))
        else:
            flash('User not found.')
            
    return render_template('reset_password_new.html')
