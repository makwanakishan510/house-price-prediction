import re
from pathlib import Path

pages_to_check = [
    'shortlist.html',
    'buyer-reviews.html',
    'my-reviews.html',
    'admin-categories.html',
    'admin-ml-model.html',
    'admin-payments.html',
    'admin-predictions.html',
    'admin-reports.html',
    'buyer-purchases.html',
    'seller-transactions.html',
    'seller-reviews.html',
    'seller-properties.html',
    'seller-price-predictions.html',
    'seller-performance.html',
    'prediction.html',
    'prediction-history.html',
    'property-details.html',
    'profile.html'
]

for p in pages_to_check:
    path = Path("pages") / p
    if not path.exists():
        print(f"MISSING: {p}")
        continue
    txt = path.read_text(encoding="utf-8", errors="ignore")
    print(f"=== {p} ===")
    # Look for script tags or API calls
    script_blocks = re.findall(r'<script.*?>([\s\S]*?)</script>', txt, re.IGNORECASE)
    print(f"  Script tags count: {len(script_blocks)}")
    has_api = "api.js" in txt
    print(f"  Includes api.js: {has_api}")
    # Search for keywords
    keywords = ['HP_API', 'fetch(', 'localStorage', 'sessionStorage', 'render', 'load']
    found_kw = [kw for kw in keywords if kw in txt]
    print(f"  Keywords found: {found_kw}")
