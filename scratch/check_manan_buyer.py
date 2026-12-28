with open('pages/buyer-profile.html', encoding='utf-8') as f:
    txt = f.read()

import re
matches = re.findall(r'<div[^>]*class="[^"]*user-[^"]*"[^>]*>.*?</div>', txt)
print("User elements:", matches[:10])

idx = txt.find('Manan')
while idx != -1 and idx < 30000:
    print("Found 'Manan' at", idx, ":", txt[idx-40:idx+80].replace('\n', ' '))
    idx = txt.find('Manan', idx+1)
