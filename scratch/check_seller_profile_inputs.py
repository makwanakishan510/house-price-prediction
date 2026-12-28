with open('pages/seller-profile.html', encoding='utf-8') as f:
    txt = f.read()

import re
inputs = re.findall(r'<input[^>]*id="([^"]+)"[^>]*>', txt)
print("Input IDs in seller-profile.html:", inputs)
idx = txt.find('DOMContentLoaded')
print("DOMContentLoaded index:", idx)
if idx != -1:
    print(txt[idx-50:idx+400])
