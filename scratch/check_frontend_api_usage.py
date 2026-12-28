import os
from pathlib import Path
import re

pages_dir = Path("pages")
html_files = list(pages_dir.glob("*.html")) + [Path("index.html")]

api_usage = {}
for html in html_files:
    content = html.read_text(encoding="utf-8", errors="ignore")
    has_api_js = "api.js" in content
    calls = re.findall(r'HP_API\.([a-zA-Z0-9_]+)', content)
    fetches = re.findall(r'fetch\([\'"`]([^\'"`]+)', content)
    localstorage = re.findall(r'localStorage\.(getItem|setItem|removeItem)\([\'"`]([^\'"`]+)', content)
    api_usage[html.name] = {
        'has_api_js': has_api_js,
        'hp_api_calls': set(calls),
        'fetches': set(fetches),
        'localstorage': set(f"{k}:{v}" for k, v in localstorage)
    }

for name, info in sorted(api_usage.items()):
    if info['hp_api_calls'] or info['fetches']:
        print(f"File: {name}")
        print(f"  HP_API calls: {info['hp_api_calls']}")
        if info['fetches']:
            print(f"  Direct fetches: {info['fetches']}")
        print()
