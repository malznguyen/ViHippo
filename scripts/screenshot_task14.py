"""Capture the three cache-only demo questions at 1440x900 and DPR 2."""
import json
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

IDS = {'r0337': 'multihop', 'r0030': 'amended', 'b0032': 'refusal'}


def main():
    questions = {r['id']: r['question'] for r in (json.loads(line) for line in Path('data/viadmin_mhqa.jsonl').read_text(encoding='utf-8').splitlines()) if r['id'] in IDS}
    out = Path('docs/screenshots')
    with sync_playwright() as p:
        default_browser = Path(p.chromium.executable_path)
        installed = sorted((Path(os.environ['LOCALAPPDATA']) / 'ms-playwright').glob('chromium-*/chrome-win64/chrome.exe'))
        browser_path = default_browser if default_browser.is_file() else (installed[-1] if installed else None)
        browser = p.chromium.launch(headless=True, executable_path=str(browser_path) if browser_path else None)
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=2, reduced_motion='reduce')
        context.route('**/*', lambda route: route.continue_() if route.request.url.startswith('http://127.0.0.1:8765/') else route.abort())
        page = context.new_page()
        page.goto('http://127.0.0.1:8765/', wait_until='networkidle')
        page.locator('#question').evaluate('(element) => { element.spellcheck = false; }')
        dpr = page.evaluate('window.devicePixelRatio')
        if dpr != 2:
            raise RuntimeError(f'devicePixelRatio mismatch: {dpr}')
        for qid, name in IDS.items():
            page.locator('#question').fill(questions[qid])
            page.locator('#submit').click()
            page.locator('#submit:not([disabled])').wait_for()
            page.locator('#answer-section:not([hidden])').wait_for()
            page.locator('#tab-final').click()
            page.locator('#panel-final .ag-table__body .ag-table__row').first.wait_for()
            page.wait_for_timeout(450)
            page.screenshot(path=str(out / f'afterglow-{name}.png'), full_page=True)
            if qid == 'r0337':
                page.locator('#tab-seeds').click()
                page.locator('#panel-seeds .ag-table__body .ag-table__row').first.wait_for()
                page.wait_for_timeout(450)
                page.screenshot(path=str(out / 'afterglow-multihop-seeds.png'), full_page=True)
            if qid in {'r0337', 'r0030'}:
                page.locator('#tab-graph').click()
                page.locator('#panel-graph svg .graph-node').first.wait_for()
                page.wait_for_timeout(450)
                page.screenshot(path=str(out / f'afterglow-{name}-graph.png'), full_page=True)
        print(f'devicePixelRatio={dpr}; screenshots=6')
        browser.close()


if __name__ == '__main__':
    main()
