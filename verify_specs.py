from app import create_app, db
from models import User, SpecNumber, AllowedUser
from flask_login import login_user

app = create_app()

with app.test_request_context():
    # 1. Setup Test User
    emp_id = "TEST001"
    
    # Ensure AllowedUser exists (required by our new join query)
    allowed = AllowedUser.query.filter_by(employee_id=emp_id).first()
    if not allowed:
        allowed = AllowedUser(employee_id=emp_id, name="Test Engineer")
        db.session.add(allowed)
        db.session.commit()
        
    user = User.query.filter_by(employee_id=emp_id).first()
    if not user:
        user = User(employee_id=emp_id, password="password", name="Test Engineer", role='user')
        db.session.add(user)
        db.session.commit()
    
    # Login the user for the session
    login_user(user)
    
    # 2. Test Generation
    client = app.test_client()
    
    # We need to log in via the client too
    with client.session_transaction() as sess:
        sess['_user_id'] = str(user.id)
        sess['_fresh'] = True
        
    response = client.post('/specification', data={
        'section': 'ELEC',
        'unit1': 'SMS1',
        'unit2': '',
        'year': '2026',
        'title': 'Test Specification Title Auto'
    }, follow_redirects=True)
    
    if b"Specification number generated" in response.data:
        print("SUCCESS: Specification generated.")
    else:
        print("FAILURE: Generation failed.")
        print(response.data)

    # 3. Test Search
    response = client.get('/specification?search_title=Test Specification Title Auto')
    
    content = response.data.decode('utf-8')
    
    if "Test Specification Title Auto" in content:
        print("SUCCESS: Title found in search results.")
    else:
        print("FAILURE: Title NOT found in search results.")
        
    if "Test Engineer" in content:
        print("SUCCESS: Creator Name found in table.")
    else:
        print("FAILURE: Creator Name NOT found (might be showing ID?).")

    # Cleanup (Optional, but good for repeatability)
    # spec = SpecNumber.query.filter_by(title='Test Specification Title Auto').first()
    # if spec:
    #     db.session.delete(spec)
    #     db.session.commit()
