with open('pages/admin-categories.html', encoding='utf-8') as f:
    txt = f.read()

import re
modals = re.findall(r'<div[^>]*modal[^>]*>[\s\S]*?</div>', txt, re.I)
print(f"Modals count: {len(modals)}")
forms = re.findall(r'<form[\s\S]*?</form>', txt, re.I)
print(f"Forms count: {len(forms)}")

inputs = re.findall(r'id=["\']([^"\']*(?:cat|name|desc|type|status)[^"\']*)["\']', txt, re.I)
print("Matching IDs:", set(inputs))
