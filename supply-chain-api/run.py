"""
run.py — Application entry point
Project: Serverless Architecture for Supply Chain Scalability
PID: PRJN26-040

Usage:
    python run.py
"""

from app import create_app

app = create_app()

if __name__ == "__main__":
    print("=" * 55)
    print("  Supply Chain Scalability API  |  PID: PRJN26-040")
    print("  Running at: http://127.0.0.1:5000")
    print("  Dashboard:  http://127.0.0.1:5000/api/dashboard")
    print("=" * 55)
    app.run(debug=True, host="0.0.0.0", port=5000)
