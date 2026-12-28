with open('pages/seller-properties.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('function loadSellerProperties')
print(txt[idx-20:idx+200])
