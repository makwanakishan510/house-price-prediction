with open('pages/admin-categories.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('function selectCategory')
print(txt[idx:idx+2500])
