with open('pages/shortlist.html', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'prop-card' in l and '<div' in l:
        print(f"Line {i}:")
        print(''.join(lines[i:i+45]))
        break
