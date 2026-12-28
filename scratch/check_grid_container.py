with open('pages/shortlist.html', encoding='utf-8') as f:
    lines = f.readlines()
for i in range(900, 930):
    if i < len(lines):
        print(f"{i}: {lines[i]}", end='')
