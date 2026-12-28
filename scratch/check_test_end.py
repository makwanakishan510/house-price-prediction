with open('backend/tests/test_backend.py', encoding='utf-8') as f:
    txt = f.read()

idx = txt.rfind('def test_')
print(txt[idx:idx+400])
