with open('pages/admin-predictions.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.rfind('</script>')
print(txt[idx-500:idx+200])
