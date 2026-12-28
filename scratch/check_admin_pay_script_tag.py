with open('pages/admin-payments.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('<script>')
print(txt[idx:idx+1500])
