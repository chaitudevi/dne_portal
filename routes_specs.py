from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file
from flask_login import login_required, current_user
from models import SpecNumber, DrawingNumber
from app import db
from datetime import datetime
import io

try:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
except ImportError:
    Workbook = None

specs = Blueprint('specs', __name__)

# ------------------------
# DROPDOWN OPTIONS
# ------------------------
SECTIONS = ["CIV", "ELEC", "GLT", "IA", "MECH", "STR", "TECH", "UT"]
UNITS = ["COB", "CPP", "SP", "BF", "SMS1", "SMS2", "RMHP", "LMMM", "WRM1", "MMSM",
         "WRM2", "SBM", "STM", "RS", "UTL", "WS", "PDS", "INST", "AUT", "TEL",
         "MINES", "TS", "STORE", "GLT", "BLDG"]

# ------------------------
# HELPER FUNCTIONS
# ------------------------
def generate_spec_number(section, unit1, unit2, year):
    """Generate the next specification number"""
    yy = str(year)[-2:]

    # Query the last record for the given year, regardless of section, unit1, unit2
    # NOTE: The original request logic was global sequence per year. Preserving that.
    last_record = (SpecNumber.query
                   .filter_by(year=year)
                   .order_by(SpecNumber.number.desc())
                   .first())

    # Start with 1 if no record exists, otherwise increment the last number
    next_no = 1 if not last_record else last_record.number + 1

    # Format the spec number based on whether unit2 is provided
    if unit2:
        spec_no = f"{yy}/VSP/D&E/TS/{section}/{unit1}/{unit2}/{next_no:03d}"
    else:
        spec_no = f"{yy}/VSP/D&E/TS/{section}/{unit1}/{next_no:03d}"

    return spec_no, next_no


def generate_drawing_number(section, unit, subunit, year):
    """Generate the next drawing number"""
    yy = str(year)[-2:]

    last_record = (DrawingNumber.query
                   .filter_by(year=year)
                   .order_by(DrawingNumber.number.desc())
                   .first())

    next_no = 1 if not last_record else last_record.number + 1

    if subunit:
        draw_no = f"{yy}/VSP/D&E/DRG/{section}/{unit}/{subunit}/{next_no:03d}"
    else:
        draw_no = f"{yy}/VSP/D&E/DRG/{section}/{unit}/{next_no:03d}"

    return draw_no, next_no

# ------------------------
# ROUTES
# ------------------------

