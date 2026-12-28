with open('pages/admin-ml-model.html', encoding='utf-8') as f:
    txt = f.read()

import re
print("Has HP_API:", 'HP_API' in txt)
idx = txt.find('Random Forest')
print("Model reference at:", idx)
if idx != -1:
    print(txt[idx-50:idx+600])
