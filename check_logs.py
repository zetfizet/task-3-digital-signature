# check_logs.py
import os

log_file = "logs/app.log"

if os.path.exists(log_file):
    with open(log_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        # Print last 50 lines
        print("="*60)
        print("LAST 50 LOG ENTRIES")
        print("="*60)
        for line in lines[-50:]:
            print(line.strip())
else:
    print("Log file not found!")