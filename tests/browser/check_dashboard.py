from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':900},accept_downloads=True)
    errors=[]; page.on('pageerror',lambda error:errors.append(str(error)))
    page.set_content((Path(__file__).resolve().parents[2]/'web/index.html').read_text())
    assert page.locator('.kpi strong').first.inner_text()=='136.65'
    page.select_option('#policy','periodic'); assert page.locator('.kpi strong').first.inner_text()=='205.05'
    page.select_option('#product','A'); assert page.locator('.kpi strong').first.inner_text()!='205.05'
    page.get_by_role('button',name='Inventory',exact=True).click(); assert page.locator('tbody tr').count()==14
    page.get_by_role('button',name='Purchasing',exact=True).click(); assert page.locator('tbody tr').count()==14
    page.get_by_role('button',name='Sensitivity',exact=True).click(); page.select_option('#budget','0.75'); assert '147.65' in page.locator('tbody').inner_text()
    page.get_by_role('button',name='Data quality',exact=True).click(); assert 'Not established' in page.locator('tbody').inner_text()
    with page.expect_download() as dl: page.locator('#export').click()
    assert len(Path(dl.value.path()).read_text().splitlines())==15
    page.locator('#file').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'}); page.wait_for_function("document.querySelector('#status').textContent.includes('Import rejected')")
    page.locator('#file').set_input_files(str(Path(__file__).resolve().parents[2]/'examples/benchmark-result.json')); page.wait_for_function("document.querySelector('#status').textContent.includes('artificial controlled example')")
    page.get_by_role('button',name='Overview',exact=True).click(); page.screenshot(path='/mnt/data/OptiSupply_F05_preview.png',full_page=True)
    page.set_viewport_size({'width':390,'height':844}); assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors
    browser.close()
print('12 browser checks passed (Chromium)')
