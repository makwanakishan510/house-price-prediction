with open('pages/buyer-reviews.html', encoding='utf-8') as f:
    txt = f.read()

idx = txt.find('<form onsubmit="handleReviewSubmit')
print(txt[idx:idx+2500])
