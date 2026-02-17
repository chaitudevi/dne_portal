from app import create_app, db
from sqlalchemy import text

app = create_app()

with app.app_context():
    try:
        # Check if column exists first to avoid error? Or just try adding it.
        # SQLite doesn't support IF NOT EXISTS in ADD COLUMN in older versions, but let's try.
        # Postgres supports it.
        # Using raw SQL for simplicity in this dev environment.
        
        # Determine database type
        db_uri = app.config['SQLALCHEMY_DATABASE_URI']
        print(f"Database URI: {db_uri}")
        
        if 'sqlite' in db_uri:
            print("Detected SQLite.")
            # SQLite doesn't strictly support IF NOT EXISTS in alter table add column universally same as PG
            # So we check pragma first or just try-catch
            try:
                with db.engine.connect() as conn:
                    conn.execute(text("ALTER TABLE spec_numbers ADD COLUMN title VARCHAR(255)"))
                    conn.commit()
                print("Added 'title' column to 'spec_numbers' (SQLite).")
            except Exception as e:
                if "duplicate column name" in str(e).lower():
                    print("Column 'title' already exists.")
                else:
                    print(f"Error adding column: {e}")
                    
        else: 
            # Postgres
            print("Detected PostgreSQL/Other.")
            try:
                with db.engine.connect() as conn:
                    conn.execute(text("ALTER TABLE spec_numbers ADD COLUMN IF NOT EXISTS title VARCHAR(255)"))
                    conn.commit()
                print("Added 'title' column to 'spec_numbers' (Postgres).")
            except Exception as e:
                print(f"Error adding column: {e}")

    except Exception as e:
        print(f"Migration failed: {e}")
