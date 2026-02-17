from app import create_app, db
from models import User
from werkzeug.security import generate_password_hash
import sys

app = create_app()

def reset_password(employee_id, new_password):
    with app.app_context():
        user = User.query.filter_by(employee_id=employee_id).first()
        if user:
            user.password = generate_password_hash(new_password)
            db.session.commit()
            print(f"Successfully reset password for {employee_id} to '{new_password}'")
        else:
            print(f"User {employee_id} not found!")

if __name__ == "__main__":
    if len(sys.argv) > 2:
        reset_password(sys.argv[1], sys.argv[2])
    else:
        # Default for this specific support request
        reset_password('MGR001', 'manager')
