import uvicorn
import os
import sys

# Configure UTF-8 stdout if needed
if sys.platform == "win64":
    sys.stdout.reconfigure(encoding="utf-8")

if __name__ == "__main__":
    print("=================================================================")
    print("  HOSTELIQ - SMART HOSTEL & MESS MANAGEMENT SYSTEM               ")
    print("=================================================================")
    print("  Server Address : http://localhost:8000")
    print("  Interactive API: http://localhost:8000/docs")
    print("=================================================================\n")
    
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=False)
