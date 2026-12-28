with open('pages/buyer-reviews.html', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if 'reviews-list' in l or 'review-item' in l:
        print(f"Line {i}: {l}")
        for j in range(i, min(i+40, len(lines))):
            print(lines[j], end='')
        break
