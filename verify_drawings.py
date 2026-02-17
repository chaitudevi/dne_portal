from app import create_app, db
from models import User, DrawingNumber, AllowedUser
from flask_login import login_user

app = create_app()

with app.test_request_context():
    # 1. Setup Test User
    emp_id = "TEST002" # Different ID from specs verification
    
    # Ensure AllowedUser exists
    allowed = AllowedUser.query.filter_by(employee_id=emp_id).first()
    if not allowed:
        allowed = AllowedUser(employee_id=emp_id, name="Drawing Engineer")
        db.session.add(allowed)
        db.session.commit()
        
    user = User.query.filter_by(employee_id=emp_id).first()
    if not user:
        user = User(employee_id=emp_id, password="password", name="Drawing Engineer", role='user')
        db.session.add(user)
        db.session.commit()
    
    # Login the user
    login_user(user)
    
    # 2. Test Generation
    client = app.test_client()
    
    with client.session_transaction() as sess:
        sess['_user_id'] = str(user.id)
        sess['_fresh'] = True
        
    response = client.post('/drawing', data={
        'section': 'MECH',
        'unit': 'BF',
        'subunit': '',
        'year': '2026',
        'title': 'Test Drawing Title Auto'
    }, follow_redirects=True)
    
    if b"Drawing number generated" in response.data:
        print("SUCCESS: Drawing generated.")
    else:
        print("FAILURE: Generation failed.")
        print(response.data)

    # 3. Test Search
    response = client.get('/drawing?search_title=Test Drawing Title Auto')
    
    content = response.data.decode('utf-8')
    
    if "Test Drawing Title Auto" in content:
        print("SUCCESS: Title found in search results.")
    else:
        print("FAILURE: Title NOT found in search results.")
        
    if "Drawing Engineer" in content:
        print("SUCCESS: Creator Name found in table.")
    else:
        print("FAILURE: Creator Name NOT found.")