@specs.route('/specification', methods=['GET', 'POST'])
@login_required
def specification():
    current_year = datetime.now().year
    spec_no = None
    spec_list = []
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    search_title = request.args.get('search_title', '').strip()
    page = request.args.get('page', 1, type=int)
    per_page = 10

    if request.method == 'POST':
        try:
            section = request.form.get('section')
            unit1 = request.form.get('unit1')
            unit2 = request.form.get('unit2', '').strip() or None
            title = request.form.get('title', '').strip()
            year = int(request.form.get('year'))

            if not section or not unit1:
                flash('Section and Unit1 are required.')
                return redirect(url_for('specs.specification'))

            spec_no, next_no = generate_spec_number(section, unit1, unit2, year)

            # Check uniqueness just in case
            if SpecNumber.query.filter_by(full_number=spec_no).first():
                 flash(f'Error: Generated number {spec_no} already exists. Please try again.')
                 return redirect(url_for('specs.specification'))

            new_entry = SpecNumber(
                section=section,
                unit1=unit1,
                unit2=unit2,
                year=year,
                number=next_no,
                full_number=spec_no,
                title=title,
                created_by=current_user.employee_id
            )
            db.session.add(new_entry)
            db.session.commit()

            flash(f'Specification number generated: {spec_no}')

        except Exception as e:
            db.session.rollback()
            flash(f'Error generating specification: {str(e)}')

    # Handle GET request with date and title filtering
    # Join with User (or AllowedUser) to get the name.
    # We use a left outer join to still show records even if user is deleted/missing
    from models import AllowedUser
    query = db.session.query(SpecNumber, AllowedUser.name).outerjoin(AllowedUser, SpecNumber.created_by == AllowedUser.employee_id)
    
    if start_date and end_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            end_dt = end_dt.replace(hour=23, minute=59, second=59)
            query = query.filter(SpecNumber.created_at >= start_dt).filter(SpecNumber.created_at <= end_dt)
        except ValueError:
            flash('Invalid date format.')
            
    if search_title:
        query = query.filter(SpecNumber.title.ilike(f'%{search_title}%'))

    pagination = query.order_by(SpecNumber.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    spec_list = pagination.items  # This will be a list of tuples (SpecNumber, name)

    return render_template('specification.html',
                         sections=SECTIONS,
                         units=UNITS,
                         year=current_year,
                         spec_no=spec_no,
                         specs=spec_list,
                         start_date=start_date,
                         end_date=end_date,
                         search_title=search_title,
                         pagination=pagination)


@specs.route('/drawing', methods=['GET', 'POST'])
@login_required
def drawing():
    current_year = datetime.now().year
    draw_no = None
    drawing_list = []
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    search_title = request.args.get('search_title', '').strip()

    if request.method == 'POST':
        try:
            section = request.form.get('section')
            unit = request.form.get('unit')
            subunit = request.form.get('subunit', '').strip() or None
            title = request.form.get('title', '').strip()
            year = int(request.form.get('year'))

            if not section or not unit:
                flash('Section and Unit are required.')
                return redirect(url_for('specs.drawing'))

            draw_no, next_no = generate_drawing_number(section, unit, subunit, year)
            
            if DrawingNumber.query.filter_by(full_number=draw_no).first():
                 flash(f'Error: Generated number {draw_no} already exists. Please try again.')
                 return redirect(url_for('specs.drawing'))

            new_entry = DrawingNumber(
                section=section,
                unit=unit,
                subunit=subunit,
                year=year,
                number=next_no,
                full_number=draw_no,
                title=title,
                created_by=current_user.employee_id
            )
            db.session.add(new_entry)
            db.session.commit()

            flash(f'Drawing number generated: {draw_no}')

        except Exception as e:
            db.session.rollback()
            flash(f'Error generating drawing: {str(e)}')

    # Handle GET request
    # Join with User (or AllowedUser) to get the name.
    from models import AllowedUser
    query = db.session.query(DrawingNumber, AllowedUser.name).outerjoin(AllowedUser, DrawingNumber.created_by == AllowedUser.employee_id)
    
    if start_date and end_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            end_dt = end_dt.replace(hour=23, minute=59, second=59)
            query = query.filter(DrawingNumber.created_at >= start_dt).filter(DrawingNumber.created_at <= end_dt)
        except ValueError:
            flash('Invalid date format.')
            
    if search_title:
        query = query.filter(DrawingNumber.title.ilike(f'%{search_title}%'))

    drawing_list = query.order_by(DrawingNumber.created_at.desc()).limit(50).all() 

    return render_template('drawing.html',
                         sections=SECTIONS,
                         units=UNITS,
                         year=current_year,
                         draw_no=draw_no,
                         drawings=drawing_list,
                         start_date=start_date,
                         end_date=end_date,
                         search_title=search_title)


@specs.route('/export/specifications')
@login_required
def export_specifications():
    """Export specification numbers to Excel"""
    if Workbook is None:
        flash('Excel export not available. Please install openpyxl.')
        return redirect(url_for('specs.specification'))

    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')

    query = SpecNumber.query

    if start_date and end_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            end_dt = end_dt.replace(hour=23, minute=59, second=59)
            query = query.filter(SpecNumber.created_at >= start_dt).filter(SpecNumber.created_at <= end_dt)
        except ValueError:
            flash('Invalid date format.')
            return redirect(url_for('specs.specification'))

    spec_list = query.order_by(SpecNumber.created_at.desc()).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Specifications"

    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=12)
    header_alignment = Alignment(horizontal="center", vertical="center")

    headers = ['Specification Number', 'Section', 'Unit1', 'Unit2', 'Year', 'Created By', 'Created At']
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_alignment

    for row_num, spec in enumerate(spec_list, 2):
        ws.cell(row=row_num, column=1, value=spec.full_number)
        ws.cell(row=row_num, column=2, value=spec.section)
        ws.cell(row=row_num, column=3, value=spec.unit1)
        ws.cell(row=row_num, column=4, value=spec.unit2 or '')
        ws.cell(row=row_num, column=5, value=spec.year)
        ws.cell(row=row_num, column=6, value=spec.created_by)
        ws.cell(row=row_num, column=7, value=spec.created_at.strftime('%Y-%m-%d %H:%M:%S'))

    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'specifications_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    )


@specs.route('/export/drawings')
@login_required
def export_drawings():
    """Export drawing numbers to Excel"""
    if Workbook is None:
        flash('Excel export not available. Please install openpyxl.')
        return redirect(url_for('specs.drawing'))

    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')

    query = DrawingNumber.query

    if start_date and end_date:
        try:
            start_dt = datetime.strptime(start_date, "%Y-%m-%d")
            end_dt = datetime.strptime(end_date, "%Y-%m-%d")
            end_dt = end_dt.replace(hour=23, minute=59, second=59)
            query = query.filter(DrawingNumber.created_at >= start_dt).filter(DrawingNumber.created_at <= end_dt)
        except ValueError:
            flash('Invalid date format.')
            return redirect(url_for('specs.drawing'))

    drawing_list = query.order_by(DrawingNumber.created_at.desc()).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "Drawings"

    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=12)
    header_alignment = Alignment(horizontal="center", vertical="center")

    headers = ['Drawing Number', 'Section', 'Unit', 'Subunit', 'Year', 'Created By', 'Created At']
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_num, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = header_alignment

    for row_num, drawing in enumerate(drawing_list, 2):
        ws.cell(row=row_num, column=1, value=drawing.full_number)
        ws.cell(row=row_num, column=2, value=drawing.section)
        ws.cell(row=row_num, column=3, value=drawing.unit)
        ws.cell(row=row_num, column=4, value=drawing.subunit or '')
        ws.cell(row=row_num, column=5, value=drawing.year)
        ws.cell(row=row_num, column=6, value=drawing.created_by)
        ws.cell(row=row_num, column=7, value=drawing.created_at.strftime('%Y-%m-%d %H:%M:%S'))

    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column_letter].width = adjusted_width

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'drawings_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
    )
