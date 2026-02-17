from flask import Blueprint, render_template, redirect, url_for, request, flash, send_file
from flask_login import login_required, current_user
from models import NoteSheet, User
from app import db
from datetime import datetime
import pandas as pd
import io

main = Blueprint('main', __name__)

@main.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.home'))
    return redirect(url_for('auth.login'))

@main.route('/home')
@login_required
def home():
    return render_template('home.html')

@main.route('/dashboard')
@login_required
def dashboard():
    # Manager sees ALL notes
    if current_user.role == 'manager':
        notes = NoteSheet.query.order_by(NoteSheet.created_at.desc()).all()
    else:
        # Regular User sees only notes marked to them
        notes = NoteSheet.query.filter_by(internal_dept_marked_to=current_user.employee_id).order_by(NoteSheet.created_at.desc()).all()
    
    # Analytics Data (Calculated based on visible notes)
    total_notes = len(notes)
    pending_notes = len([n for n in notes if n.current_status == 'Pending'])
    completed_notes = len([n for n in notes if n.current_status == 'Completed'])
    
    # User Lookup Map (ID -> Name)
    users = User.query.all()
    user_map = {u.employee_id: u.name or u.employee_id for u in users}

    # Department Distribution
    dept_counts = {}
    for n in notes:
        # Resolve 'internal_dept_marked_to' to Name if possible, else keep ID/Dept
        marked_name = user_map.get(n.internal_dept_marked_to, "Unassigned")
        dept_counts[marked_name] = dept_counts.get(marked_name, 0) + 1
        
    return render_template('dashboard.html', 
                         notes=notes, 
                         total=total_notes, 
                         pending=pending_notes, 
                         completed=completed_notes,
                         dept_counts=dept_counts,
                         user_map=user_map)

@main.route('/add_note', methods=['GET', 'POST'])
@login_required
def add_note():
    # Only Managers can add new notes
    if current_user.role != 'manager':
        flash('Unauthorized: Only Managers can create new NoteSheets.')
        return redirect(url_for('main.dashboard'))

    if request.method == 'POST':
        try:
            sl_no = request.form.get('sl_no')
            subject = request.form.get('subject')
            sender = request.form.get('sender')
            
            # Helper to parse date or return None
            def parse_date(d_str):
                return datetime.strptime(d_str, '%Y-%m-%d').date() if d_str else None
            
            date_receipt = parse_date(request.form.get('date_receipt_de'))
            date_internal = parse_date(request.form.get('internal_dept_marked_date'))
            date_hod = parse_date(request.form.get('sent_to_de_hod_date'))
            date_outside = parse_date(request.form.get('outside_dept_marked_date'))
            
            new_note = NoteSheet(
                sl_no=sl_no,
                subject=subject,
                sender=sender,
                date_receipt_de=date_receipt,
                internal_dept_marked_to=request.form.get('internal_dept_marked_to'),
                internal_dept_marked_date=date_internal,
                sent_to_de_hod_date=date_hod,
                marked_to_outside_dept=request.form.get('marked_to_outside_dept'),
                outside_dept_marked_date=date_outside,
                current_status=request.form.get('current_status'),
                remarks=request.form.get('remarks'),
                created_by_id=current_user.id
            )
            
            db.session.add(new_note)
            db.session.commit()
            flash('NoteSheet added successfully!')
            return redirect(url_for('main.dashboard'))
            
        except Exception as e:
            flash(f'Error adding note: {str(e)}')
            
    users = User.query.all()
    return render_template('note_form.html', mode='add', users=users)

@main.route('/edit_note/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_note(id):
    note = NoteSheet.query.get_or_404(id)
    users = User.query.all()
    
    if request.method == 'POST':
        try:
            def parse_date(d_str):
                return datetime.strptime(d_str, '%Y-%m-%d').date() if d_str else None

            if current_user.role == 'manager':
                # Full Update for Manager
                note.sl_no = request.form.get('sl_no')
                note.subject = request.form.get('subject')
                note.sender = request.form.get('sender')
                
                note.date_receipt_de = parse_date(request.form.get('date_receipt_de'))
                note.internal_dept_marked_to = request.form.get('internal_dept_marked_to')
                note.internal_dept_marked_date = parse_date(request.form.get('internal_dept_marked_date'))
                note.sent_to_de_hod_date = parse_date(request.form.get('sent_to_de_hod_date'))
                note.marked_to_outside_dept = request.form.get('marked_to_outside_dept')
                note.outside_dept_marked_date = parse_date(request.form.get('outside_dept_marked_date'))
                note.current_status = request.form.get('current_status')
                note.remarks = request.form.get('remarks')
            else:
                # Partial Update for Employee
                new_date = parse_date(request.form.get('sent_to_de_hod_date'))
                note.sent_to_de_hod_date = new_date
                note.remarks = request.form.get('remarks')
                
                # Auto-update status to notify manager
                if new_date:
                    note.current_status = 'Forwarded' # Or 'Returned to Manager'
            
            db.session.commit()
            flash('NoteSheet updated successfully!')
            return redirect(url_for('main.dashboard'))
            
        except Exception as e:
            flash(f'Error updating note: {str(e)}')
            
    return render_template('note_form.html', note=note, mode='edit', users=users)

@main.route('/delete_note/<int:id>')
@login_required
def delete_note(id):
    note = NoteSheet.query.get_or_404(id)
    db.session.delete(note)
    db.session.commit()
    flash('NoteSheet deleted.')
    return redirect(url_for('main.dashboard'))

@main.route('/export_excel')
@login_required
def export_excel():
    notes = NoteSheet.query.all()
    
    data = []
    for n in notes:
        data.append({
            'Sl No': n.sl_no,
            'Subject': n.subject,
            'Sender': n.sender,
            'Date Receipt (D&E)': n.date_receipt_de,
            'Internal Dept Marked To': n.internal_dept_marked_to,
            'Date Internal': n.internal_dept_marked_date,
            'Date Sent to HOD': n.sent_to_de_hod_date,
            'Outside Dept Marked': n.marked_to_outside_dept,
            'Date Outside': n.outside_dept_marked_date,
            'Pending Days': n.internal_pending_days,
            'Status': n.current_status,
            'Remarks': n.remarks
        })
        
    df = pd.DataFrame(data)
    
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='NoteSheets')
        
    output.seek(0)
    return send_file(output, download_name="notesheet_tracker.xlsx", as_attachment=True)

@main.route('/debug_db')
def debug_db():
    uri = str(db.engine.url)
    if 'sqlite' in uri:
        return f"Database Type: SQLite (Local File) <br> URI: {uri}"
    elif 'postgresql' in uri:
        # Hide password for security
        safe_uri = uri.split(':')[0] + "://...@" + uri.split('@')[-1]
        return f"Database Type: PostgreSQL (Supabase/External) <br> Host: {safe_uri}"
    else:
        return f"Database Type: Unknown <br> URI: {uri}"
