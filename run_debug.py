from app import create_app
import traceback

try:
    print("Initializing app...")
    app = create_app()
    print("App initialized successfully.")
except Exception as e:
    print("FAILED to initialize app:")
    traceback.print_exc()
    exit(1)

if __name__ == "__main__":
    print("Starting Flask server on http://127.0.0.1:5001")
    try:
        app.run(host='127.0.0.1', port=5001, debug=True)
    except Exception as e:
        print("Runtime error:")
        traceback.print_exc()
