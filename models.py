from app import db
from flask_login import UserMixin
from datetime import datetime

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(20), unique=True, nullable=False) # Changed from username
    password = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(100), nullable=True)
    designation = db.Column(db.String(100), nullable=True)
    section = db.Column(db.String(100), nullable=True)
    role = db.Column(db.String(20), default='user') # 'manager', 'user', 'admin'
    department = db.Column(db.String(50), nullable=True)
    email = db.Column(db.String(120), nullable=True)
    profile_pic = db.Column(db.String(120), nullable=True)

class AllowedUser(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_id = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)

class SpecNumber(db.Model):
    __tablename__ = 'spec_numbers'
    id = db.Column(db.Integer, primary_key=True)
    section = db.Column(db.String(10), nullable=False)
    unit1 = db.Column(db.String(10), nullable=False)
    unit2 = db.Column(db.String(10), nullable=True)
    year = db.Column(db.Integer, nullable=False)
    number = db.Column(db.Integer, nullable=False)
    full_number = db.Column(db.String(100), nullable=False, unique=True)
    title = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.String(80), nullable=False)

class DrawingNumber(db.Model):
    __tablename__ = 'drawing_numbers'
    id = db.Column(db.Integer, primary_key=True)
    section = db.Column(db.String(10), nullable=False)
    unit = db.Column(db.String(10), nullable=False)
    subunit = db.Column(db.String(20), nullable=True)
    year = db.Column(db.Integer, nullable=False)
    number = db.Column(db.Integer, nullable=False)
    full_number = db.Column(db.String(100), nullable=False, unique=True)
    title = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.String(80), nullable=False)


class NoteSheet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sl_no = db.Column(db.String(50), unique=True, nullable=False) # Manually entered or auto-generated
    subject = db.Column(db.String(200), nullable=False)
    sender = db.Column(db.String(100), nullable=False)
    
    # Dates
    date_receipt_de = db.Column(db.Date, nullable=True)
    internal_dept_marked_date = db.Column(db.Date, nullable=True)
    sent_to_de_hod_date = db.Column(db.Date, nullable=True)
    outside_dept_marked_date = db.Column(db.Date, nullable=True)
    
    # Tracking
    internal_dept_marked_to = db.Column(db.String(100), nullable=True)
    marked_to_outside_dept = db.Column(db.String(100), nullable=True)
    
    current_status = db.Column(db.String(50), default='Pending') # Pending, Completed, Forwarded
    remarks = db.Column(db.Text, nullable=True)
    
    # Metadata
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    @property
    def internal_pending_days(self):
        if self.date_receipt_de:
            delta = datetime.utcnow().date() - self.date_receipt_de
            return delta.days
        return 0
