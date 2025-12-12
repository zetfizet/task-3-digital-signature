# fix_timezone.py
import os
import re

def fix_file(filepath):
    """Fix timezone issues in a file"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Add timezone import if not present
    if 'from datetime import' in content and 'timezone' not in content:
        content = content.replace(
            'from datetime import datetime',
            'from datetime import datetime, timezone'
        )
    
    # Replace datetime.utcnow() with datetime.now(timezone.utc)
    content = content.replace(
        'datetime.utcnow()',
        'datetime.now(timezone.utc)'
    )
    
    # Fix not_valid_before to not_valid_before_utc
    content = content.replace(
        'certificate.not_valid_before,',
        'certificate.not_valid_before_utc,'
    )
    
    # Fix not_valid_after to not_valid_after_utc
    content = content.replace(
        'certificate.not_valid_after,',
        'certificate.not_valid_after_utc,'
    )
    content = content.replace(
        'certificate.not_valid_after',
        'certificate.not_valid_after_utc'
    )
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✓ Fixed: {filepath}")

# Fix all service files
files = [
    'services/certificate_management.py',
    'services/key_management.py',
    'services/organization_service.py',
    'services/pdf_signing.py',
]

for file in files:
    if os.path.exists(file):
        fix_file(file)

print("\n✓ All timezone issues fixed!")
print("Run: python main.py")