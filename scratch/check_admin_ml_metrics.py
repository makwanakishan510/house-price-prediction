with open('pages/admin-ml-model.html', encoding='utf-8') as f:
    txt = f.read()

import re
matches = re.findall(r'(\d+(?:\.\d+)?%)|R2|RMSE|v\d\.\d|Active|Model', txt, re.I)
print("Matches sample:", matches[:20])

idx = txt.find('Accuracy')
if idx != -1:
    print(txt[idx-50:idx+400])
