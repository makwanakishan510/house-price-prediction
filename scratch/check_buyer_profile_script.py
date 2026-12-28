with open('pages/buyer-profile.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('document.addEventListener(\'DOMContentLoaded\'')
print(txt[idx:idx+1500])
