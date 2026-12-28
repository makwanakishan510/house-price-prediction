with open('pages/buyer-reviews.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.rfind('</body>')
print(txt[idx-400:idx])
