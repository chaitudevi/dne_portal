from app import create_app, db
from models import AllowedUser
from routes_auth import AUTHORIZED_PERSONNEL

app = create_app()

with app.app_context():
    ids_to_check = ['120286', '120288']
    mismatch_count = 0
    
    print(f"{'ID':<10} {'DB Name':<30} {'Code Name':<30} {'Status':<10}")
    print("-" * 85)
    
    for emp_id in ids_to_check:
        user = AllowedUser.query.filter_by(employee_id=emp_id).first()
        code_name = AUTHORIZED_PERSONNEL.get(emp_id, "NOT FOUND")
        
        if user:
            db_name = user.name
            if db_name != code_name:
                print(f"{emp_id:<10} {db_name:<30} {code_name:<30} MISMATCH")
                # Fix it
                user.name = code_name
                mismatch_count += 1
            else:
                print(f"{emp_id:<10} {db_name:<30} {code_name:<30} MATCH")
        else:
            print(f"{emp_id:<10} {'(missing)':<30} {code_name:<30} MISSING")
            # Create it
            new_user = AllowedUser(employee_id=emp_id, name=code_name)
            db.session.add(new_user)
            mismatch_count += 1

    if mismatch_count > 0:
        db.session.commit()
        print(f"\nUpdated {mismatch_count} discrepancies.")
    else:
        print("\nNo discrepancies found.")
