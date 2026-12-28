with open('backend/app/models/__init__.py', encoding='utf-8') as f:
    txt = f.read()

import re
matches = [l for l in txt.splitlines() if 'utcnow' in l]
print("utcnow occurrences:", matches)
