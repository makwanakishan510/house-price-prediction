with open('pages/buyer-reviews.html', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if '<div class="reviews-list"' in l or '<section class="reviews-list"' in l:
        print(f"HTML reviews list at line {i}: {l}")
        for j in range(i, min(i+40, len(lines))):
            print(lines[j], end='')
        break
