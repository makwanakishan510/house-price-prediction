with open('pages/admin-predictions.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('<script>')
idx_end = txt.find('</script>')
print(txt[idx_end-800:idx_end+9])
