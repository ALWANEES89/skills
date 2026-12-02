import argparse, json, pathlib, shutil
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('html');p.add_argument('--out',default='qa');a=p.parse_args();out=pathlib.Path(a.out);out.mkdir(parents=True,exist_ok=True)
errors=[];report=[]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium') or None,args=['--no-sandbox'])
    for w,h in [(1920,1080),(1366,768),(390,844),(844,390)]:
        page=browser.new_page(viewport={'width':w,'height':h},reduced_motion='reduce');page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:errors.append('remote request '+r.url) if r.url.startswith(('http:','https:')) else None);page.set_content(pathlib.Path(a.html).read_text(encoding="utf-8"))
        total=page.locator('.slide').count()
        for i in range(total):
            slide=page.locator('.slide').nth(i);assert slide.is_visible();page.screenshot(path=str(out/f'{w}x{h}-{i+1}.png')); dims=slide.evaluate('(s)=>({scroll:s.scrollHeight,client:s.clientHeight,horizontal:s.scrollWidth>s.clientWidth+2})');assert not dims['horizontal'],dims
            report.append({'viewport':f'{w}x{h}','slide':i+1,'vertical_scroll':dims['scroll']>dims['client']+2})
            if i<total-1:page.locator('#next').click()
        page.locator('#overview').click();page.locator('#overviewList button').nth(2).click();page.locator('#range').fill('82');assert page.locator('#value').inner_text()=='82%';page.locator('#next').click();page.locator('[data-answer=correct]').click();assert 'صحيح' in page.locator('#result').inner_text();page.locator('#reset').click();assert 'اختر' in page.locator('#result').inner_text();page.locator('#notes').click();assert page.locator('#panel').is_visible();page.locator('#panel button').click();page.locator('#motion').click();assert page.locator('#motion').get_attribute('aria-pressed')=='true';page.close()
    browser.close()
assert not errors,errors
print(json.dumps({'smoke_test':'pass','screenshots':len(report),'layouts':report,'errors':errors},ensure_ascii=False,indent=2))
