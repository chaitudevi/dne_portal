from app import create_app, db
from models import User
from werkzeug.security import generate_password_hash
import os

app = create_app()

with app.app_context():
    # Create tables (New file, so no need to delete old one)
    db.drop_all() # Reset database for schema changes
    db.create_all()
    print("Database tables created (v2).")
    
    # Create Seed Users
    try:
        # Seed Whitelist from Auth Routes
        from routes_auth import AUTHORIZED_PERSONNEL
        from models import AllowedUser
        
        print("Seeding Authorized Personnel...")
        for emp_id, name in AUTHORIZED_PERSONNEL.items():
            if not AllowedUser.query.filter_by(employee_id=emp_id).first():
                db.session.add(AllowedUser(employee_id=emp_id, name=name))
        
        if not User.query.filter_by(employee_id='MGR001').first():
            mgr = User(
                employee_id='MGR001', 
                password=generate_password_hash('manager'), 
                role='manager', 
                department='D&E',
                name='System Manager',
                designation='General Manager',
                section='D&E'
            )
            db.session.add(mgr)
            
        if not User.query.filter_by(employee_id='EMP001').first():
            emp1 = User(
                employee_id='EMP001', 
                password=generate_password_hash('user'), 
                role='user', 
                department='IT',
                name='Rahul Sharma',
                designation='Assistant Manager',
                section='IT'
            )
            db.session.add(emp1)
            
        db.session.commit()
        print("Users created:")
        print(" - Manager: MGR001 / manager")
        print(" - Employee: EMP001 / user")
        print(" - Whitelist populated from code.")
    except Exception as e:
        print(f"Error creating users: {e}")
