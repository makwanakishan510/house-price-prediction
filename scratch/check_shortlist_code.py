with open('pages/shortlist.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('shortlist-grid')
if idx != -1:
    print('Found shortlist-grid at', idx)
    print(txt[idx-50:idx+600])

idx2 = txt.find('function removeFromShortlist')
if idx2 != -1:
    print('\nFound removeFromShortlist at', idx2)
    print(txt[idx2:idx2+600])
