with open('pages/admin-ml-model.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('Model Evaluation')
print(txt[idx:idx+1500])
