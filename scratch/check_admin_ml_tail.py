with open('pages/admin-ml-model.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.rfind('</script>')
print(txt[idx-300:idx+200])
