"""Keep original source identity private while emitting public web citations."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ROUTES = json.loads((ROOT / 'data/research-source-routes.json').read_text())['sources']
BY_URL = {row['source_url']: row['web_path'] for row in ROUTES}
def web_url(url):
    return BY_URL.get(url, url)
