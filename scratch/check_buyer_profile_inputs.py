with open('pages/buyer-profile.html', encoding='utf-8') as f:
    txt = f.read()

import re
inputs = re.findall(r'<input[^>]*id="([^"]+)"[^>]*>', txt)
print("Input IDs in buyer-profile.html:", inputs)
idx = txt.find('id="buyerFullName"')
if idx != -1:
    print(txt[idx-50:idx+400])
