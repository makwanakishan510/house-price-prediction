with open('pages/admin-categories.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.rfind('</script>')
print(txt[idx-1000:idx])
