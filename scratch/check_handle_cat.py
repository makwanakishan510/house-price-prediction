with open('pages/admin-categories.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('function handleCategorySubmit')
if idx != -1:
    print(txt[idx:idx+1500])
