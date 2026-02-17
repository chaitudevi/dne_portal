from app import create_app, db
from sqlalchemy import text

app = create_app()

with app.app_context():
    try:
        db_uri = app.config['SQLALCHEMY_DATABASE_URI']
        print(f"Database URI: {db_uri}")
        
        if 'sqlite' in db_uri:
            print("Detected SQLite.")
            try:
                with db.engine.connect() as conn:
                    conn.execute(text("ALTER TABLE drawing_numbers ADD COLUMN title VARCHAR(255)"))
                    conn.commit()
                print("Added 'title' column to 'drawing_numbers' (SQLite).")
            except Exception as e:
                if "duplicate column name" in str(e).lower():
                    print("Column 'title' already exists.")
                else:
                    print(f"Error adding column: {e}")
                    
        else: 
            print("Detected PostgreSQL/Other.")
            try:
                with db.engine.connect() as conn:
                    conn.execute(text("ALTER TABLE drawing_numbers ADD COLUMN IF NOT EXISTS title VARCHAR(255)"))
                    conn.commit()
                print("Added 'title' column to 'drawing_numbers' (Postgres).")
            except Exception as e:
                print(f"Error adding column: {e}")

    except Exception as e:
        print(f"Migration failed: {e}")
