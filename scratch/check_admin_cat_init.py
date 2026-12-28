with open('pages/admin-categories.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.rfind('window.addEventListener')
print(txt[idx:idx+300])
