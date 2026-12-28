with open('pages/seller-profile.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.rfind('</script>')
print(txt[idx-800:idx])
