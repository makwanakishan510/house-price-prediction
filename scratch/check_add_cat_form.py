with open('pages/admin-categories.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('addCategoryForm')
if idx != -1:
    print(txt[idx-50:idx+1500])
