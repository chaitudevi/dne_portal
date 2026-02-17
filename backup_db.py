import os
import shutil
import datetime

# Configuration
BACKUP_DIR = 'backups'
DB_PATH = os.path.join('instance', 'notsheet_v2.db')

def unique_backup_name():
    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"notsheet_v2_{timestamp}.db"

def backup_db():
    # Ensure backup directory exists
    if not os.path.exists(BACKUP_DIR):
        os.makedirs(BACKUP_DIR)
        print(f"Created backup directory: {BACKUP_DIR}")

    # Check if DB exists
    if not os.path.exists(DB_PATH):
        print(f"ERROR: Database file not found at {DB_PATH}")
        return False

    # Create backup
    backup_filename = unique_backup_name()
    backup_path = os.path.join(BACKUP_DIR, backup_filename)
    
    try:
        shutil.copy2(DB_PATH, backup_path)
        print(f"SUCCESS: Database backed up to {backup_path}")
        return True
    except Exception as e:
        print(f"ERROR: Backup failed: {e}")
        return False

if __name__ == "__main__":
    print(f"Starting backup process for {DB_PATH}...")
    backup_db()
