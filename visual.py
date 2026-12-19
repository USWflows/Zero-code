# Run only against trusted applications in a disposable environment.
import argparse,json
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser(); p.add_argument('url'); p.add_argument('--output',default='screenshot.png'); a=p.parse_args()
with sync_playwright() as w:
 b=w.chromium.launch(); page=b.new_page(viewport={'width':1440,'height':900}); errors=[]; page.on('pageerror',lambda e:errors.append(str(e))); response=page.goto(a.url,wait_until='load'); page.screenshot(path=a.output,full_page=True); print(json.dumps({'http_status':response.status if response else None,'errors':errors,'title':page.title()})); b.close()
