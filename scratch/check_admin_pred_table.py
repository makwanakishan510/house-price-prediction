with open('pages/admin-predictions.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('tbody')
if idx != -1:
    print(txt[idx-50:idx+1500])
