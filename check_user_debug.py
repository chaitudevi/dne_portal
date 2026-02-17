from app import create_app, db
from models import User
from werkzeug.security import check_password_hash

app = create_app()

def debug_user(employee_id, plain_password):
    with app.app_context():
        print(f"--- Debugging User: {employee_id} ---")
        user = User.query.filter_by(employee_id=employee_id).first()
        
        if not user:
            print(f"ERROR: User '{employee_id}' NOT FOUND in database.")
            # List all users to see what's there
            all_users = User.query.all()
            print(f"Available users: {[u.employee_id for u in all_users]}")
            return

        print(f"User Found: '{user.employee_id}' (ID: {user.id})")
        print(f"stored password hash: {user.password[:20]}...")
        
        match = check_password_hash(user.password, plain_password)
        print(f"Checking password '{plain_password}': {'MATCH' if match else 'MISMATCH'}")
        
        if not match:
            print("Try resetting it again...")

if __name__ == "__main__":
    debug_user('EMP001', 'user')
