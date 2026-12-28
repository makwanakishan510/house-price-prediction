with open('pages/shortlist.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('function removeFromShortlist')
print(txt[idx:idx+600])
