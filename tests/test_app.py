#!/usr/bin/env python3
"""Browser tests for Ultimate Calculator. Run before every push (GitHub runs them too, before deploying):

    pip install playwright && python3 -m playwright install chromium   # once
    python3 tests/test_app.py
    python3 tests/test_app.py --site build   # the deployed version instead: after `node tools/build.mjs` (GitHub does this)
    python3 tests/test_app.py --phones       # only the popular phone sizes (PHONES), after a layout change
    python3 tests/test_app.py --only desktop,limits   # only these test functions (add --times for how long each takes)

Serves public/ (or the --site folder) on a free port, checks the app in Chromium at desktop and phone sizes, in both languages and
themes, and exits with an error if anything fails. Add a check here when you add or fix a feature.
"""
import asyncio
import os
import functools
import http.server
import re
import shutil
import socketserver
import sys
import tempfile
import threading
import time
from pathlib import Path

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / 'public'
VERSION = re.search(r"const VERSION='([^']+)'", (PUBLIC / 'js/core.js').read_text()).group(1)
# What is tested: public/ as it is, or with --site DIR the site tools/build.mjs made (its scripts joined into js/app.js).
SITE = (ROOT / sys.argv[sys.argv.index('--site') + 1]).resolve() if '--site' in sys.argv else PUBLIC
SCRIPTS = re.findall(r'<script src="(js/[^"?]+)\?v=', (SITE / 'index.html').read_text())
LAST_SCRIPT = SCRIPTS[-1]  # js/main.js, or js/app.js in a built site
results = []
PARALLEL = 4  # test functions at the same time


def check(name, ok, detail=''):
    results.append(bool(ok))
    if not ok or '-v' in sys.argv:
        print(('PASS ' if ok else 'FAIL ') + name + (f'  | {detail}' if detail != '' else ''))
    if not ok and os.environ.get('GITHUB_ACTIONS'):
        # on GitHub a failed check is also an annotation on the run, readable without opening the log
        print('::error title=' + name.replace(':', ' ').replace(',', ' ')[:200] + '::' + str(detail).replace('\n', ' ')[:900])


def serve(directory=SITE):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    handler = functools.partial(Quiet, directory=str(directory))
    server = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler)  # threads: several pages load at once (phone_sizes)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{server.server_address[1]}/'


SEED = "if(!sessionStorage.getItem('seeded')){localStorage.clear();localStorage.setItem('uc-defaults','1');" \
       "localStorage.setItem('uc-lang','%s');localStorage.setItem('uc-theme','%s');sessionStorage.setItem('seeded','1')}"
R = "document.querySelector('#result').textContent"
# Currency: fixed rates instead of the live ones (Frankfurter, the ECB's daily rates)
RATES_JSON = '{"amount":1.0,"base":"EUR","date":"2026-10-09","rates":{"USD":1.1206,"GBP":0.84763,"JPY":177.34,"CHF":0.9313,"TRY":55.1033}}'
X = "document.querySelector('#expression').textContent"
# A tool's line above the result and, where it has the bar of parts (.split), the parts under it
TOOL_LINE = "[document.querySelector('#expression').textContent,...[...document.querySelectorAll('.split:not(.hidden) .split-key span')].filter(e=>e.offsetParent).map(e=>e.textContent)].join('|')"


async def new_page(browser, url, lang='en', theme='dark', phone=False, size=None):
    w, h = size or ((390, 844) if phone else (1280, 860))
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=phone, has_touch=phone)
    await ctx.add_init_script(SEED % (lang, theme))
    await ctx.route('https://api.frankfurter.dev/**', lambda r: r.fulfill(status=200, content_type='application/json', body=RATES_JSON,
                                                                          headers={'Access-Control-Allow-Origin': '*'}))
    page = await ctx.new_page()
    page.errors = []
    page.on('pageerror', lambda e: page.errors.append(str(e)))
    await page.goto(url)
    await page.wait_for_timeout(300)
    return page


def t(en, el, lang):
    return el if lang == 'el' else en


async def calc(page, keys):
    await page.keyboard.press('Escape')
    await page.keyboard.type(keys)
    await page.keyboard.press('Enter')
    await page.wait_for_timeout(20)
    return await page.evaluate(R)


async def desktop(browser, url, lang, theme):
    p = await new_page(browser, url, lang, theme)
    L = f'[{lang} {theme}] '
    check(L + 'footer shows v' + VERSION, ('v' + VERSION) in await p.inner_text('.app-footer'))

    # calculator basics
    for keys, want in [('0.1+0.2', '0,3'), ('1/3', '0,3333333333'), ('50+10%', '55'), ('50*10%', '5'), ('2*-3', '−6'),
                       ('(2+3)*4', '20'), ('1234.5*2', '2.469'), ('200-15%', '170')]:
        got = await calc(p, keys)
        check(L + f'{keys} = {want}', got == want, got)
    await calc(p, '2+3')
    await p.keyboard.press('Enter')
    check(L + '2+3== gives 8', await p.evaluate(R) == '8')
    # = with no calculation saves nothing: a number alone, = again with nothing to repeat, Enter held down
    hist = "historyItems().map(x=>x.expression)"
    await p.evaluate("store.set('uc-history','[]');clearAll()")
    for keys in ['455', '(455)', '-7']:
        await calc(p, keys)
        await p.keyboard.press('Enter')
    check(L + '= on a number alone saves no History', await p.evaluate(hist) == [] and await p.evaluate(R) == '−7', await p.evaluate(hist))
    await calc(p, '2*(3+4)')
    await p.keyboard.press('Enter')
    await calc(p, '5%')
    await p.keyboard.press('Enter')
    check(L + '= again with nothing to repeat saves it once', await p.evaluate(hist) == ['5%', '2×(3+4)'], await p.evaluate(hist))
    await p.evaluate("store.set('uc-history','[]');clearAll()")
    await p.keyboard.type('2+3')
    await p.evaluate("for(let i=0;i<8;i++)document.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',repeat:i>0,bubbles:true,cancelable:true}))")
    check(L + 'holding Enter calculates once', await p.evaluate(hist) == ['2+3'], await p.evaluate(hist))
    await calc(p, '1/3')
    await p.keyboard.type('*3')
    await p.keyboard.press('Enter')
    check(L + 'carry keeps full precision: 1/3 then ×3 = 1', await p.evaluate(R) == '1', await p.evaluate(X))

    # brackets
    await calc(p, '((((((55551))))))*((((')
    check(L + 'useless brackets removed', await p.evaluate(R) == '55.551' and '(' not in await p.evaluate(X))
    await calc(p, '2*(8+9)896')
    check(L + 'number after ) is multiplied', (await p.evaluate(X)).startswith('2×(8+9)×896'), await p.evaluate(X))
    await calc(p, '2-(-5)')
    check(L + '2−(−5) = 7', await p.evaluate(R) == '7')

    # C / AC
    state = "[expression+current, document.querySelector('#clearButton').textContent]"
    await p.keyboard.press('Escape')
    await p.keyboard.type('5+3')
    check(L + 'C shown while typing a number', (await p.evaluate(state))[1] == 'C')
    await p.click('#clearButton')
    check(L + 'C clears only the number and stays C while anything is typed', await p.evaluate(state) == ['5+', 'C'])
    await p.keyboard.type('3')
    await p.keyboard.press('F9')
    check(L + 'F9 changes the sign: 5+(−3)', await p.evaluate(R) == '5+(−3)', await p.evaluate(R))
    await p.keyboard.press('Shift+Minus')
    check(L + 'Shift + − changes it back: 5+3', await p.evaluate(R) == '5+3', await p.evaluate(R))
    await p.keyboard.down('-')
    await p.wait_for_timeout(650)
    await p.keyboard.up('-')
    check(L + 'holding − on the keyboard changes the sign: 5+(−3)', await p.evaluate(R) == '5+(−3)', await p.evaluate(R))
    await p.keyboard.down('-')
    await p.keyboard.down('2')
    await p.keyboard.up('-')
    await p.keyboard.up('2')
    check(L + 'a quick − then the next key types both in order: 5+(−3)−2', (await p.evaluate(R)).replace('-', '−') == '5+(−3)−2', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.click('#clearButton')
    await p.keyboard.type('7')
    check(L + 'a key pressed with the mouse does not keep the focus (no ring when typing after)',
          await p.evaluate("!document.activeElement.closest('.key')"), await p.evaluate("document.activeElement.className"))
    await p.keyboard.press('F9')
    await p.keyboard.press('Escape')
    labels = []
    for k in '5+5':
        await p.keyboard.type(k)
        labels.append(await p.evaluate("document.querySelector('#clearButton').textContent"))
    check(L + 'the key stays C while anything is typed (5, 5+, 5+5)', labels == ['C', 'C', 'C'], labels)
    await p.click('#clearButton')
    await p.click('#clearButton')
    check(L + 'a second C clears everything and shows AC', await p.evaluate(state) == ['', 'AC'], await p.evaluate(state))

    # brackets around what is typed: ( ) or ) with nothing open
    await p.keyboard.press('Escape')
    await p.keyboard.type('5+5')
    await p.click('#keypad [data-action="paren"]')
    check(L + '( ) after 5+5 puts it in brackets: (5+5)', await p.evaluate(R) == '(5+5)', await p.evaluate(R))
    await p.keyboard.type('*2')
    await p.keyboard.press('Enter')
    check(L + '(5+5)×2 = 20', await p.evaluate(R) == '20', await p.evaluate(X))
    await p.keyboard.press('Escape')
    await p.keyboard.type('5')
    await p.click('#keypad [data-action="paren"]')
    check(L + '( ) after a single number still opens one: 5×(', await p.evaluate(R) == '5×(', await p.evaluate(R))
    got = await calc(p, '2+3)*4')
    check(L + ') with nothing open puts the brackets around everything: (2+3)×4 = 20', got == '20' and await p.evaluate(X) == '(2+3)×4',
          [got, await p.evaluate(X)])

    # a faded ) at the end for every bracket still open (data-ghost), like the iPhone; = closes them
    ghost = "document.querySelector('#result').dataset.ghost||''"
    await p.keyboard.press('Escape')
    await p.keyboard.type('2*(3+(4')
    check(L + 'two brackets open: two faded ) at the end', await p.evaluate(ghost) == '))' and await p.evaluate(R) == '2×(3+(4',
          [await p.evaluate(R), await p.evaluate(ghost)])
    await p.keyboard.type(')')
    check(L + 'one closed: one faded ) left', await p.evaluate(ghost) == ')', await p.evaluate(ghost))
    await p.keyboard.press('Enter')
    check(L + '= closes them and the faded ) go', await p.evaluate(R) == '14' and await p.evaluate(ghost) == '', [await p.evaluate(R), await p.evaluate(ghost)])
    # a tap on the calculation above a result brings it back down to edit (like the iPhone); = works it out anew
    await p.keyboard.press('Escape')
    await p.keyboard.type('2+3*4=')
    await p.click('#expression')
    got = [await p.evaluate(R), await p.evaluate('justCalculated'), await p.evaluate("document.querySelector('#resultAlt')?.textContent||''")]
    check(L + 'a tap on the calculation above 14 brings back 2+3×4 to edit', got == ['2+3×4', False, '14'], got)
    await p.keyboard.type('+1=')
    check(L + '... and = then gives 15', await p.evaluate(R) == '15' and await p.evaluate(X) == '2+3×4+1', [await p.evaluate(R), await p.evaluate(X)])
    await p.keyboard.type('*2=')
    await p.click('#expression')
    check(L + 'a calculation that goes on from a result comes back as shown: 15×2', await p.evaluate(R) == '15×2', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.keyboard.type('5/0=')
    await p.click('#expression')
    got = [await p.evaluate(R), await p.evaluate('calcError')]
    check(L + 'a tap on the calculation above an error brings it back: 5÷0', got == ['5÷0', ''], got)
    # a tap in a long calculation that had to get smaller: it never shows at full size for a frame (it jumped at every tap)
    await p.keyboard.press('Escape')
    await p.keyboard.type('15+78*(144-34*16)+987654*321')
    await p.wait_for_timeout(150)
    await p.evaluate("(()=>{window.__fs=new Set();const loop=()=>{window.__fs.add(getComputedStyle(document.querySelector('#result')).fontSize);if(!window.__fsStop)requestAnimationFrame(loop)};requestAnimationFrame(loop)})()")
    box = await p.evaluate("(()=>{const b=document.querySelector('#result').getBoundingClientRect();return [b.left,b.top,b.width,b.height]})()")
    for f in (0.3, 0.55, 0.8):
        await p.mouse.click(box[0] + box[2] * f, box[1] + box[3] / 2)
        await p.wait_for_timeout(120)
    sizes = await p.evaluate("(()=>{window.__fsStop=true;return [...window.__fs]})()")
    px = [float(x[:-2]) for x in sizes]
    check(L + 'a tap in a long calculation keeps its size (no jump)', max(px) < min(px) * 1.03, sizes)  # the cursor may move it by a hair
    # the cursor: ← → move it, keys work where it is, = works out everything
    caret = "[document.querySelector('#result').textContent, !!document.querySelector('#result .caret')]"
    await p.keyboard.press('Escape')
    await p.keyboard.type('5+5*2')
    await p.keyboard.press('Home')
    check(L + 'Home puts the cursor at the start', await p.evaluate(caret) == ['5+5×2', True], await p.evaluate(caret))
    await p.keyboard.type('(')
    for _ in range(3):
        await p.keyboard.press('ArrowRight')
    await p.keyboard.type(')')
    check(L + 'a bracket added at the start and one in the middle: (5+5)×2', await p.evaluate(R) == '(5+5)×2', await p.evaluate(R))
    flash = "(()=>{const c=document.querySelector('#result .caret.flash');return !!c&&!c.nextSibling})()"
    await p.keyboard.press('End')
    check(L + 'End shows the cursor at the end for a moment', await p.evaluate(caret) == ['(5+5)×2', True] and await p.evaluate(flash),
          await p.evaluate(caret))
    await p.wait_for_timeout(1700)
    check(L + '... then hides it', await p.evaluate(caret) == ['(5+5)×2', False], await p.evaluate(caret))
    await p.keyboard.press('ArrowLeft')
    await p.keyboard.press('ArrowRight')
    check(L + '→ back to the end shows the cursor for a moment', await p.evaluate(flash), await p.evaluate(caret))
    await p.keyboard.type('+')
    check(L + 'a key hides that cursor at once', await p.evaluate(caret) == ['(5+5)×2+', False], await p.evaluate(caret))
    await p.keyboard.press('Backspace')
    await p.keyboard.press('ArrowLeft')
    await p.keyboard.press('Enter')
    check(L + 'with the cursor in the middle = works out everything: 20', await p.evaluate(R) == '20' and await p.evaluate(X) == '(5+5)×2'
          and not await p.evaluate("!!document.querySelector('#result .caret')"), [await p.evaluate(R), await p.evaluate(X)])
    await p.keyboard.press('Escape')
    await p.keyboard.type('5+3')
    await p.keyboard.press('ArrowLeft')
    await p.keyboard.press('ArrowLeft')
    await p.keyboard.type('*')
    check(L + 'an operator typed before another replaces it: 5×3', await p.evaluate(R) == '5×3', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.keyboard.type('(5+5)')
    await p.keyboard.press('Home')
    await p.keyboard.type('2')
    check(L + 'a number before a bracket is multiplied: 2×(5+5)', await p.evaluate(R) == '2×(5+5)', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.keyboard.type('1234+567')
    x = await p.evaluate("""(()=>{const el=document.querySelector('#result'),n=el.firstChild,i=el.textContent.indexOf('+'),r=document.createRange();
        r.setStart(n,i);r.setEnd(n,i+1);const b=r.getBoundingClientRect();return [b.left,b.top+b.height/2]})()""")
    await p.mouse.click(x[0] + 1, x[1])
    await p.keyboard.type('9')
    check(L + 'a tap puts the cursor there: 1.234|+567, then 9 → 12.349+567', await p.evaluate(R) == '12.349+567', await p.evaluate(R))
    x2 = await p.evaluate("(()=>{const b=document.querySelector('#result').getBoundingClientRect();return [b.right-2,b.top+b.height/2]})()")
    await p.mouse.click(x2[0], x2[1])
    check(L + 'a tap at the end moves the cursor there for a moment', await p.evaluate(caret) == ['12.349+567', True] and await p.evaluate(flash),
          await p.evaluate(caret))
    x = await p.evaluate("""(()=>{const el=document.querySelector('#result'),n=el.firstChild,i=el.textContent.indexOf('+'),r=document.createRange();
        r.setStart(n,i);r.setEnd(n,i+1);const b=r.getBoundingClientRect();return [b.left,b.top+b.height/2]})()""")
    await p.mouse.click(x[0] + 1, x[1])
    await p.keyboard.press('Backspace')
    await p.keyboard.press('Backspace')
    check(L + '⌫ deletes before the cursor: 123+567', await p.evaluate(R) == '123+567', await p.evaluate(R))
    await p.keyboard.press('Delete')
    check(L + 'C with the cursor in a number clears that number', await p.evaluate(R) == '+567', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.keyboard.type('1234567')
    for _ in range(3):
        await p.keyboard.press('ArrowLeft')
    await p.keyboard.type('0')
    check(L + 'a digit added in a number keeps the grouping: 12.340.567', await p.evaluate(R) == '12.340.567', await p.evaluate(R))
    await p.keyboard.press('Escape')

    # negative numbers: one made with ± (hold −, F9) shows in brackets, (−5); one typed with − first stays -5;
    # after an operator always in brackets, 5×(−3); finished results plain
    await p.keyboard.press('Escape')
    await p.keyboard.type('5')
    await p.keyboard.press('F9')
    check(L + '5 then ± shows (−5)', await p.evaluate(R) == '(−5)', await p.evaluate(R))
    await p.keyboard.type('*3')
    await p.keyboard.press('Enter')
    check(L + '(−5)×3 = -15, shown with brackets above', await p.evaluate(R) == '−15' and await p.evaluate(X) == '(−5)×3',
          [await p.evaluate(R), await p.evaluate(X)])
    await p.keyboard.type('+2')
    check(L + 'a computed negative result carries on plain: -15+2', await p.evaluate(R) == '−15+2', await p.evaluate(R))
    await p.keyboard.press('Enter')
    steps = await p.evaluate("howData.steps.map(s=>s.text||s).join(' | ')")
    check(L + 'explanation step: -15 + 2 = -13', '−15 + 2 = −13' in steps, steps)
    await p.keyboard.press('Escape')
    await p.keyboard.type('-5*-3')
    check(L + 'typed − first: -5×(−3)', await p.evaluate(R) == '−5×(−3)', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.keyboard.type('12*7=')
    await p.keyboard.press('F9')
    await p.keyboard.type('+2')
    check(L + 'a result turned negative with ± carries on in brackets: (−84)+2', await p.evaluate(R) == '(−84)+2', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.keyboard.type('(5')
    await p.keyboard.press('F9')
    await p.keyboard.type(')')
    check(L + '( 5 ± ) keeps the ± number together', await p.evaluate('[expression,current]') == ['', '−5'], await p.evaluate('[expression,current]'))
    # ± writes real brackets: a digit after them is multiplied, ± again takes them off, ⌫ takes them apart, a calculation fits inside
    await p.keyboard.press('Escape')
    await p.keyboard.type('15')
    await p.keyboard.press('F9')
    await p.keyboard.type('6')
    check(L + '15 ± 6 → (−15)×6', await p.evaluate(R) == '(−15)×6', await p.evaluate(R))
    await p.keyboard.press('Backspace')
    await p.keyboard.press('Backspace')
    await p.keyboard.press('Backspace')
    check(L + '⌫ takes the ± brackets apart: (−15', await p.evaluate(R) == '(−15', await p.evaluate(R))
    await p.keyboard.type('+5)')
    check(L + 'a calculation inside the ± brackets: (−15+5)', await p.evaluate(R) == '(−15+5)', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.keyboard.type('15')
    await p.keyboard.press('F9')
    await p.keyboard.press('F9')
    check(L + '± twice gives back 15', await p.evaluate('[expression,current]') == ['', '15'], await p.evaluate('[expression,current]'))
    await p.keyboard.press('Escape')
    await p.keyboard.type('25-')
    await p.keyboard.press('F9')
    check(L + '± after − opens a bracket: 25−(−', await p.evaluate(R) == '25−(−', await p.evaluate(R))
    await p.keyboard.type('98')
    await p.keyboard.press('Delete')
    check(L + 'C then leaves 25− (never 25--)', await p.evaluate(R) == '25−', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.click('#langButton')
    await p.click('#langButton')
    await p.keyboard.press('Delete')
    check(L + 'a top button pressed with the mouse keeps no focus ring', await p.evaluate("!document.activeElement.closest('button')"), await p.evaluate("document.activeElement.id"))

    # history
    await calc(p, '7*6')
    saved = await p.evaluate("historyItems()[0]")
    check(L + 'history saved', saved['expression'] in ('7×6', '7*6') and saved['result'] == '42', saved)

    # tabs, Units transfer
    await calc(p, '12')
    await p.keyboard.press('Alt+2')
    await p.wait_for_timeout(150)
    check(L + 'Alt+2 opens Units', await p.evaluate('mode') == 'units')
    check(L + 'number moved to Units', await p.evaluate('unitExpressions[unitSource]') == '12')
    await p.select_option('#unitCategory', 'length')
    await p.select_option('#unitFrom', 'm')
    await p.select_option('#unitTo', 'cm')
    await p.click('#unitValueFrom')
    await p.keyboard.type('(1+2)*4')
    await p.wait_for_timeout(50)
    check(L + 'Units converts an expression', await p.evaluate('unitValueTo.value') == '1.200', await p.evaluate('unitValueTo.value'))
    await p.keyboard.press('Delete')
    check(L + 'Units Delete = C', await p.evaluate('unitExpressions.from') == '(1+2)*')
    await p.keyboard.press('Escape')
    await p.keyboard.type('5')
    await p.keyboard.press('F9')
    check(L + 'Units: 5 then ± shows (−5)', await p.evaluate('unitValueFrom.value') == '(−5)', await p.evaluate('unitValueFrom.value'))
    await p.keyboard.press('Escape')
    await p.keyboard.type('-5')
    check(L + 'Units: typed − first stays -5', await p.evaluate('unitValueFrom.value') == '−5', await p.evaluate('unitValueFrom.value'))

    # tools
    await p.evaluate("switchMode('vat')")
    await p.click('.tool-key[data-action="clear-all"]')
    await p.keyboard.type('1234,56')
    await p.wait_for_timeout(50)
    check(L + 'VAT added (24%)', await p.evaluate(R) == '1.530,85 €', await p.evaluate(R))
    await p.evaluate("switchMode('fuel')")
    await p.click('.tool-key[data-action="clear-all"]')
    await p.click('#fuelD')
    for v in ['250', '7,2', '1,85']:
        await p.keyboard.type(v)
        await p.keyboard.press('Tab')
    await p.wait_for_timeout(50)
    check(L + 'fuel cost', await p.evaluate(R) == '33,30 €', await p.evaluate(R))
    # a tool field edits like a text box: Backspace deletes the selection or the character before the cursor
    await p.evaluate("switchMode('vat')")
    await p.click('.tool-key[data-action="clear-all"]')
    await p.click('#amount')
    await p.keyboard.type('123456')
    check(L + 'tool field: thousands dots as you type', await p.evaluate('amount.value') == '123.456', await p.evaluate('amount.value'))
    await p.evaluate("amount.setSelectionRange(1,3)")
    await p.keyboard.press('Backspace')
    check(L + 'tool field: Backspace deletes the selection', await p.evaluate('amount.value') == '1.456', await p.evaluate('amount.value'))
    await p.evaluate("amount.setSelectionRange(2,2)")
    await p.keyboard.press('Backspace')
    check(L + 'tool field: Backspace right after a thousands dot deletes the digit before it', await p.evaluate('amount.value') == '456', await p.evaluate('amount.value'))
    await p.keyboard.type('1')
    check(L + 'tool field: typing keeps the cursor in place around new dots', await p.evaluate('[amount.value,amount.selectionStart]') == ['1.456', 1], await p.evaluate('[amount.value,amount.selectionStart]'))
    await p.evaluate("amount.setSelectionRange(3,3)")
    await p.keyboard.press('Backspace')
    check(L + 'tool field: Backspace deletes before the cursor', await p.evaluate('amount.value') == '156', await p.evaluate('amount.value'))
    await p.keyboard.type('7,')
    check(L + 'tool field: typing goes in at the cursor', await p.evaluate('amount.value') == '17,56', await p.evaluate('amount.value'))
    await p.evaluate("amount.setSelectionRange(2,3)")
    await p.keyboard.type(',')
    check(L + 'tool field: a comma can replace the selected comma', await p.evaluate('amount.value') == '17,56', await p.evaluate('amount.value'))
    await p.keyboard.press('-')
    check(L + 'tool field: − changes the sign', await p.evaluate('amount.value') == '-17,56', await p.evaluate('amount.value'))
    await p.evaluate("amount.select()")
    await p.keyboard.press('Backspace')
    check(L + 'tool field: select all and Backspace empties it', await p.evaluate('amount.value') == '' and await p.evaluate(R) == '0', [await p.evaluate('amount.value'), await p.evaluate(R)])
    await p.keyboard.type('1234,56')
    # VAT switch still slides between add and remove
    await p.evaluate("switchMode('vat')")
    await p.click('[data-choice="remove"]')
    check(L + 'VAT switch: remove', await p.evaluate('vatAction') == 'remove' and await p.evaluate(R) == '995,61 €', await p.evaluate(R))
    await p.click('[data-choice="add"]')
    # Percent: % of a number (the first kind), discount, % change, tip
    await p.evaluate("switchMode('pct');setToolKind('pct','of')")
    await p.click('.tool-key[data-action="clear-all"]')
    await p.click('#pctOfRate')
    await p.keyboard.type('12')
    await p.keyboard.press('Tab')
    await p.keyboard.type('540')
    got = await p.evaluate("[toolResult.main,toolResult.detail,toolResult.how.steps.map(s=>s.text.split(' = ').pop()).join('|')]")
    check(L + 'Percent: 12% of 540 is 64,8 (plus/minus 12%, and 540 is 12% of 4.500)',
          got == ['64,8', '+12% = 604,8 · −12% = 475,2', '64,8|604,8|475,2|4.500'], got)
    await p.evaluate("setToolKind('pct','discount')")
    await p.click('.tool-key[data-action="clear-all"]')
    await p.keyboard.type('80')
    await p.keyboard.press('Tab')
    await p.keyboard.type('25')
    check(L + 'Percent: 25% off 80', [await p.evaluate(R), await p.evaluate(TOOL_LINE)] == ['60,00 €', t('Final price|You pay 60,00 €|You save 20,00 €', 'Τελική τιμή|Πληρώνεις 60,00 €|Κερδίζεις 20,00 €', lang)],
          [await p.evaluate(R), await p.evaluate(X)])
    box = await p.locator('.seg-toggle').bounding_box()
    await p.mouse.move(box['x'] + 40, box['y'] + box['height'] / 2)
    await p.mouse.down()
    await p.mouse.move(box['x'] + 120, box['y'] + box['height'] / 2, steps=8)
    await p.wait_for_timeout(150)
    await p.mouse.up()
    check(L + 'Percent: dragging the switch picks Change', await p.evaluate('toolKind.pct') == 'change' and await p.locator('#pctFrom').count() == 1)
    await p.click('#pctFrom')
    await p.keyboard.type('80')
    await p.keyboard.press('Tab')
    await p.keyboard.type('100')
    check(L + 'Percent: 80 to 100 is +25%', await p.evaluate(R) == '+25%', await p.evaluate(R))
    await p.keyboard.press('Control+a')
    await p.keyboard.type('60')
    check(L + 'Percent: 80 to 60 is -25%', await p.evaluate(R) == '-25%', await p.evaluate(R))
    await p.click('[data-choice="tip"]')
    st = await p.evaluate("[tipBill.value,tipRate.value,tipPeople.value,tipRate.placeholder,tipPeople.placeholder]")
    check(L + 'Tip: nothing filled in, only grey hints', st[:3] == ['', '', ''] and st[3] and st[4] == '1', st)
    await p.click('#tipBill')
    await p.keyboard.type('100')
    check(L + 'Tip: no result before a tip % is typed', await p.evaluate(R) in ('', '0', '0,00 €'), await p.evaluate(R))
    await p.click('#tipRate')
    await p.keyboard.type('10')
    check(L + 'Tip: 10% on 100, People empty = one person', await p.evaluate(R) == '110,00 €', await p.evaluate(R))
    await p.click('#tipPeople')
    await p.keyboard.press('Backspace')
    await p.keyboard.type('3,5')
    check(L + 'Tip: people take whole numbers only', await p.evaluate('tipPeople.value') == '35', await p.evaluate('tipPeople.value'))
    await p.keyboard.press('Backspace')
    check(L + 'Tip: split 3 ways rounds up to the cent', await p.evaluate(R) == '36,67 €', await p.evaluate(R))
    await p.click('.tool-key[data-action="clear-all"]')
    st = await p.evaluate("[tipBill.value,tipRate.value,tipPeople.value,toolState.pct.inputs.pctFrom??'']")
    check(L + 'Percent: AC and changing kind start over (nothing filled back in)', st == ['', '', '', ''], st)
    await p.evaluate("setToolKind('pct','discount')")
    # Interest: loan payment and savings
    await p.evaluate("switchMode('loan');setToolKind('loan','loan')")
    await p.click('#loanAmount')
    for v in ['10000', '4', '5']:
        await p.keyboard.type(v)
        await p.keyboard.press('Tab')
    st = [await p.evaluate(R), await p.evaluate(TOOL_LINE)]
    check(L + 'Interest: 10.000 at 4% for 5 years', st == ['184,17 €', t('Monthly payment|Loan 10.000,00 €|Interest 1.050,20 €', 'Μηνιαία δόση|Δάνειο 10.000,00 €|Τόκοι 1.050,20 €', lang)], st)
    await p.evaluate("loanRate.value='0';loanRate.dispatchEvent(new Event('input',{bubbles:true}))")
    check(L + 'Interest: a 0% loan', await p.evaluate(R) == '166,67 €', await p.evaluate(R))
    await p.click('[data-choice="payoff"]')
    await p.click('#payAmount')
    for v in ['10000', '4', '300']:
        await p.keyboard.type(v)
        await p.keyboard.press('Tab')
    st = [await p.evaluate(R), await p.evaluate(TOOL_LINE)]
    check(L + 'Interest: 10.000 at 4% paying 300 a month', st == [t('3 years', '3 χρόνια', lang), t('36 payments|Loan 10.000,00 €|Interest 618,25 €', '36 δόσεις|Δάνειο 10.000,00 €|Τόκοι 618,25 €', lang)], st)
    await p.evaluate("payMonthly.value='30';payMonthly.dispatchEvent(new Event('input',{bubbles:true}))")
    check(L + 'Interest: a payment below the interest says so', await p.evaluate(R) == '—' and '33,33' in await p.evaluate(X), [await p.evaluate(R), await p.evaluate(X)])
    await p.evaluate("setToolKind('loan','loan');loanAmount.value='10000';loanAmount.dispatchEvent(new Event('input',{bubbles:true}))")
    await p.click('[data-choice="savings"]')
    check(L + 'Interest: changing kind clears the loan', await p.evaluate("toolState.loan.inputs.loanAmount??''") == '' and await p.locator('#saveStart').count() == 1)
    await p.click('#saveMonthly')
    for v in ['100', '3', '10']:
        await p.keyboard.type(v)
        await p.keyboard.press('Tab')
    st = [await p.evaluate(R), await p.evaluate(TOOL_LINE)]
    check(L + 'Interest: 100 a month at 3% for 10 years', st == ['13.974,14 €', t('Total|Deposits 12.000,00 €|Interest 1.974,14 €', 'Τελικό ποσό|Καταθέσεις 12.000,00 €|Τόκοι 1.974,14 €', lang)], st)
    await p.evaluate('chartButton.click()')  # hidden beside the side panels; the phone tests press it
    await p.wait_for_timeout(200)
    check(L + 'Interest: the chart opens', await p.evaluate("!howModal.classList.contains('hidden')&&toolChart.width>0"))
    await p.keyboard.press('Escape')
    # Dates: date pickers; between (with working days, Greek holidays) and add days, all days or working days only
    check(L + 'Dates: Orthodox Easter 2025-2027', await p.evaluate("[2025,2026,2027].map(y=>dateText(orthodoxEaster(y))).join()") == '20/04/2025,12/04/2026,02/05/2027')
    pick = "(v)=>{for(const[k,x] of Object.entries(v)){const i=document.getElementById(k);i.value=x;i.dispatchEvent(new Event('input',{bubbles:true}))}}"
    await p.evaluate("switchMode('dates');setToolKind('dates','between');setDateCount('all')")
    check(L + 'Dates: starts from today, with details instead of keys', await p.evaluate("dateFrom.value===isoDate(todayNumber())&&keypad.classList.contains('date-details')&&!keypad.querySelector('button')"))
    await p.evaluate(pick, {'dateFrom': '2026-01-01', 'dateTo': '2026-12-31'})
    st = [await p.evaluate(R), await p.evaluate(X), await p.evaluate("keypad.textContent.includes('251')")]
    check(L + 'Dates: 2026 has 364 days between and 251 working days', st == [t('364 days', '364 ημέρες', lang), t('Working days: 251', 'Εργάσιμες: 251', lang), True], st)
    await p.click('#dateBar button')
    st = [await p.evaluate(R), await p.evaluate(X)]
    check(L + 'Dates: working days only', st == [t('251 working days', '251 εργάσιμες', lang), t('364 days in all', '364 ημέρες συνολικά', lang)], st)
    await p.evaluate(pick, {'dateTo': '2025-12-31'})
    check(L + 'Dates: dates the other way round', await p.evaluate(R) == t('1 working day', '1 εργάσιμη', lang), await p.evaluate(R))
    # on a computer: the app's own calendar
    await p.click('#dateTo')
    await p.click('.cal-nav[data-cal="next"]')
    await p.click('.cal-title')
    await p.click('.cal-title')
    await p.click('.cal-cell[data-year="2027"]')
    await p.click('.cal-cell[data-month="3"]')
    await p.click('.cal-day:not(.other)[data-day] >> text="25"')
    st = [await p.evaluate('dateTo.value'), await p.evaluate("!!document.getElementById('calPop')"), await p.evaluate("dateTo.textContent.includes('25/03/2027')")]
    check(L + 'Dates: picking 25/03/2027 in the calendar', st == ['2027-03-25', False, True], st)
    await p.click('#dateTo')
    await p.keyboard.press('ArrowRight')
    await p.keyboard.press('Enter')
    check(L + 'Dates: the calendar works with the keyboard', await p.evaluate('dateTo.value') == '2027-03-26', await p.evaluate('dateTo.value'))
    await p.click('[data-choice="add"]')
    check(L + 'Dates: Add days has the keypad, with ±', await p.evaluate("!!keypad.querySelector('.tool-key[data-value=\",\"]')&&keypad.querySelector('.tool-key[data-value=\",\"]').textContent==='±'"))
    await p.evaluate(pick, {'dateStart': '2026-10-23'})
    await p.click('.tool-key[data-value="5"]')
    st = [await p.evaluate(R), await p.evaluate(X)]
    check(L + 'Dates: 5 working days after Fri 23/10/2026 skip 28 October', st == ['02/11/2026', t('Monday · 10 days in all', 'Δευτέρα · 10 ημέρες συνολικά', lang)], st)
    await p.click('#dateBar button')
    await p.click('.tool-key[data-value=","]')
    st = [await p.evaluate('dateDays.value'), await p.evaluate(R), await p.evaluate(X)]
    check(L + 'Dates: ± goes back', st == ['-5', '18/10/2026', t('Sunday', 'Κυριακή', lang)], st)
    # Subnet: address + prefix or mask, a / jumps to the prefix; hosts -> prefix
    await p.evaluate("switchMode('net');setToolKind('net','subnet')")
    await p.click('#netIp')
    await p.keyboard.type('192.168.1.130')
    await p.keyboard.press('/')
    await p.keyboard.type('255.255.255.192')
    st = [await p.evaluate(R), await p.evaluate(X), await p.evaluate("netDetails.textContent.includes('192.168.1.191')")]
    check(L + 'Subnet: 192.168.1.130 with 255.255.255.192', st == ['192.168.1.128/26', t('62 hosts · Private · Class C', '62 συσκευές · Ιδιωτική · Κλάση C', lang), True], st)
    await p.evaluate("netPrefix.value='31';netPrefix.dispatchEvent(new Event('input',{bubbles:true}))")
    check(L + 'Subnet: /31 has 2 addresses', (await p.evaluate(X)).startswith('2 '), await p.evaluate(X))
    clear_ip = "netIp.value='';toolState.net.inputs.netIp='';setActiveToolInput(netIp)"
    await p.evaluate(clear_ip)
    await p.click('#netIp')
    await p.keyboard.type('1921681105')
    check(L + 'Subnet: dots come by themselves after three digits', await p.evaluate('netIp.value') == '192.168.110.5', await p.evaluate('netIp.value'))
    await p.evaluate(clear_ip)
    await p.keyboard.type('10.300')
    check(L + 'Subnet: a digit that would pass 255 starts the next part', await p.evaluate('netIp.value') == '10.30.0', await p.evaluate('netIp.value'))
    await p.evaluate(clear_ip)
    await p.keyboard.type('192.168.1.1')
    check(L + 'Subnet: typing the dots too still works', await p.evaluate('netIp.value') == '192.168.1.1', await p.evaluate('netIp.value'))
    await p.keyboard.type('234.')
    check(L + 'Subnet: no fifth part', await p.evaluate('netIp.value') == '192.168.1.123', await p.evaluate('netIp.value'))
    await p.evaluate(clear_ip)
    for k in ['1', '0', ',', '0', '0', '1']:
        await p.click(f'.tool-key[data-value="{k}"]')
    check(L + 'Subnet: the keypad , key types the dot', await p.evaluate('netIp.value') == '10.0.0.1', await p.evaluate('netIp.value'))
    await p.click('[data-choice="hosts"]')
    await p.click('#netHosts')
    await p.keyboard.type('50')
    st = [await p.evaluate(R), await p.evaluate(X)]
    check(L + 'Subnet: 50 hosts need a /26', st == ['/26', t('255.255.255.192 · 62 hosts', '255.255.255.192 · 62 συσκευές', lang)], st)
    await p.evaluate("setToolKind('net','subnet')")
    # Currency: the calculator's number comes along; ECB rates (stubbed above)
    await p.evaluate("switchMode('calc')")
    await calc(p, '100')
    await p.evaluate("switchMode('currency')")
    await p.wait_for_function("!rateInfo.classList.contains('loading')")
    st = await p.evaluate("[currentTab(),unitValueFrom.value,unitValueTo.value,unitFrom.value,unitTo.value,rateInfo.textContent.includes('09/10/2026'),document.querySelector('.mode-tab.active').dataset.mode]")
    check(L + 'Currency: 100 EUR is 112,06 USD', st == ['currency', '100,00', '112,06', 'EUR', 'USD', True, 'currency'], st)
    await p.evaluate("unitTo.value='JPY';unitTo.dispatchEvent(new Event('change'))")
    check(L + 'Currency: to JPY', await p.evaluate('unitValueTo.value') == '17.734,00', await p.evaluate('unitValueTo.value'))
    await p.click('#unitSwap')
    await p.click('#unitValueFrom')
    await p.keyboard.type('1')
    check(L + 'Currency: 1 JPY in EUR shows enough decimals', await p.evaluate('[unitValueFrom.value,unitValueTo.value]') == ['1', '0,005639'], await p.evaluate('[unitValueFrom.value,unitValueTo.value]'))
    await p.evaluate("switchMode('units')")
    st = await p.evaluate("[[...unitCategory.options].some(o=>o.value==='currency'),document.querySelector('.mode-tab.active').dataset.mode,!document.getElementById('rateInfo')]")
    check(L + 'Currency: Units keeps its own categories', st == [False, 'units', True], st)
    # changing mode clears the mode you leave (only Calculator -> Units carries the number)
    await p.evaluate("switchMode('vat')")
    await p.click('.tool-key[data-action="clear-all"]')
    await p.keyboard.type('50')
    await p.evaluate("switchMode('fuel');switchMode('vat')")
    st = await p.evaluate("[amount.value,vatRate.value,document.querySelector('#result').textContent]")
    # the strip's scrolling, with every mode pinned so they don't all fit
    await p.evaluate("pinnedModes=MODE_LABELS.slice();document.querySelector('.app-shell').style.width='330px';renderModeTabs()")
    await p.wait_for_timeout(100)
    bar = await p.evaluate("(()=>{const n=modeTabs,t=n.querySelector('.mode-tabs-track');t.scrollLeft=9999;t.dispatchEvent(new Event('scroll'));return [n.classList.contains('show-bar'),n.classList.contains('at-end'),!!n.querySelector('.tabs-scrollbar span').style.width]})()")
    check(L + 'tabs: the scroll bar shows while they move', bar == [True, True, True], bar)
    await p.evaluate("modeTabs.querySelector('.mode-tabs-track').scrollLeft=0")
    await p.hover('#modeTabs .mode-tab')
    tb = await p.locator('.tabs-scrollbar span').bounding_box()
    await p.mouse.move(tb['x'] + 4, tb['y'] + 1)
    await p.mouse.down()
    await p.mouse.move(tb['x'] + 600, tb['y'] + 1, steps=6)
    await p.mouse.up()
    dragged = await p.evaluate("(()=>{const t=modeTabs.querySelector('.mode-tabs-track');return t.scrollLeft>=t.scrollWidth-t.clientWidth-1})()")
    check(L + 'tabs: the bar can be dragged with the mouse', dragged)
    g = await p.evaluate("(()=>{const b=modeTabs.querySelector('.tabs-scrollbar').getBoundingClientRect(),t=modeTabs.getBoundingClientRect();return [Math.round(b.left-t.left),Math.round(b.right-t.right)]})()")
    check(L + 'tabs: the bar spans the whole tab strip', g == [0, 0], g)
    await p.evaluate("modeTabs.querySelector('.mode-tabs-track').scrollLeft=0")
    tab = await p.locator('.mode-tab[data-mode="graph"]').bounding_box()
    await p.mouse.move(tab['x'] + 20, tab['y'] + 10)
    await p.mouse.down()
    await p.mouse.move(tab['x'] - 150, tab['y'] + 10, steps=6)
    await p.mouse.up()
    moved = [await p.evaluate("modeTabs.querySelector('.mode-tabs-track').scrollLeft>100"), await p.evaluate('mode')]
    check(L + 'tabs: dragging the tabs with the mouse scrolls them without switching', moved == [True, 'vat'], moved)
    pulled = await p.evaluate("(()=>{const t=modeTabs.querySelector('.mode-tabs-track');t.scrollLeft=0;syncTabEdges();const s=modeTabs.querySelector('.tabs-scrollbar span'),w=s.getBoundingClientRect().width;tabsPull=30;syncTabEdges();const r=[s.getBoundingClientRect().width<w-20,Math.round(s.getBoundingClientRect().left-modeTabs.querySelector('.tabs-scrollbar').getBoundingClientRect().left)];tabsPull=0;syncTabEdges();return r})()")
    check(L + 'tabs: pulled past the start, the thumb shrinks against it', pulled == [True, 0], pulled)
    await p.evaluate("pinnedModes=readPins();document.querySelector('.app-shell').style.width='';renderModeTabs()")
    check(L + 'mode change: VAT starts empty again', st == ['', '24', '0'], st)
    await p.evaluate("switchMode('calc')")
    await calc(p, '5+3')
    await p.evaluate("switchMode('vat');switchMode('calc')")
    check(L + 'mode change: Calculator starts at 0 again', [await p.evaluate(R), await p.evaluate(X)] == ['0', ''], [await p.evaluate(R), await p.evaluate(X)])
    await p.keyboard.type('12')
    await p.evaluate("switchMode('units')")
    moved = await p.evaluate("unitExpressions[unitSource]")
    await p.evaluate("switchMode('calc');switchMode('units')")
    check(L + 'mode change: Calculator -> Units carries the number, leaving Units clears it',
          moved == '12' and await p.evaluate("unitExpressions[unitSource]") == '0', [moved, await p.evaluate("unitExpressions")])
    await p.evaluate("switchMode('vat')")
    await p.keyboard.type('77')
    await p.reload()
    await p.wait_for_timeout(300)
    await p.evaluate("switchMode('vat')")
    check(L + 'typed values are not kept after a reload', await p.evaluate('amount.value') == '', await p.evaluate('amount.value'))
    await p.evaluate("switchMode('graph')")
    await p.wait_for_timeout(150)
    check(L + 'graph has a canvas', await p.evaluate('graphCanvas.clientHeight > 100'))
    # typing a formula: keypad, and keyboards with other layouts (Greek letters, a "dead" ^ key that waits for a letter)
    await p.evaluate("graphKey('clear')")
    for k in ['x', '^', 'e']:
        await p.click(f'.key[data-g="{k}"]')
    check(L + 'graph keypad: x^e', await p.evaluate('graph.fns[graph.active]') == 'x^e')
    got = await p.evaluate("(()=>{graphKey('clear');graphKey('sin(');graphKey('x');graphKey('+');graphKey('√(');graphKey('x');const a=document.querySelector('.graph-fn.active .graph-fn-ghost')?.textContent;graphKey('paren');const b=document.querySelector('.graph-fn.active .graph-fn-ghost')?.textContent;graphKey('paren');const c=document.querySelector('.graph-fn.active .graph-fn-ghost');graphKey('clear');return [a,b,!!c]})()")
    check(L + 'graph: a faded ) for each bracket still open', got == ['))', ')', False], got)
    send = "([k,c,sh])=>window.dispatchEvent(new KeyboardEvent('keydown',{key:k,code:c,shiftKey:!!sh,bubbles:true,cancelable:true}))"
    for layout, keys in [('US', [('x', 'KeyX', 0), ('^', 'Digit6', 1), ('e', 'KeyE', 0)]),
                         ('Greek', [('χ', 'KeyX', 0), ('^', 'Digit6', 1), ('ε', 'KeyE', 0)]),
                         ('dead ^', [('x', 'KeyX', 0), ('Dead', 'Digit6', 1), ('ê', 'KeyE', 0)])]:
        await p.evaluate("graphKey('clear')")
        for key in keys:
            await p.evaluate(send, list(key))
        got = await p.evaluate("[graph.fns[graph.active], document.querySelector('.graph-fn.active').classList.contains('invalid')]")
        check(L + f'graph keyboard ({layout} layout): x^e', got == ['x^e', False], got)
    await p.evaluate("graphKey('clear')")

    # language switch in place, tips
    other = 'en' if lang == 'el' else 'el'
    await p.evaluate(f"switchMode('calc');setLanguage('{other}')")
    await p.wait_for_timeout(400)
    names = 'Δημιουργός: Λεωνίδας Κάμπαξης' if other == 'el' else 'Created by Leonidas Kampaxis'
    check(L + 'language switches in place', names in await p.inner_text('#createdBy') and await p.evaluate('lang') == other)
    await p.keyboard.press('?')
    await p.wait_for_timeout(150)
    check(L + 'tips open with ?', not await p.evaluate("howModal.classList.contains('hidden')"))
    await p.keyboard.press('Escape')

    # themes: the menu from the theme button; Black is kept after a reload
    T = 'document.documentElement.dataset.theme'
    check(L + f'theme on start is {theme}', await p.evaluate(T) == theme)
    await p.click('#themeButton')
    check(L + 'theme menu lists every theme', await p.locator('#themeMenu .theme-option').count() == await p.evaluate('THEMES.length'))
    for name in await p.evaluate("[...LIGHT_PRESETS,...DARK_PRESETS]"):
        await p.click(f'[data-theme-pick="{name}"]')
        await p.wait_for_timeout(650)
        got = await p.evaluate("[document.documentElement.dataset.theme, getComputedStyle(document.body).backgroundColor, getComputedStyle(document.documentElement).getPropertyValue('--bg').trim()]")
        check(L + f'theme {name} applies', got[0] == name and got[2] != '', got)
        await p.click('#themeButton')
    await p.click('[data-theme-pick="black"]')
    await p.wait_for_timeout(700)
    await p.reload()
    await p.wait_for_timeout(300)
    check(L + 'Black theme kept after reload', await p.evaluate(T) == 'black'
          and await p.evaluate('getComputedStyle(document.body).backgroundColor') == 'rgb(0, 0, 0)')
    await p.click('#themeButton')
    await p.click(f'[data-theme-pick="{theme}"]')
    await p.wait_for_timeout(700)
    check(L + 'back to the first theme', await p.evaluate(T) == theme and not await p.evaluate('themeMenuOpen()'))
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def scientific(browser, url, lang, theme):
    """The Scientific calculator: the f(x) switch, the keys (by tapping, like on a phone), Deg/Rad, the keyboard."""
    p = await new_page(browser, url, lang, theme)
    L = f'[scientific {lang} {theme}] '
    check(L + 'starts in Basic, no scientific keys', await p.locator('.sci-key').count() == 0)
    await p.click('[data-bar="sci"]')
    check(L + 'f(x) shows 29 scientific keys (memory included), the Deg key, and no second chip on the display', await p.locator('.sci-key').count() == 29
          and await p.inner_text('[data-sci="angle"]') == 'Deg' and await p.locator('#sciBar button').count() == 1)

    async def keys(*seq):
        """tap keys: digits/operators by value, scientific ones as 'sci:name', '=' and 'AC'"""
        await p.evaluate('clearAll()')
        for k in seq:
            if k.startswith('sci:'):
                await p.click(f'[data-sci="{k[4:]}"]')
            elif k == '=':
                await p.click('.key[data-action="equals"]')
            elif k == '( )':
                await p.click('.key[data-action="paren"]')
            elif k == '±':
                await p.keyboard.press('F9')
            elif k == '±key':
                await p.click('.key[data-action="negate"]')
            else:
                await p.click(f'.key[data-value="{k}"]')
        return [await p.evaluate(X), await p.evaluate(R)]

    cases = [
        (('3', '0', 'sci:sin', '='), ['sin(30)', '0,5']),
        (('sci:sin', '3', '0', '='), ['sin(30)', '0,5']),
        (('2', '+', '3', '0', 'sci:sin', '='), ['2+sin(30)', '2,5']),
        (('2', 'sci:pow', '1', '0', '='), ['2¹⁰', '1.024']),
        (('9', 'sci:sqrt', '='), ['√(9)', '3']),
        (('5', 'sci:fact', '='), ['5!', '120']),
        (('2', '/', '4', 'sci:inv', '='), ['2÷(1÷4)', '8']),
        (('1', ',', '5', 'sci:ee', '3', '='), ['1,5×10³', '1.500']),
        (('1', '0', '0', '0', 'sci:log', '='), ['log(1.000)', '3']),
        (('2', 'sci:pi', '='), ['2×π', '6,283185']),
        (('3', '0', '±', 'sci:sin', '='), ['sin(−30)', '−0,5']),
        (('2', 'sci:sq', '+', '1', '='), ['2²+1', '5']),
        (('8', 'sci:log2', '='), ['log₂(8)', '3']),
        (('sci:open', '2', '+', '3', 'sci:close', '*', '4', '='), ['(2+3)×4', '20']),
        (('5', '±key', '+', '2', '='), ['(−5)+2', '−3']),
    ]
    for seq, want in cases:
        got = await keys(*seq)
        # 2×π shows 10 decimals when the font leaves room for them (as the 1÷3 check below allows)
        ok = got == want or (want == ['2×π', '6,283185'] and got == ['2×π', '6,2831853072'])
        check(L + ' '.join(seq) + f' -> {want[0]} = {want[1]}', ok, got)
    # a result continues: 1÷3 = then x² is (1/3)², exactly 1/9
    await keys('1', '/', '3', '=', 'sci:sq', '=')
    await p.wait_for_timeout(100)
    check(L + 'result then x²: 0,333333² = 0,111111 (10 decimals each when they fit)', [await p.evaluate(X), await p.evaluate(R)] in (['0,333333²', '0,111111'], ['0,3333333333²', '0,1111111111']),
          [await p.evaluate(X), await p.evaluate(R)])
    # 2nd: inverse functions; Deg/Rad
    await p.click('[data-sci="2nd"]')
    got = await keys('0', ',', '5', 'sci:asin', '=')
    check(L + '2nd sin = sin⁻¹: sin⁻¹(0,5) = 30°', got == ['sin⁻¹(0,5)', '30'], got)
    got = await keys('5', 'sci:pow2', '=')
    check(L + '2nd log₂ = 2ˣ: 2⁵ = 32', got == ['2⁵', '32'], got)
    await p.click('[data-sci="2nd"]')
    await p.click('[data-sci="angle"]')
    check(L + 'Rad on', await p.inner_text('[data-sci="angle"]') == 'Rad')
    got = await keys('sci:pi', 'sci:sin', '=')
    check(L + 'sin(π) = 0 in radians', got[1] == '0', got)
    await p.click('[data-sci="angle"]')
    # mistakes give Error, not nonsense
    got = await keys('1', '±', 'sci:sqrt', '=')
    check(L + '√(−1) = i (complex numbers)', got[1] == 'i', got)
    await p.keyboard.press('Escape')
    got = await keys('0', 'sci:ln', '=')
    check(L + 'ln(0) = Error', got[1] == ('Σφάλμα' if lang == 'el' else 'Error'), got)
    # backspace takes a function away whole
    await keys('sci:sin')
    await p.click('.key[data-action="backspace"]')
    check(L + 'backspace removes "sin(" at once', await p.evaluate('expression+current') == '')
    # keyboard: ^ and !
    await p.keyboard.press('Escape')
    await p.keyboard.type('2^10=')
    check(L + 'keyboard 2^10 = 1.024', await p.evaluate(R) == '1.024', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.keyboard.type('5!=')
    check(L + 'keyboard 5! = 120', await p.evaluate(R) == '120', await p.evaluate(R))
    # History and the explanation keep the scientific text
    await p.keyboard.press('Escape')
    await keys('3', '0', 'sci:sin', '=')
    check(L + 'History shows sin(30)', await p.evaluate("document.querySelector('#historyList .history-expression').textContent") == 'sin(30)')
    check(L + 'explanation: sin(30°) = 0,5', 'sin(30°) = 0,5' in await p.evaluate("howData.steps.map(s=>s.text||s).join('|')"))
    # the choice is remembered; Units keeps its own keypad
    await p.reload()
    await p.wait_for_timeout(300)
    check(L + 'Scientific kept after reload', await p.locator('.sci-key').count() == 29)
    await p.evaluate("switchMode('units')")
    await p.wait_for_timeout(150)
    check(L + 'Units has no scientific keys', await p.locator('.sci-key').count() == 0)
    await p.evaluate("switchMode('calc')")
    await p.wait_for_timeout(150)
    await p.click('[data-bar="sci"]')
    check(L + 'f(x) again: back to Basic', await p.locator('.sci-key').count() == 0)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


# Presses keys by name: digits and + - * / % , = ( ) as they are, ( ) as "p", ± as "~", C, ⌫ as "<", the cursor as
# "left"/"home", a scientific key by its name. Returns [above, display, live result, error].
PRESS = """seq=>{const K={'~':negate,P:makePositive,'>':()=>moveCaret(1),'<':backspace,C:clearButtonAction,'=':equals,p:smartParen,'(':()=>parenthesis('('),')':()=>parenthesis(')')||refuseKey(),
  '%':percent,'*':()=>operator('×'),'/':()=>operator('÷'),'+':()=>operator('+'),'-':()=>operator('-'),left:()=>moveCaret(-1),home:()=>moveCaret('home')};
  clearAll();for(const k of seq.split(' '))/^[\\d,]$/.test(k)?digit(k):K[k]?K[k]():/^(mc|mr|ms|m\\+|m-)$/.test(k)?memKey(k):sciKey(k);
  return [$('#expression').textContent,$('#result').dataset.long||$('#result').textContent,$('#resultAlt')?.textContent||'',calcError]}"""


async def odd_keys(browser, url):
    """Keys in an order nobody plans: ± with nothing typed and twice, operators after a lone minus, brackets around one
    number, ± and % on brackets and results, digits after a power, the cursor inside numbers, memory. The Calculator and
    Units give the same answer to the same keys."""
    L = '[odd keys] '
    p = await new_page(browser, url)
    # keys, what the display shows, the live result (or '')
    both = [
        ('~', '(−', ''), ('~ ~', '0', ''), ('~ - 5', '(−5)', ''), ('5 ~ ~', '5', ''), ('5 ~ 6', '(−5)×6', '−30'), ('5 ~ -', '(−5)−', ''),
        ('5 + ~', '5+(−', ''), ('5 + ~ ~', '5+', ''), ('5 + ~ -', '5+(−', ''), ('5 + ~ - 3', '5+(−3)', '2'), ('5 + ~ + 2', '5+2', '7'),
        ('5 - ~ * 2', '5×2', '10'), ('5 * ~ 3 + 2', '5×(−3)+2', '−13'), ('5 * - 3 + 2', '5×(−3)+2', '−13'), ('5 * 3 ~ + 2', '5×(−3)+2', '−13'),
        ('- *', '0', ''), ('( - * 3', '(3', ''), ('0 ~ 5', '(−5)', ''), ('( 5 ) 6', '5×6', '30'), ('1 0 % 5', '10%×5', '0,5'),
        ('( 5 + 3 ) ~', '(−(5+3))', '−8'), ('( 5 + 3 ) ~ ~', '(5+3)', '8'), ('5 ~ %', '(−5%)', '−0,05'), ('5 + 3 <', '5+', ''),
        ('1 0 0 + 1 0 % ~', '100+(−10%)', '90'), ('1 0 0 + ~ 1 0 %', '100+(−10%)', '90'),
        ('5 + 3 = ~ ~', '8', ''), ('5 + 3 = ~ 2', '2', ''), ('5 + 3 ~ C', '5+', ''), ('1 / 3 = +', '0,333333+', ''),
        ('1 / 3 = + < <', '0,33333', ''), ('5 ) , 3', '5,3', '')]
    bad = []
    for keys, shown, live in both:
        got = await p.evaluate(PRESS, keys)
        if got[1] != shown or got[2] != live:
            bad.append([keys, got])
    check(L + 'the Calculator', not bad, bad)
    await p.evaluate("(()=>{switchMode('units');const s=(e,v)=>{e.value=v;e.dispatchEvent(new Event('change'))};s(unitCategory,'length');s(unitFrom,'m');s(unitTo,'cm')})()")
    bad = []
    for keys, shown, live in both:
        got = await p.evaluate("""seq=>{unitKeyInput('clear');for(const k of seq.split(' '))if(k==='=')equalsUnits();else unitKeyInput({'~':'negate','<':'backspace',C:'clearEntry'}[k]||k);
            const n=s=>minusSign(s),v=unitEvaluate(unitSoFar(unitExpressions.from));return [n(unitValueFrom.value),unitValueTo.value===n(formatUnitResult(unitValueFormat(ratMul(v,rat(100n)))))]}""", keys)
        if got != [shown, True]:
            bad.append([keys, got])
    check(L + 'Units: the same, and the other value follows every key', not bad, bad)
    got = await p.evaluate("(()=>{const o=[];unitKeyInput('clear');for(const k of ['1','5'])unitKeyInput(k);equalsUnits();unitTo.value='km';unitTo.dispatchEvent(new Event('change'));unitKeyInput('2');o.push(unitValueFrom.value);unitCategory.value='temperature';unitCategory.dispatchEvent(new Event('change'));unitKeyInput('clear');o.push(unitValueTo.value);return o})()")
    check(L + 'Units: a digit after = and a new unit starts a new number; AC on 0 °C shows 32 °F', got == ['2', '32'], got)
    got = await p.evaluate("(()=>{setModeHistory('units',[]);for(const k of ['4','2'])unitKeyInput(k);clearEverything();return modeHistory('units').length})()")
    check(L + 'Units: holding C keeps the result in History', got == 1, got)
    await p.evaluate("switchMode('calc')")
    bad = []
    for keys, above, shown in [
            ('sin ~ 2 0 0 =', 'sin(−200)', '0,3420201433'), ('cos ~ 3 0 0 =', 'cos(−300)', '0,5'), ('2 pow pi =', '2^π', '8,8249778271'),
            ('1 , 0 5 pow 0 , 0 8 3 3 3 3 3 3 3 3 =', '1,05^0,0833333333', '1,0040741238'), ('7 sq 3 =', '7²×3', '147'), ('7 pow 2 3', '', '7²³'),
            ('3 sq ~ =', '−3²', '−9'), ('3 ~ sq =', '(−3)²', '9'), ('5 ee - 3 = =', '5×10⁻³', '0,005'), ('2 pow - 3 = =', '2⁻³', '0,125'),
            ('5 + 3 ~ = =', '2+(−3)', '−1'), ('5 + 5 = ) + 3 =', '10+3', '13'), ('5 + 3 = ~', '−(5+3)', '−8'), ('5 + 3 = ~ ~', '5+3', '8'),
            ('2 + 3 = ~ sq', '', '(−5)²'), ('2 + 3 = ~ + 2 home 5', '', '5×(−5)+2'), ('sin ~ 5 ) ~', '', '(−sin(−5))'), ('pi ~', '', '(−π)'),
            ('2 0 fact * 1 0 = sq', '', '(2,432902 × 10¹⁹)²'), ('2 + 3 = + 0 = 5 1 2 3', '', '5.123'),
            ('2 5 + 2 5 = % =', '50%', '0,5'), ('5 - 3 left left *', '', '5×3'), ('1 , 5 + 2 , 5 left left left <', '', '1,5+2,5'),
            ('1 2 3 home 0', '', '0123'), ('6 / 2 * i', '', '6÷2×i'), ('1 polar 4 5 * 1 polar 4 5 =', '1∠45×1∠45', 'i'),
            ('1 0 pow 4 0 0 = ms C mr', '', '(1×10⁴⁰⁰)'), ('1 / 1 0 pow 3 0 = ms C mr', '', '(1×10⁻³⁰)'), ('5 ms C 1 2 3 4 left left mr', '', '5'),
            ('1 2 3 4 left left ms C C mr', '', '1.234'), ('5 ms C 2 * ~ mr', '', '2×(−5)')]:
        got = await p.evaluate(PRESS, keys)
        if got[:2] != [above, shown]:
            bad.append([keys, got])
    check(L + 'Scientific, results, the cursor and memory', not bad, bad)
    await p.evaluate("memKey('mc')")
    bad = []
    for before, text, shown in [('5 *', '3', '5×3'), ('5 * ~', '3', '5×(−3)'), ('5 *', '-3', '5×(−3)'), ('5 * ~', '-3', '5×3'), ('', '10%', '10%'), ('', '2i', '2i'),
                                ('', '2,432902 × 10¹⁸', '(2,432902×10¹⁸)'), ('', '−1,5 × 10⁻⁷', '(−1,5×10⁻⁷)'), ('5 *', 'abc', '5×'), ('5 *', '5+5i', '5×')]:
        got = await p.evaluate("([a,t])=>{clearAll();if(a)(" + PRESS + ")(a);pasteCalc(t);return $('#result').textContent}", [before, text])
        if got != shown:
            bad.append([before, text, got])
    check(L + 'pasted numbers keep a waiting minus, and what the app copies pastes back', not bad, bad)
    got = await p.evaluate("(()=>{let n=0;const was=refuseKey;refuseKey=()=>n++;const o=[];for(const s of ['+','- -','5 + =','5 , ,','5 )','( 5 + 3 ) %','sq']){n=0;(" + PRESS + ")(s);o.push([s,n])}refuseKey=was;return o.filter(x=>x[1]!==1)})()")
    check(L + 'a key that can do nothing shakes the display', not got, got)
    got = await p.evaluate("(()=>{const t=performance.now();(" + PRESS + ")('pi pow 3 0 0 * i =');return performance.now()-t})()")
    check(L + 'π³⁰⁰ × i takes no time', got < 700, got)
    # keys don't type behind an open window
    await p.evaluate("(" + PRESS + ")('5 + 5 =')")
    await p.keyboard.press('?')
    await p.keyboard.type('7=')
    await p.keyboard.press('Escape')
    check(L + 'keys do nothing behind Tips', await p.evaluate(R) == '10', await p.evaluate(R))
    # the real key: held (−), then pressed; and held twice
    for hold, shown in [([True, False], '(−'), ([True, True], '0')]:
        await p.evaluate('clearAll()')
        for h in hold:
            await p.hover('.key[data-value="-"]')
            await p.mouse.down()
            await p.wait_for_timeout(600 if h else 30)
            await p.mouse.up()
        check(L + f'− held, then {"held" if hold[1] else "pressed"} again: {shown}', await p.evaluate(R) == shown, await p.evaluate(R))
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def reads_right(browser, url):
    """Calculations that read as they are worked out: 2 EE 3 is one number, a sign never stands beside another sign or operator
    (random keys, the cursor too), holding + takes a minus off, and what an edit in the middle leaves behind is put right."""
    L = '[reads right] '
    p = await new_page(browser, url)
    await p.evaluate("if(!sciMode)toggleSci()")
    bad = []
    for keys, shown, result in [
            ('1 / 2 ee 3 =', '1÷(2×10³)', '0,0005'), ('5 / 2 ee - 3 =', '5÷(2×10⁻³)', '2.500'), ('5 + 2 ee 3 =', '5+2×10³', '2.005'),
            ('6 / ~ 2 ee 3 =', '6÷(−2×10³)', '−0,003'), ('2 ee 3 sq =', '(2×10³)²', '4.000.000'), ('2 ee 3 ~ =', '2×10⁻³', '0,002'),
            ('5 / 2 * 1 0 pow 3 =', '5÷2×10³', '2.500'), ('4 ncr 2 ee 0 =', '4C(2×10⁰)', '6'), ('1 0 pow pow2 4 =', '10^(2⁴)', '1 × 10¹⁶'),
            ('5 * ~ ( 2 + 3 ) =', '5×(−(2+3))', '−25'), ('7 + ~ sin 3 0 ) - 2 =', '7+(−sin(30))−2', '4,5'), ('5 * - pi * 0 =', '5×(−π)×0', '0'),
            ('5 , + 3 =', '5+3', '8'),
            ('5 ~ P * 2 =', '5×2', '10'), ('( 5 + 3 ) ~ P * 2 =', '(5+3)×2', '16'), ('9 - 2 0 = P + 1 =', '11+1', '12')]:
        got = await p.evaluate(PRESS, keys)
        if got[:2] != [shown, result]:
            bad.append([keys, got])
    check(L + 'EE, signs in brackets, holding +', not bad, bad)
    bad = []
    for keys, shown in [('1 / 2 ee', '1÷(2×10^'), ('2 ee + 3', '2+3'), ('8 + 2 ee 3 C', '8+'), ('2 ee 3 C', '0'), ('2 ee 3 , %', '2×10³'), ('2 ee 3 < < <', '0'), ('2 ee 3 left 5', '25×10³'), ('2 ee 3 ~ ~', '2×10³'), ('5 * - (', '5×(−('), ('5 + left (', '5+'),
                        ('5 ~ left (', '(−5)'), ('5 ~ left ~', '5'), ('5 home - home ~', '5'), ('5 ~ home ~', '5'), ('5 home - home -', '−5'), ('5 - 3 P', '5−3')]:
        got = await p.evaluate(PRESS, keys)
        if got[1] != shown:
            bad.append([keys, got])
    check(L + 'while it is typed', not bad, bad)
    # the cursor right after a "(" and ⌫: its ")" goes too, a function's and a nested one's as well; = never works out half a bracket
    bad = []
    for keys, shown, above in [('( - 3 6 - 6 5 ) home > <', '−36−65', ''), ('( - 3 6 - 6 5 ) home > < =', '−101', '−36−65'), ('( 3 6 + 6 5 ) * 2 home > <', '36+65×2', ''),
                               ('9 sqrt + 1 home > <', '9+1', ''), ('( ( 1 + 2 ) * 3 + 4 ) home > <', '(1+2)×3+4', ''), ('( ( 1 + 2 ) * 3 + 4 ) home > > <', '(1+2×3+4)', ''),
                               ('5 ~ left <', '(−)', ''), ('9 sqrt left < =', '√()', ''), ('5 sqrt left / =', '√(5÷)', ''), ('1 2 ~ left left ~', '12', ''), ('5 sqrt sqrt left ~', '√(−√(5))', '')]:
        got = await p.evaluate(PRESS, keys)
        if got[:2] != [above, shown]:
            bad.append([keys, got])
    check(L + 'a ( deleted takes its ) with it', not bad, bad)
    got = await p.evaluate("(()=>{clearAll();'5+15'.split('').forEach(c=>c==='+'?operator('+'):digit(c));caretTo(1);backspace();const a=$('#result').textContent;equals();const b=$('#result').textContent;clearAll();digit('5');operator('×');digit('3');caretTo(1);backspace();equals();return [a,b,justCalculated,calcError]})()")
    check(L + 'the first number deleted: +15 is 15, ×3 waits for its number', got == ['+15', '15', False, ''], got)
    # random keys: never two signs or operators side by side, () or (+ after a value
    found = await p.evaluate("""()=>{let s=20261225;const rnd=n=>{s=(s*1103515245+12345)&0x7fffffff;return Math.floor(s/0x7fffffff*n)};const keys='1 2 5 0 , + - * / + - * / ~ ~ ~ P p ( ) % < < > B B = C sin sq ln pi inv ee i'.split(' ');
      const K={'~':negate,P:makePositive,p:smartParen,'%':percent,'*':()=>operator('×'),'/':()=>operator('÷'),'+':()=>operator('+'),'-':()=>operator('-'),'<':()=>moveCaret(-1),'>':()=>moveCaret(1),B:backspace,'=':equals,C:clearButtonAction};
      const press=k=>/^[\\d,]$/.test(k)?digit(k):K[k]?K[k]():sciKey(k==='('?'open':k===')'?'close':k),out=[],save=saveHistory;saveHistory=()=>{};
      for(let q=0;q<500;q++){clearAll();const seq=[];for(let j=0;j<14;j++){const k=keys[rnd(keys.length)];seq.push(k);press(k);
        const t=justCalculated||calcError?$('#expression').textContent:$('#result').textContent;let d=0,loose=false;for(const c of t)if(c==='(')d++;else if(c===')'&&--d<0)loose=true;
        if(loose||calcError==='MATH'&&(d||/\\(\\)|[+×÷−]\\)/.test(t))||/[+×÷−][+×÷−]|.\\([+×÷]|[\\d,)πe!%]\\(\\)/.test(t)){out.push([seq.join(' '),t]);break}}}
      saveHistory=save;clearAll();return out.slice(0,5)}""")
    check(L + '7.000 random keys: no two signs side by side, no ) without its (, errors included', not found, found)
    # really held: a finger or the mouse on +, and + on a keyboard; on a positive number + is a plus however long it is held
    show = "mode==='calc'?$('#result').textContent:unitValueFrom.value"
    for mode in ['calc', 'units']:
        await p.evaluate(f"switchMode('{mode}');mode==='calc'?clearAll():unitKeyInput('clear')")
        await p.keyboard.type('8')
        await p.keyboard.press('F9')
        st = [await p.evaluate(show)]
        for _ in range(2):
            await p.hover('#keypad .key[data-value="+"]')
            await p.mouse.down()
            await p.wait_for_timeout(600)
            await p.mouse.up()
            st.append(await p.evaluate(show))
        await p.keyboard.type('4')
        await p.keyboard.press('F9')
        await p.keyboard.down('+')
        await p.wait_for_timeout(600)
        await p.keyboard.up('+')
        st.append(await p.evaluate(show))
        await p.keyboard.press('F9')
        await p.keyboard.type('+1')
        st.append(await p.evaluate(show))
        check(L + mode + ': + held makes it positive, once more it is a plus; the same on a keyboard', st == ['(−8)', '8', '8+', '8+4', '8+(−4)+1'], st)
    # Graph: one operator at a time, x² then 3 is x²×3
    await p.evaluate("switchMode('graph')")
    bad = []
    for keys, shown in [('x + * 3', 'x×3'), ('* 5', '5'), ('x * - 3', 'x×(−3)'), ('1 . 2 . 3', '1,23'), ('x ^2 3', 'x²×3'), ('x ^2 ^2', '(x²)²'), ('( + x )', '(x)'), ('x + - 3', 'x−3')]:
        got = await p.evaluate("q=>{graphKey('clear');for(const k of q.split(' '))graphKey(k);return document.querySelector('.graph-fn-src').textContent}", keys)
        if got != shown:
            bad.append([keys, got])
    check(L + 'Graph takes one operator at a time', not bad, bad)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def random_keys(browser, url):
    """Thousands of random keys (the same ones every run): nothing throws, the display never shows nonsense, = gives what
    the live result said, and ⌫ always gets back to 0."""
    L = '[random keys] '
    p = await new_page(browser, url)
    bad = await p.evaluate("""()=>{let s=20261224;const rnd=n=>{s=(s*1103515245+12345)%2147483648;return Math.floor(s/2147483648*n)};
      saveHistory=()=>{};const press=""" + PRESS + """,out=[],
      basic='0 1 2 3 4 5 6 7 8 9 , + - * / + - * / % p p = < C ~ ~ left home'.split(' '),
      sci=basic.concat('( ) sin cos tan sq cube pow root sqrt cbrt ln exp log pow10 inv fact pi e ee ncr mod i polar mr ms abs'.split(' '));
      const nonsense=/undefined|NaN|Infinity|null|[+×÷][+×÷]|−−\\d|^[+×÷)]|,\\d*,|[\\u0000-\\u0008]/;
      for(let i=0;i<1500;i++){const set=i%2?sci:basic,keys=Array.from({length:3+rnd(12)},()=>set[rnd(set.length)]);
       try{
        const r=press(keys.join(' '));
        if(nonsense.test(r[0]+' '+r[1]))out.push([keys.join(' '),'shows',r]);
        if(r[2]&&!justCalculated&&$('#calculatorDisplay').classList.contains('has-live')&&!OP_OPEN_END.test(typedText())){equals();if(calcError||minusSign(fmt(lastResult))!==r[2])out.push([keys.join(' '),'live',r[2],calcError||fmt(lastResult)])}
        else if(!caretTail){let n=0;while($('#result').textContent!=='0'&&n++<200)backspace();if(n>=200)out.push([keys.join(' '),'⌫ stuck',$('#result').textContent])}
       }catch(e){out.push([keys.join(' '),String(e)])}
      }return out}""")
    check(L + '1.500 random calculations', not bad, bad[:6])
    bad = await p.evaluate("""()=>{let s=7;const rnd=n=>{s=(s*1103515245+12345)%2147483648;return Math.floor(s/2147483648*n)};switchMode('units');recordModeHistory=()=>{};
      const out=[],set='0 1 2 3 4 5 6 7 8 9 . + - * / + - * / % paren paren ( ) = backspace clearEntry negate negate swap'.split(' ');
      const nonsense=/undefined|NaN|Infinity|null|[+×÷][+×÷]|[-−][-−]\\d|^[+×÷)]|\\(\\)|,\\d*,|\\d{13}/;
      for(let i=0;i<700;i++){const keys=Array.from({length:3+rnd(12)},()=>set[rnd(set.length)]);
       try{unitKeyInput('clear');for(const k of keys)k==='='?equalsUnits():k==='swap'?$('#unitSwap').click():unitKeyInput(k);
        const a=unitValueFrom.value,b=unitValueTo.value;if(nonsense.test(a+' '+b))out.push([keys.join(' '),a,b]);
        let n=0;while(unitExpressions[unitSource]!=='0'&&n++<200)unitKeyInput('backspace');if(n>=200)out.push([keys.join(' '),'⌫ stuck'])
       }catch(e){out.push([keys.join(' '),String(e)])}
      }return out}""")
    check(L + '700 in Units', not bad, bad[:6])
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def tool_answers(browser, url):
    """The tools' numbers and messages in the corners: every unit's factor, the Greek holidays, dates at month ends, 0%
    interest, cents, equations with a large b, prefixes and masks, Graph's key points; and what a real Ctrl+V does."""
    L = '[tool answers] '
    p = await new_page(browser, url)
    # one of each unit in the unit the others are measured in, written out here on their own
    known = {'length': ('m', {'mm': '1/1000', 'cm': '1/100', 'km': '1000', 'in': '127/5000', 'ft': '381/1250', 'yd': '1143/1250', 'mi': '1609344/1000', 'nmi': '1852'}),
             'area': ('m²', {'mm²': '1/1000000', 'cm²': '1/10000', 'km²': '1000000', 'in²': '16129/25000000', 'ft²': '145161/1562500', 'stremma': '1000', 'acre': '40468564224/10000000', 'ha': '10000'}),
             'mass': ('kg', {'mg': '1/1000000', 'g': '1/1000', 'oz': '45359237/1600000000', 'lb': '45359237/100000000', 't': '1000'}),
             'volume': ('l', {'ml': '1/1000', 'm³': '1000', 'tsp': '492892159375/100000000000000', 'tbsp': '1478676478125/100000000000000', 'cup': '2365882365/10000000000', 'gal': '3785411784/1000000000', 'qt': '946352946/1000000000', 'pt': '473176473/1000000000'}),
             'speed': ('m/s', {'km/h': '5/18', 'mph': '1397/3125', 'knot': '463/900'}),
             'time': ('s', {'ms': '1/1000', 'min': '60', 'h': '3600', 'day': '86400', 'week': '604800'}),
             'data': ('B', {'kB': '1000', 'MB': '1000000', 'GB': '1000000000', 'TB': '1000000000000', 'KiB': '1024', 'MiB': '1048576', 'GiB': '1073741824', 'TiB': '1099511627776', 'kbit': '125', 'Mbit': '125000', 'Gbit': '125000000', 'Tbit': '125000000000'}),
             'energy': ('J', {'kJ': '1000', 'Wh': '3600', 'kWh': '3600000', 'cal': '523/125', 'kcal': '4184'}),
             'power': ('W', {'kW': '1000', 'MW': '1000000', 'hp': '745.699872'}),
             'pressure': ('Pa', {'kPa': '1000', 'bar': '100000', 'psi': '6894.757293', 'atm': '101325'})}
    got = await p.evaluate("""known=>{const out=[],num=s=>{const [a,b='1']=s.split('/');return ratToFloat(ratDiv(ratFromString(a),ratFromString(b)))};
      for(const [cat,[base,list]] of Object.entries(known)){for(const [u,f] of Object.entries(list)){
        if(!(u in units[cat])){out.push(cat+' has no '+u);continue}
        const v=ratToFloat(unitConvertValue(cat,rat(1n),u,base)),w=num(f);if(Math.abs(v/w-1)>1e-6)out.push([cat,u,v,w])}
       const missing=Object.keys(units[cat]).filter(u=>u!==base&&!(u in list)&&!/^b(it)?$/.test(u));if(missing.length)out.push([cat,'not checked',missing])}
      const T=(v,a,b)=>formatRat(unitConvertValue('temperature',ratFromString(v),a,b));
      if([T('100','°C','°F'),T('-40','°F','°C'),T('0','K','°C'),T('0','°C','°F')].join()!=='212,-40,-273,15,32')out.push('temperature');
      return out}""", known)
    check(L + 'every unit converts by its real size', not got, got)
    # the holidays and months
    got = await p.evaluate("[2024,2025,2026].map(y=>greekHolidays(y).map(h=>dateText(h[0]).slice(0,5)).join(' '))")
    fixed = '01/01 06/01 {} 25/03 {} {} 01/05 {} 15/08 28/10 25/12 26/12'
    check(L + 'the Greek holidays of 2024 to 2026', got == [fixed.format('18/03', '03/05', '06/05', '24/06'), fixed.format('03/03', '18/04', '21/04', '09/06'),
                                                       fixed.format('23/02', '10/04', '13/04', '01/06')], got)
    got = await p.evaluate("""[[2000,4,24,2000,5,7],[2023,1,31,2023,3,1],[2024,1,30,2024,3,1],[2024,2,29,2025,2,28],[2026,12,24,2027,1,24]].map(([a,b,c,d,e,f])=>
      [workingDays(dayNumber(a,b,c),dayNumber(d,e,f)).days,ymdText(ymd(dayNumber(a,b,c),dayNumber(d,e,f)))])""")
    check(L + 'Easter Monday on 1 May is one day off; 31 January to 1 March is 1 month, 1 day',
          got[0][0] == 8 and [g[1] for g in got[1:]] == ['1 month, 1 day', '1 month, 1 day', '1 year', '1 month'], got)

    async def tool(tab, kind=None, **fields):
        await p.evaluate("([m,k])=>{switchMode(m);if(k)setToolKind(m,k)}", [tab, kind])
        for f, v in fields.items():
            await p.evaluate("([f,v])=>{const e=document.getElementById(f);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", [f, v])
        return await p.evaluate("[toolResult?.main||'',toolResult?.detail||'',(howData?.steps||[]).map(s=>s.text).join(' | ')]")
    bad = []
    for args, fields, want in [
            (('loan', 'loan'), dict(loanAmount='100', loanRate='0', loanYears='1'), ['8,33 €', 'Interest: 0,00 €', '÷ 12 = 8,33 €']),
            (('loan', 'payoff'), dict(payAmount='1000', payRate='0', payMonthly='0,01'), ['—', 'More than 100 years', '']),
            (('loan', 'payoff'), dict(payAmount='10', payRate='0', payMonthly='20'), ['', '1 payment ·', '']),
            (('fuel',), dict(fuelD='180', fuelC='6,5', fuelP='1,75'), ['20,48 €', '', '']),
            (('energy', 'device'), dict(energyP='650', energyH='14', energyD='57', energyR='0,15'), ['77,81 €', '', '']),
            (('pct', 'change'), dict(pctFrom='-80', pctTo='100'), ['+225%', '', '180 ÷ 80 × 100']),
            (('pct', 'change'), dict(pctFrom='3', pctTo='3,00001'), ['+0,000333%', '', '']),
            (('hours', 'shift'), dict(hrFrom='08:45', hrTo='17:20', hrBreak='30', hrPay='8,50'), ['8 h 5 min', '8,08 hours · Pay: 68,71 €', '8,0833333333 × 8,5 € = 68,71 €']),
            (('hours', 'shift'), dict(hrFrom='22:00', hrTo='6', hrBreak=''), ['8 h', '8 hours', '(24:00 − 22:00) + 06:00 = 2 h + 6 h = 8 h']),
            (('hours', 'shift'), dict(hrFrom='8', hrTo='8', hrPay=''), ['24 h', '24 hours', '']),
            (('hours', 'shift'), dict(hrFrom='23:15', hrTo='0:00'), ['45 min', '0,75 hours', '']),
            (('hours', 'shift'), dict(hrFrom='9:00', hrTo='9:30', hrBreak='30'), ['—', 'The break takes up', '']),
            (('hours', 'shift'), dict(hrFrom='9:00', hrTo='9:3', hrBreak=''), ['', '', '']),
            (('hours', 'sum'), dict(hrMon='8:45', hrTue='7:30', hrSun='0:50', hrPay='10'), ['17 h 5 min', '17,08 hours · Pay: 170,83 €', '125 min = 2 h 5 min']),
            (('hours', 'sum'), dict(hrMon='', hrTue='', hrWed='', hrSun='', hrPay='10'), ['', '', '']),
            (('compare', 'weight'), dict(cmpP1='2,49', cmpW1='500', cmpP2='3,89', cmpW2='850'), ['4,58 €/kg', 'B is 8,1% cheaper than A', '2,49 € ÷ 500 g × 1.000 = 4,98 €/kg']),
            (('compare', 'weight'), dict(cmpP1='2,49', cmpW1='500', cmpP2='4,98', cmpW2='1000', cmpP3='5', cmpW3='1000'), ['4,98 €/kg', 'Same price: A and B', '']),
            (('compare', 'weight'), dict(cmpP1='2,49', cmpW1='500', cmpP2='', cmpP3='4', cmpW3='1000'), ['4,00 €/kg', 'C is 19,7% cheaper than A', '']),
            (('compare', 'volume'), dict(cmpP1='1,20', cmpV1='1500', cmpP2='', cmpV2=''), ['0,80 €/L', 'Product A', '']),
            (('compare', 'pieces'), dict(cmpP1='3,99', cmpN1='400', cmpP2='4', cmpN2='402'), ['0,00995 €/pc', 'B is 0,2% cheaper than A', '']),
            (('compare', 'pieces'), dict(cmpP1='5', cmpN1='0', cmpP2='', cmpN2=''), ['', '', '']),
            (('equation', 'quad'), dict(eqA='1', eqB='100000000', eqC='1'), ['x₁ = -1 × 10⁻⁸', '', '']),
            (('equation', 'quad'), dict(eqA='3', eqB='-2', eqC='-2'), ['x₁ = 1,21525', '', 'x = (1 ± √7) ÷ 3']),
            (('equation', 'quad'), dict(eqA='1', eqB='2', eqC='-1'), ['x₁ = 0,414214', '', 'x = -1 ± √2']),
            (('equation', 'sys2'), dict(sxA1='0', sxB1='0', sxC1='5', sxA2='0', sxB2='0', sxC2='3'), ['No solution', '', '']),
            (('numbers', 'gcd'), dict(numA='4', numB='6', numC='0'), ['—', 'from 1 up', '']),
            (('numbers', 'factors'), dict(numN='0'), ['0', 'no prime factors', '']),
            (('net', 'subnet'), dict(netIp='10.0.0.5/255.255.0.0'), ['10.0.0.0/16', '', '']),
            (('net', 'subnet'), dict(netIp='10.0.0.5', netPrefix='33'), ['—', 'Prefix 0 to 32', '']),
            (('dates', 'add'), dict(dateDays='99999999'), ['—', 'years 1000 to 9999', ''])]:
        got = await tool(*args, **fields)
        if not all(w in g for w, g in zip(want, got)):
            bad.append([args, fields, got])
        await p.evaluate("clearToolFields()")
    check(L + 'interest at 0%, cents, a large b, impossible equations, reasons instead of a blank', not bad, bad)
    # AC in Dates puts the picked date back, on screen too
    got = await p.evaluate("(()=>{switchMode('dates');setToolKind('dates','between');const s=()=>JSON.stringify([...document.querySelectorAll('#dateFrom,#dateTo')].map(e=>e.value||''));const first=s();toolState.dates.inputs.dateTo='2027-03-15';renderKindFields();runActiveTool();const picked=s();clearToolFields();return [first,picked,s(),toolState.dates.inputs.dateTo||'',toolResult?.main||'']})()")
    check(L + 'Dates: AC takes the picked date away', got[0] == got[2] != got[1] and got[3:] == ['', ''], got)
    await p.evaluate("switchMode('prog')")
    got = await p.evaluate("(()=>{const h=progHex;h.value='0B1F';h.dispatchEvent(new Event('input',{bubbles:true}));const a=progDec.value;h.value='0xFF';h.dispatchEvent(new Event('input',{bubbles:true}));return [a,progDec.value]})()")
    check(L + 'Programmer: 0B1F is hexadecimal, 0xFF loses its 0x', got == ['2.847', '255'], got)
    # Graph's key points
    got = await p.evaluate("""[['x^2-2x+1'],['0'],['x','x'],['√(x-2)'],['x^2','2x-1'],['sin(x)^2+cos(x)^2'],['x^3-x'],['1/x'],['x^(2/3)']].map(f=>graphKeyPoints(f.map(gParse),-10.03,9.97,700).filter(q=>q.type!=='yint').map(q=>q.type+' '+chNum(q.x)).join(', '))""")
    check(L + 'Graph: roots that only touch the axis, at the edge of a function, none made up', got == [
        'root 1, min 1', '', 'root 0, root 0', 'root 2', 'root 0, min 0, root 0,5, cross 1', '', got[6], '', 'root 0, min 0'] and got[6].count('root') == 3 and 'max -0,5774, min 0,5774' in got[6], got)
    # a real Ctrl+V: text with a symbol, a unit or a line break fills the field, anything else shakes
    await p.context.grant_permissions(['clipboard-read', 'clipboard-write'])
    bad = []
    for tab, kind, fid, text, want in [('vat', None, 'amount', '€ 1.234,50', '1.234,5'), ('vat', None, 'amount', '12,5\n', '12,5'), ('vat', None, 'amount', 'abc', ''), ('vat', None, 'amount', '1-2', ''),
                                       ('transfer', 'time', 'xfSize', '200 GB', '200'), ('net', 'subnet', 'netIp', ' 10.0.0.5 ', '10.0.0.5'), ('numbers', 'factors', 'numN', '48 ', '48')]:
        await p.evaluate("([m,k,f])=>{switchMode(m);if(k)setToolKind(m,k);clearToolFields();document.getElementById(f)?.focus()}", [tab, kind, fid])
        await p.evaluate("t=>navigator.clipboard.writeText(t)", text)
        await p.keyboard.press('Control+V')
        await p.wait_for_timeout(30)
        got = await p.evaluate("f=>document.getElementById(f)?.value", fid)
        if got != want:
            bad.append([tab, text, got])
    check(L + 'Ctrl+V in a field', not bad, bad)
    await p.evaluate("(()=>{switchMode('vat');amount.focus();amount.value='100';amount.dispatchEvent(new Event('input',{bubbles:true}));amount.select()})()")
    await p.keyboard.type('-05')
    check(L + 'everything selected, then -05: -5', await p.evaluate("amount.value") == '-5', await p.evaluate("amount.value"))
    await p.evaluate("(()=>{switchMode('stats');statX.focus()})()")
    await p.keyboard.type(',5')
    await p.keyboard.press('Enter')
    check(L + 'Statistics takes ,5', await p.evaluate("toolState.stats.inputs.statList") == '0,5', await p.evaluate("toolState.stats.inputs.statList"))
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def limits(browser, url, lang, theme, phone=False):
    """Someone trying to break it: very long numbers and calculations, huge and tiny results, errors, in every mode."""
    p = await new_page(browser, url, lang, theme, phone=phone)
    L = f'[limits {lang} {theme}{" phone" if phone else ""}] '
    el = lang == 'el'
    T = lambda key: p.evaluate(f"t('{key}')")
    run = lambda js: p.evaluate(f"(()=>{{switchMode('calc');clearAll();{js};return [{X},{R}]}})()")
    # a number has at most 15 digits; a 16th digit (or a comma after it) shakes the display and does nothing
    got = await run("for(let i=0;i<20;i++)digit('7');digit(',');digit('5')")
    check(L + '15 digits at most', got[1] == '777.777.777.777.777', got)
    check(L + 'a refused key shakes the display', await p.evaluate("document.querySelector('#result').classList.contains('refused')"))
    # a calculation has at most 150 characters; while typing, its end stays in view and the start fades
    await run("for(let i=0;i<60;i++){digit('9');digit('9');digit('9');operator('+')}")
    await p.wait_for_timeout(120)
    st = await p.evaluate("[inputLength(),(()=>{const r=document.querySelector('#result');return [r.scrollLeft+r.clientWidth>=r.scrollWidth-2,r.classList.contains('fade-start')]})()]")
    check(L + 'calculation stops at 150 characters', st[0] <= 150, st)
    check(L + 'long calculation shows its end, start faded', st[1] == [True, True], st)
    # results: up to 16 digits in full, then × 10ⁿ
    for js, want in [("for(const c of '999999999999999')digit(c);operator('+');digit('1');equals()", '1.000.000.000.000.000'),
                     ("for(const c of '999999999999999')digit(c);operator('×');for(const c of '999999999999999')digit(c);equals()", '1 × 10³⁰'),
                     ("digit('1');operator('÷');for(const c of '7000000')digit(c);equals()", '1,428571 × 10⁻⁷')]:
        got = await run(js)
        check(L + f'result {want}', got[1] == want, got)
    # errors say why, keep the calculation on screen, and the next key goes on from it
    got = await run("digit('8');operator('÷');digit('0');equals()")
    check(L + "8÷0: can't divide by 0, calculation stays", got == ['8÷0', await T('errDiv0')], got)
    check(L + 'error: the key is AC', await p.evaluate("document.querySelector('#clearButton').textContent") == 'AC')
    if phone:
        fits = await p.evaluate("document.documentElement.scrollHeight<=innerHeight+1&&!document.documentElement.classList.contains('page-scroll')")
        check(L + 'the error and its calculation fit the screen', fits)
    await p.evaluate("setLanguage('" + ('en' if el else 'el') + "')")
    await p.wait_for_timeout(400)
    check(L + 'error text follows a language switch', await p.evaluate(R) == await T('errDiv0'), await p.evaluate(R))
    await p.evaluate(f"setLanguage('{lang}')")
    await p.wait_for_timeout(400)
    got = await p.evaluate(f"(()=>{{backspace();digit('2');equals();return [{X},{R}]}})()")
    check(L + 'after the error: ⌫ 2 = gives 8÷2 = 4', got == ['8÷2', '4'], got)
    # scientific: too large, too small, big but fine, powers of negatives and of powers
    await p.evaluate("sciMode||toggleSci()")
    for js, want in [("for(const c of '3249')digit(c);sciKey('fact');equals()", await T('errBig')),
                     ("for(const c of '3248')digit(c);sciKey('fact');equals()", '1,973634 × 10⁹⁹⁹⁷'),
                     ("digit('1');digit('0');sciKey('pow');operator('-');for(const c of '99999')digit(c);equals()", await T('errSmall')),
                     ("digit('9');sciKey('pow');smartParen();digit('9');sciKey('pow');digit('9');equals()", await T('errBig')),
                     ("digit('9');sciKey('pow');digit('9');sciKey('pow');digit('9');equals()", '1,966271 × 10⁷⁷'),  # (9⁹)⁹, like a calculator
                     ("for(const c of '1000')digit(c);sciKey('exp');equals()", '1,970071 × 10⁴³⁴'),
                     ("digit('3');negate();sciKey('sq');equals()", '9'),
                     ("digit('9');sciKey('sq');sciKey('sq');sciKey('sq');equals()", '43.046.721'),
                     ("digit('0');operator('-');digit('8');digit('4');equals();sciKey('sq');equals()", '7.056')]:
        got = await run(js)
        check(L + f'{js[:40]}… = {want}', got[1] == want, got)
    got = await run("digit('3');negate();sciKey('sq')")
    check(L + '(−3)² is shown with its brackets', got[1] == '(−3)²', got)
    # a tiny result carries on exactly and is kept in History with its digits
    got = await run("digit('1');operator('÷');digit('1');digit('0');sciKey('pow');digit('4');digit('0');equals();operator('+');digit('0');equals()")
    check(L + 'tiny result + 0 stays 1 × 10⁻⁴⁰', got[1] == '1 × 10⁻⁴⁰', got)
    check(L + 'History keeps a tiny result', await p.evaluate("ratFromString(historyItems()[0].result).n!==0n"))
    # ⌫ on a huge carried result removes it whole
    got = await run("digit('2');sciKey('pow');digit('2');digit('0');digit('0');equals();operator('+');backspace();backspace()")
    check(L + '⌫ removes a huge carried result whole', got[1] == '0', got)
    await p.evaluate("toggleSci()")
    # Units: the same limits; huge values as × 10ⁿ; an error shows on the other side
    unit = lambda keys: p.evaluate("(keys)=>{switchMode('units');toolKeyInput('clear');for(const k of keys)toolKeyInput(k);return [unitValueFrom.value,unitValueTo.value]}", list(keys))
    await p.evaluate("(()=>{switchMode('units');const c=document.querySelector('#unitCategory');c.value='length';c.dispatchEvent(new Event('change'));unitFrom.value='km';unitFrom.dispatchEvent(new Event('change'));unitTo.value='mm';unitTo.dispatchEvent(new Event('change'))})()")
    got = await unit('9' * 20)
    check(L + 'Units: 15 digits, huge result as × 10ⁿ', got == ['999.999.999.999.999', '1 × 10²¹'], got)
    got = await unit('1/0')
    check(L + "Units: 1÷0 says can't divide by 0", got[1] == await T('errDiv0'), got)
    got = await unit('(' * 200)
    check(L + 'Units: 150 characters at most', len(got[0]) <= 150, len(got[0]))
    # tools: 15 digits a field; huge money as × 10ⁿ, never ∞
    await p.evaluate("(()=>{switchMode('vat');clearToolFields();setActiveToolInput(document.querySelector('#amount'));for(let i=0;i<40;i++)toolKeyInput('9')})()")
    got = await p.evaluate(f"[document.querySelector('#amount').value,{R}]")
    check(L + 'VAT: 15 digits, total as × 10ⁿ', got == ['999.999.999.999.999', '1,24 × 10¹⁵ €'], got)
    # Graph: functions of up to 120 characters; the view stays where numbers are precise
    got = await p.evaluate("(()=>{switchMode('graph');graphKey('clear');for(let i=0;i<100;i++){graphKey('x');graphKey('+')}graph.view={cx:1e15,cy:0,ux:1e9,uy:40};drawGraph();return [graph.fns[graph.active].length,graph.view.cx,graph.view.ux]})()")
    check(L + 'Graph: 120 characters, view limited', got[0] <= 120 and got[1] == 1e12 and got[2] <= 0.1, got)
    await p.evaluate("graphKey('clear');graph.view=null")
    await p.evaluate("graphKey('x');switchMode('calc');switchMode('graph')")
    st = await p.evaluate("[graph.fns.join('|'), localStorage.getItem('uc-graph')]")
    check(L + 'mode change: Graph goes back to its example', st == ['x^2-2x-3', None], st)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def phone(browser, url, lang, theme, size):
    p = await new_page(browser, url, lang, theme, phone=True, size=size)
    L = f'[phone {size[0]}x{size[1]} {lang} {theme}] '
    for key in ['5', '+', '3']:
        await p.tap(f'.key[data-value="{key}"]')
    await p.tap('.key[data-action="equals"]')
    check(L + 'keypad works', await p.evaluate(R) == '8')
    for m in ['calc', 'sci', 'units', 'currency', 'graph', 'vat', 'pct', 'tip', 'loan', 'savings', 'dates', 'fuel', 'energy', 'kwh', 'net', 'transfer', 'prog', 'numbers', 'factors', 'equation', 'sys2', 'stats', 'hours', 'week', 'compare']:
        # 'sci' is the Calculator with the scientific keys on
        # 'tip' is Percent's tip, the kind with the most fields
        await p.evaluate("switchMode('calc');if(!sciMode)toggleSci()" if m == 'sci' else "switchMode('pct');setToolKind('pct','tip')" if m == 'tip'
                         else "switchMode('loan');setToolKind('loan','savings')" if m == 'savings'
                         else "switchMode('numbers');setToolKind('numbers','factors')" if m == 'factors'
                         else "switchMode('hours');setToolKind('hours','sum')" if m == 'week'
                         else "switchMode('energy');setToolKind('energy','kwh')" if m == 'kwh'
                         else "switchMode('equation');setToolKind('equation','sys2')" if m == 'sys2'
                         else "switchMode('prog');progHex.value='DEADBEEFCAFE';progHex.dispatchEvent(new Event('input',{bubbles:true}))" if m == 'prog'
                         else "switchMode('stats');for(const v of ['12','1234,75','-3','15,5','9']){statX.value=v;statX.dispatchEvent(new Event('input',{bubbles:true}));statAdd()}" if m == 'stats'
                         else "switchMode('net');setToolKind('net','subnet');for(const[k,v] of [['netIp','10.0.0.5'],['netPrefix','16']]){const i=document.getElementById(k);i.value=v;i.dispatchEvent(new Event('input',{bubbles:true}))}" if m == 'net'
                         else "switchMode('transfer');setToolKind('transfer','time');for(const[k,v] of [['xfSize','1250'],['xfSpeed','1000'],['xfLoss','10']]){const i=document.getElementById(k);i.value=v;i.dispatchEvent(new Event('input',{bubbles:true}))}" if m == 'transfer' else f"switchMode('{m}')")
        await p.wait_for_timeout(200)
        # compared with the real screen size: a phone browser widens the page to fit content that is too wide
        fits = await p.evaluate("""([vw,vh])=>{const scroll=document.documentElement.classList.contains('page-scroll');
            const out=[...document.querySelectorAll('.app-shell *')].filter(e=>{const r=e.getBoundingClientRect();
              return r.width&&r.height&&getComputedStyle(e).visibility!=='hidden'&&(r.right>vw+1||(!scroll&&r.bottom>vh+1))&&!e.closest('#modeTabs,#historyPanel,.modal')});
            return out.slice(0,3).map(e=>e.className||e.tagName)}""", list(size))
        check(L + f'{m}: nothing outside the screen', not fits, fits)
        if size[0] > size[1] and size[1] <= 500:
            st = await p.evaluate("[document.documentElement.classList.contains('landscape'), document.documentElement.dataset.fitOver]")
            check(L + f'{m}: landscape layout fits without scrolling', st == [True, '0'], st)
            gap = await p.evaluate("innerHeight-document.querySelector('.app-footer').getBoundingClientRect().bottom")
            check(L + f'{m}: sideways the card reaches the bottom (no empty strip)', gap <= 14, gap)
        if m == 'stats':
            cut = await p.evaluate("[...document.querySelectorAll('#statDetails strong,#statDetails span')].filter(s=>s.offsetParent&&s.scrollWidth>s.clientWidth+1).map(s=>s.textContent)")
            check(L + 'stats: no detail is cut off', not cut, cut)
        if m == 'net':
            cut = await p.evaluate("[...document.querySelectorAll('#netDetails strong')].filter(s=>s.offsetParent&&s.scrollWidth>s.clientWidth+1).map(s=>s.textContent)")
            check(L + 'net: no detail value is cut off', not cut, cut)
    width = await p.evaluate('document.documentElement.scrollWidth')
    check(L + 'no sideways scrolling', width <= size[0], width)
    await p.tap('#themeButton')
    menu = await p.evaluate("(()=>{const r=themeMenu.getBoundingClientRect();return [r.top>=0,r.right<=innerWidth+1,r.bottom<=innerHeight+1,themeMenu.scrollHeight>themeMenu.clientHeight]})()")
    check(L + 'theme menu fits on the screen', all(menu[:3]), menu)
    if menu[3]:
        await p.evaluate("themeMenu.scrollTop=themeMenu.scrollHeight")
    last = await p.evaluate('DARK_PRESETS[DARK_PRESETS.length-1]')
    await p.tap(f'[data-theme-pick="{last}"]')
    await p.wait_for_timeout(300)
    check(L + 'last theme in the menu can be picked', await p.evaluate('document.documentElement.dataset.theme') == last)
    # the own theme editor (the menu's last item) fits on the screen
    await p.tap('#themeButton')
    await p.evaluate("themeMenu.scrollTop=themeMenu.scrollHeight")
    await p.tap('[data-theme-pick="custom-dark"]')
    await p.wait_for_timeout(200)
    ed = await p.evaluate("(()=>{const r=themeEditor.getBoundingClientRect(),b=document.querySelector('#themeEditor [data-te-close]').getBoundingClientRect();return [r.left>=0,r.right<=innerWidth+1,r.top>=0,r.bottom<=innerHeight+1,b.top>=0]})()")
    check(L + 'own theme editor fits on the screen', all(ed), ed)
    await p.tap('#themeEditor [data-te-close]')
    check(L + 'own theme editor: × closes it', not await p.evaluate('themeEditorOpen()'))
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def preview_site(browser):
    """The test version (preview branch) is published at /preview/ on the same site: it works from there, is marked
    Preview, and the app at / and the one at /preview/ keep separate offline copies that don't delete each other's files."""
    L = '[preview] '
    folder = Path(tempfile.mkdtemp())
    shutil.copytree(SITE, folder, dirs_exist_ok=True)
    shutil.copytree(SITE, folder / 'preview', dirs_exist_ok=True)
    url = serve(folder)
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    await ctx.add_init_script(SEED % ('en', 'dark'))
    p = await ctx.new_page()
    errors = []
    p.on('pageerror', lambda e: errors.append(str(e)))
    await p.goto(url)
    await p.evaluate("navigator.serviceWorker.ready")
    check(L + 'the app at / has no Preview mark', not await p.evaluate("!!document.querySelector('.preview-badge')"))
    await p.goto(url + 'preview/')
    await p.evaluate("navigator.serviceWorker.ready")
    await p.wait_for_timeout(300)
    got = await p.evaluate("[document.querySelector('.preview-badge')?.textContent,document.title]")
    check(L + 'the version at /preview/ is marked Preview', got[0] == 'Preview' and got[1].endswith('(preview)'), got)
    check(L + 'it calculates', await calc(p, '6*7') == '42')
    await p.evaluate("setLanguage('el')")
    await p.wait_for_timeout(600)
    check(L + 'the mark follows the language', await p.evaluate("document.querySelector('.preview-badge').textContent") == 'Δοκιμαστική')
    keys = lambda name: f"caches.open('{name}').then(c=>c.keys()).then(k=>k.map(r=>new URL(r.url).pathname))"
    await p.wait_for_function(f"{keys('uc-app/preview/')}.then(k=>k.some(u=>u.endsWith('/preview/{LAST_SCRIPT}')))", timeout=5000)
    await p.goto(url)
    await p.wait_for_timeout(800)
    got = await p.evaluate(f"Promise.all([{keys('uc-app')},{keys('uc-app/preview/')}])")
    check(L + 'separate offline copies: / has no /preview/ files, and /preview/ keeps its own',
          any(u == '/' + LAST_SCRIPT for u in got[0]) and not any(u.startswith('/preview/') for u in got[0]) and any(u.endswith('/preview/' + LAST_SCRIPT) for u in got[1]), got)
    check(L + 'no JavaScript errors', not errors, errors)
    await ctx.close()


async def offline(browser):
    """The app opens without internet (sw.js), and still updates: a new version replaces the saved copy."""
    folder = Path(tempfile.mkdtemp())
    shutil.copytree(SITE, folder, dirs_exist_ok=True)
    url = serve(folder)
    ctx = await browser.new_context(viewport={'width': 1280, 'height': 860})
    await ctx.add_init_script(SEED % ('en', 'dark'))
    p = await ctx.new_page()
    errors = []
    p.on('pageerror', lambda e: errors.append(str(e)))
    await p.goto(url)
    await p.evaluate("navigator.serviceWorker.ready")
    await p.wait_for_function("navigator.serviceWorker.controller!==null", timeout=5000)
    saved = "caches.open('uc-app').then(c=>c.keys()).then(k=>k.map(r=>r.url.replace(location.origin,'')))"
    await p.wait_for_function(f"{saved}.then(k=>k.some(u=>u.includes('{LAST_SCRIPT}')))", timeout=5000)

    async def works(want_version):
        await p.wait_for_timeout(300)
        footer = await p.inner_text('.app-footer')
        r = await calc(p, '6*7')
        return ('v' + want_version) in footer and r == '42'

    await ctx.set_offline(True)
    await p.reload()
    check('offline: the app opens and calculates', await works(VERSION))
    await ctx.set_offline(False)

    # A new version on the server: the next load (online) shows it, and the old version's files are deleted.
    html = (folder / 'index.html').read_text().replace(f'?v={VERSION}"', '?v=9.9.9"').replace(f'>v{VERSION}<', '>v9.9.9<')
    (folder / 'index.html').write_text(html)
    for js in SCRIPTS:  # VERSION is in core.js, or in app.js (written VERSION="...") in a built site
        (folder / js).write_text(re.sub(r'VERSION=([\'"])' + re.escape(VERSION) + r'\1', 'VERSION="9.9.9"', (folder / js).read_text()))
    # an app left open (a phone in the background) updates when it comes back to the screen
    await p.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    await p.wait_for_function("document.querySelector('#footerVersion').textContent==='v9.9.9'", timeout=5000)
    check('offline: an app left open updates when it comes back to the screen', await works('9.9.9'))
    await p.evaluate("window.__stayed=1;document.dispatchEvent(new Event('visibilitychange'))")
    await p.wait_for_timeout(800)
    check('offline: no reload when the version is current', await p.evaluate("window.__stayed===1&&lastVersionCheck>0"))
    await p.reload()
    check('offline: a new version shows on the next load', await works('9.9.9'))
    await p.wait_for_timeout(500)
    keys = await p.evaluate(saved)
    check('offline: old versions are removed from the saved copy',
          not any(f'v={VERSION}' in k for k in keys) and any('v=9.9.9' in k for k in keys), keys)
    await ctx.set_offline(True)
    await p.reload()
    check('offline: the new version opens offline too', await works('9.9.9'))
    check('offline: no JavaScript errors', not errors, errors)
    await ctx.close()
    shutil.rmtree(folder, ignore_errors=True)


async def cloudflare_check(browser):
    """Cloudflare's human check (calc.kampaxis.com) when its cookie has run out: the page answers 403 with the check
    (header cf-mitigated). sw.js shows the check, not the saved older copy, and never saves Cloudflare's /cdn-cgi/ files;
    once the check passes, the new version opens without Ctrl+Shift+R."""
    folder = Path(tempfile.mkdtemp())
    shutil.copytree(SITE, folder, dirs_exist_ok=True)
    state = {'check': False}
    check_page = b'<!DOCTYPE html><title>Just a moment...</title><script src="/cdn-cgi/challenge-platform/check.js"></script>'

    class Cloudflare(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            path = self.path.split('?')[0]
            if path.startswith('/cdn-cgi/'):
                body = b'window.__check=1'
                self.send_response(200)
                self.send_header('Content-Type', 'text/javascript')
            elif state['check'] and path in ('/', '/index.html'):
                body = check_page
                self.send_response(403)
                self.send_header('cf-mitigated', 'challenge')
                self.send_header('Content-Type', 'text/html; charset=UTF-8')
            else:
                return super().do_GET()
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    server = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Cloudflare, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_address[1]}/'
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    await ctx.add_init_script(SEED % ('en', 'dark'))
    p = await ctx.new_page()
    await p.goto(url)
    await p.evaluate("navigator.serviceWorker.ready")
    await p.wait_for_function("navigator.serviceWorker.controller!==null", timeout=5000)
    saved = "caches.open('uc-app').then(c=>c.keys()).then(k=>k.map(r=>r.url.replace(location.origin,'')))"
    await p.wait_for_function(f"{saved}.then(k=>k.some(u=>u.includes('{LAST_SCRIPT}')))", timeout=5000)

    # a new version on the server, and Cloudflare's check in front of it
    html = (folder / 'index.html').read_text().replace(f'?v={VERSION}"', '?v=9.9.9"').replace(f'>v{VERSION}<', '>v9.9.9<')
    (folder / 'index.html').write_text(html)
    for js in SCRIPTS:
        (folder / js).write_text(re.sub(r'VERSION=([\'"])' + re.escape(VERSION) + r'\1', 'VERSION="9.9.9"', (folder / js).read_text()))
    state['check'] = True
    await p.reload()
    await p.wait_for_timeout(500)
    got = await p.evaluate("[document.title,window.__check,!!document.querySelector('#footerVersion')]")
    check('cloudflare: its check is shown, not the saved older copy', got == ['Just a moment...', 1, False], got)
    await p.goto('about:blank')
    await p.goto(url)
    await p.wait_for_timeout(500)
    got = await p.evaluate("[document.title,window.__check]")
    check('cloudflare: the check is shown again on the next visit (its files run from Cloudflare)', got == ['Just a moment...', 1], got)
    keys = await p.evaluate(saved)
    check('cloudflare: the check page and /cdn-cgi/ files are never saved',
          not any('/cdn-cgi/' in k for k in keys) and any(f'v={VERSION}' in k for k in keys), keys)
    # the check passed: the next load is the new version
    state['check'] = False
    await p.reload()
    await p.wait_for_function("document.querySelector('#footerVersion')?.textContent==='v9.9.9'", timeout=5000)
    check('cloudflare: after the check the new version opens', True)
    await ctx.set_offline(True)
    await p.reload()
    await p.wait_for_timeout(300)
    check('cloudflare: offline still opens the saved app', await p.evaluate("document.querySelector('#footerVersion')?.textContent") == 'v9.9.9')
    await ctx.close()
    server.shutdown()
    shutil.rmtree(folder, ignore_errors=True)


async def currency_offline(browser, url):
    """No internet: Currency still converts, with the rates shipped with the app, and says it's offline."""
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    await ctx.add_init_script(SEED % ('en', 'dark'))
    await ctx.route('https://api.frankfurter.dev/**', lambda r: r.abort())
    p = await ctx.new_page()
    await p.goto(url)
    await p.evaluate("switchMode('currency')")
    await p.wait_for_function("!rateInfo.classList.contains('loading')")
    for k in ['1', '0']:
        await p.tap(f'.key[data-value="{k}"]')
    st = await p.evaluate("[unitValueTo.value!=='0',rateInfo.textContent.includes('offline'),unitTo.previousElementSibling.textContent]")
    check('Currency offline: converts with the shipped rates and says offline', st == [True, True, 'USD · US dollar'], st)
    await ctx.unroute('https://api.frankfurter.dev/**')
    await ctx.route('https://api.frankfurter.dev/**', lambda r: r.fulfill(status=200, content_type='application/json', body=RATES_JSON.replace('2026-10-09', '2026-10-10'),
                                                                          headers={'Access-Control-Allow-Origin': '*'}))
    await p.evaluate("switchMode('calc');rates.checked=0;document.dispatchEvent(new Event('visibilitychange'))")
    await p.wait_for_function("JSON.parse(localStorage.getItem('uc-rates')||'{}').date==='2026-10-10'", timeout=5000)
    check('Currency: back online, new rates are saved in the background on any tab', True)
    await ctx.close()


async def own_themes(browser, url):
    """Own themes: made from a background and an accent, the editor, Match device with a light and a dark theme."""
    L = '[own themes] '
    p = await new_page(browser, url, 'en', 'dark')
    T = 'document.documentElement.dataset.theme'
    var = "getComputedStyle(document.documentElement).getPropertyValue('%s').trim()"
    await p.keyboard.type('12')
    await p.click('#themeButton')
    check(L + 'own themes not made yet read "Custom…"', await p.locator('[data-theme-pick="custom-dark"]').inner_text() == 'Custom…'
          and await p.locator('[data-theme-edit]').count() == 0)
    await p.click('[data-theme-pick="custom-dark"]')
    check(L + 'tapping it opens the editor and shows it live', await p.evaluate("themeEditorOpen()&&!themeMenuOpen()") and await p.evaluate(T) == 'custom-dark')
    check(L + 'it starts from the colours of the theme in use', await p.evaluate("[themeDraft.bg,themeDraft.accent]") == ['#070a0f', '#6ea8fe'])
    check(L + 'no Save or Cancel buttons, only ×', await p.locator('#themeEditor button:not(.te-sw)').count() == 1)
    await p.click('[data-te-row="accent"] [data-te-colour="#ff4fa3"]')
    await p.wait_for_timeout(50)
    check(L + 'a swatch recolours the app at once', await p.evaluate(var % '--accent') == '#ff4fa3')
    await p.keyboard.press('5')
    check(L + 'keys go to the editor, not the calculator', await p.evaluate(R) == '12')
    # any colour: three sliders of the app's own; dragging one recolours the app, a code can be typed, Esc goes back
    await p.click('[data-te-any=accent]')
    r = await p.evaluate("(()=>{const r=document.querySelector('[data-te-slide=h]').getBoundingClientRect();return [r.x,r.y+r.height/2,r.width]})()")
    await p.mouse.move(r[0] + r[2] * .9, r[1])
    await p.mouse.down()
    await p.mouse.move(r[0] + r[2] / 2, r[1], steps=4)
    await p.wait_for_timeout(50)
    st = await p.evaluate("[Math.round(rgbHsl(hexRgb(themeDraft.accent))[0]),themeEditorOpen(),document.querySelector('.te-hex').value===themeDraft.accent]")
    accent = await p.evaluate(var % '--accent')
    await p.mouse.up()
    check(L + 'any colour: dragging the hue to the middle makes it cyan, live', abs(st[0] - 180) < 3 and st[1:] == [True, True] and accent != '#ff4fa3', [st, accent])
    await p.fill('.te-hex', '22cc66')
    st = await p.evaluate("[themeDraft.accent,Math.round(themeMix.h),+document.querySelector('[data-te-slide=h]').value]")
    check(L + 'any colour: a typed code moves the sliders', st == ['#22cc66', 144, 144], st)
    await p.keyboard.press('Escape')
    st = await p.evaluate("[themeEditorOpen(),!!document.querySelector('.te-mix'),document.querySelector('[data-te-any=accent]').classList.contains('on')]")
    check(L + 'any colour: Esc goes back to the swatches, its own is ringed', st == [True, False, True], st)
    await p.keyboard.press('Escape')
    st = await p.evaluate("[themeEditorOpen(),theme,document.documentElement.dataset.theme,JSON.parse(localStorage.getItem('uc-custom-themes')).dark.accent]")
    check(L + 'Esc closes and keeps the colours', st == [False, 'custom-dark', 'custom-dark', '#22cc66'], st)
    await p.click('#themeButton')
    await p.click('[data-theme-edit="dark"]')
    recent = await p.evaluate("[...document.querySelectorAll('[data-te-recent]')].map(b=>[b.style.getPropertyValue('--b'),b.style.getPropertyValue('--c'),b.getAttribute('aria-checked')])")
    check(L + 'Recent has the new colours and where you started', recent == [['#070a0f', '#22cc66', 'true'], ['#070a0f', '#6ea8fe', 'false']], recent)
    await p.click('[data-te-recent="1"]')
    await p.wait_for_timeout(50)
    check(L + 'a Recent pair brings those colours back', await p.evaluate("[themeDraft.bg,themeDraft.accent]") == ['#070a0f', '#6ea8fe']
          and await p.evaluate(var % '--accent') == '#6ea8fe')
    await p.click('[data-te-row="bg"] [data-te-colour="#1c1030"]')
    await p.click('[data-te-row="accent"] [data-te-colour="#a3e635"]')
    await p.mouse.click(400, 300)  # outside the panel
    st = await p.evaluate("[themeEditorOpen(),theme,localStorage.getItem('uc-theme'),document.documentElement.dataset.theme,getComputedStyle(document.body).backgroundColor]")
    check(L + 'a tap outside closes it and keeps the own theme', st == [False, 'custom-dark', 'custom-dark', 'custom-dark', 'rgb(36, 25, 54)'], st)  # the page is the card's colour (no card frame)
    check(L + 'Recent keeps at most 8, newest first', await p.evaluate("themeRecent.dark.length<=8&&themeRecent.dark[0].bg==='#1c1030'"))
    accent = await p.evaluate(var % '--accent')
    await p.reload()
    await p.wait_for_timeout(300)
    check(L + 'kept after a reload (the <head> script applies it before the first paint)',
          await p.evaluate(T) == 'custom-dark' and await p.evaluate(var % '--accent') == accent)
    await p.click('#themeButton')
    check(L + 'a made own theme shows its colours, a check and an edit button',
          await p.locator('[data-theme-pick="custom-dark"]').inner_text() == 'Custom\n✓' and await p.locator('[data-theme-edit="dark"]').count() == 1
          and await p.evaluate("getComputedStyle(document.querySelector('[data-theme-pick=custom-dark] .theme-swatch')).backgroundColor") == 'rgb(28, 16, 48)')
    await p.click('[data-theme-edit="dark"]')
    check(L + 'the edit button opens the editor with the saved colours',
          await p.evaluate("[...document.querySelectorAll('#themeEditor [data-te-colour][aria-checked=true]')].map(e=>e.dataset.teColour)") == ['#1c1030', '#a3e635'])
    await p.keyboard.press('ArrowRight')
    check(L + '→ picks the next swatch in the row', await p.evaluate("themeDraft.bg") == '#0c2018')
    await p.evaluate("setLanguage('el')")
    for _ in range(40):  # up to 4 s: the change is slow on a slow computer (GitHub's)
        await p.wait_for_timeout(100)
        st = [await p.locator('#themeEditorTitle').inner_text(), await p.evaluate('themeEditorOpen()')]
        if st[0] == 'Προσαρμοσμένο σκοτεινό θέμα':
            break
    check(L + 'the editor changes language in place', st == ['Προσαρμοσμένο σκοτεινό θέμα', True], st)
    await p.evaluate("setLanguage('en')")
    await p.wait_for_timeout(500)
    # any colour: a background is kept in its group (a white one for a dark theme becomes dark)
    await p.click('[data-te-any=bg]')
    await p.fill('.te-hex', '#ffffff')
    await p.click('[data-te-back]')
    st = await p.evaluate("[themeDraft.bg,relLum(hexRgb(themeDraft.bg))<=0.021,document.querySelector('#themeEditor .te-any').classList.contains('on')]")
    check(L + 'any colour: a dark theme\'s background stays dark', st[1:] == [True, True], st)
    await p.click('#themeEditor [data-te-close]')
    check(L + '× closes it', not await p.evaluate('themeEditorOpen()'))
    # readable whatever is picked: text, muted text, the accent on keys, text on the accent
    bad = await p.evaluate("""(()=>{const bad=[];
      for(const g of ['light','dark'])for(const bg of ['#ffffff','#000000','#ff0000','#ffff00','#0000ff','#808080'])
       for(const a of ['#ffff00','#000000','#ffffff','#808080','#00ff00','#0000ff','#ff4fa3','#3478e5']){
        const v=deriveTheme(g,bg,a),c=k=>hexRgb(v[k]),r=(x,y)=>contrastRatio(c(x),c(y));
        const ok=r('--text','--card')>=7&&r('--text','--key')>=7&&r('--muted','--card')>=4.5&&r('--accent','--card')>=3&&r('--accent','--key')>=3
          &&r('--on-accent','--accent')>=4.5&&['--series2','--series3'].every(s=>r(s,'--card')>=3)&&(g==='dark')===(relLum(c('--bg'))<0.2);
        if(!ok)bad.push([g,bg,a]);}
      return bad})()""")
    check(L + 'every derived theme is readable', not bad, bad[:5])
    # Match device: on keeps the theme in use as its group's choice; then one light and one dark theme
    await p.click('#themeButton')
    await p.click('[data-theme-auto]')
    await p.wait_for_timeout(650)
    st = await p.evaluate("[theme,themePair.dark,themeMenuOpen(),document.querySelector('[data-theme-auto]').getAttribute('aria-checked')]")
    check(L + 'Match device on: the own theme becomes the dark one, the menu stays open', st == ['auto', 'custom-dark', True, 'true'], st)
    await p.click('[data-theme-pick="paper"]')
    await p.wait_for_timeout(650)
    checked = await p.evaluate("[...document.querySelectorAll('#themeMenu [data-theme-pick][aria-checked=true]')].map(e=>e.dataset.themePick)")
    check(L + 'with Match device one light and one dark are checked', checked == ['paper', 'custom-dark'] and await p.evaluate('themeMenuOpen()'), checked)
    await p.emulate_media(color_scheme='light')
    for _ in range(30):  # up to 3 s: a slow computer is late
        await p.wait_for_timeout(100)
        if await p.evaluate(T) == 'paper':
            break
    check(L + 'a light device shows the light one', await p.evaluate(T) == 'paper')
    await p.emulate_media(color_scheme='dark')
    for _ in range(30):  # up to 3 s: a slow computer is late
        await p.wait_for_timeout(100)
        if await p.evaluate(T) == 'custom-dark':
            break
    check(L + 'a dark device shows the dark one', await p.evaluate(T) == 'custom-dark')
    await p.reload()
    await p.wait_for_timeout(300)
    check(L + 'Match device kept after a reload', await p.evaluate(T) == 'custom-dark' and await p.evaluate("themePair.light") == 'paper')
    await p.emulate_media(color_scheme='light')
    await p.reload()
    await p.wait_for_timeout(300)
    check(L + 'the <head> script picks the light one on a light device', await p.evaluate(T) == 'paper')
    await p.click('#themeButton')
    await p.click('[data-theme-pick="custom-light"]')
    await p.click('[data-te-row="accent"] [data-te-colour="#ef4444"]')
    await p.keyboard.press('Enter')
    check(L + 'Enter closes; with Match device the own light theme becomes the light one',
          await p.evaluate("[theme,themePair.light,document.documentElement.dataset.theme,document.querySelector('#themeButton').dataset.icon]") == ['auto', 'custom-light', 'custom-light', 'sun'])
    await p.click('#themeButton')
    await p.click('[data-theme-auto]')
    await p.wait_for_timeout(100)
    check(L + 'Match device off: the theme on screen stays', await p.evaluate("[theme,document.documentElement.dataset.theme]") == ['custom-light', 'custom-light'])
    # broken or old saved values fall back safely
    for saved, pair, expect in [('custom-light', None, 'light'), ('auto', '{"light":"black","dark":"paper"}', 'light'), ('nonsense', None, 'dark')]:
        await p.evaluate(f"localStorage.removeItem('uc-custom-themes');localStorage.setItem('uc-theme','{saved}');" +
                         (f"localStorage.setItem('uc-theme-pair','{pair}')" if pair else "localStorage.removeItem('uc-theme-pair')"))
        await p.reload()
        await p.wait_for_timeout(200)
        check(L + f'saved theme {saved} {pair or ""} falls back to {expect}', await p.evaluate(T) == expect and await p.evaluate("resolvedTheme()") == expect)
    # the menu stays open while its switch and the other slot change (colours that stay the same re-draw it at once)
    await p.emulate_media(color_scheme='dark')
    await p.evaluate("localStorage.clear();localStorage.setItem('uc-defaults','1');localStorage.setItem('uc-lang','en');localStorage.setItem('uc-theme','dark')")
    await p.reload()
    await p.wait_for_timeout(200)
    await p.click('#themeButton')
    states = []
    for sel in ['[data-theme-auto]', '[data-theme-pick="paper"]', '[data-theme-auto]', '[data-theme-auto]']:
        await p.click(sel)
        await p.wait_for_timeout(50)
        states.append(await p.evaluate("[themeMenuOpen(),theme,document.documentElement.dataset.theme]"))
    check(L + 'Match device switch and the other slot keep the menu open', states == [[True, 'auto', 'dark'], [True, 'auto', 'dark'], [True, 'dark', 'dark'], [True, 'auto', 'dark']], states)
    await p.click('#calculatorDisplay')
    check(L + 'a click outside still closes the menu', not await p.evaluate('themeMenuOpen()'))
    await p.emulate_media(color_scheme='light')
    # the removed ready-made themes (0.14.2) become the own theme, with the same colours
    for saved, pair, custom, expect in [
            ('sky', None, None, {'theme': 'custom-light', 'shown': 'custom-light', 'bg': '#eef6fb', 'recent': []}),
            ('auto', '{"light":"rose","dark":"ocean"}', None, {'theme': 'auto', 'pair': ['custom-light', 'custom-dark'], 'shown': 'custom-light', 'bg': '#fbf1f3'}),
            ('ember', '{"light":"rose","dark":"dark"}', '{"dark":{"bg":"#1c1030","accent":"#a3e635"}}',
             {'theme': 'custom-dark', 'shown': 'custom-dark', 'bg': '#120c08', 'recent': ['#120c08', '#1c1030'], 'lightRecent': ['#fbf1f3'], 'pair': ['light', 'dark']})]:
        await p.evaluate("localStorage.clear();localStorage.setItem('uc-defaults','1');localStorage.setItem('uc-lang','en');" +
                         f"localStorage.setItem('uc-theme','{saved}');" + (f"localStorage.setItem('uc-theme-pair','{pair}');" if pair else '') +
                         (f"localStorage.setItem('uc-custom-themes','{custom}');" if custom else ''))
        await p.reload()
        await p.wait_for_timeout(200)
        got = await p.evaluate("""({theme,shown:document.documentElement.dataset.theme,pair:[themePair.light,themePair.dark],
          bg:getComputedStyle(document.documentElement).getPropertyValue('--bg').trim(),saved:localStorage.getItem('uc-theme'),
          recent:themeRecent.dark.map(r=>r.bg),lightRecent:themeRecent.light.map(r=>r.bg)})""")
        ok = all(got[k] == v for k, v in expect.items()) and got['saved'] == expect['theme']
        check(L + f'removed theme {saved} {pair or ""} becomes the own theme', ok, got)
        await p.reload()
        await p.wait_for_timeout(200)
        check(L + f'removed theme {saved}: the same after another reload', await p.evaluate(T) == expect['shown'])
    await p.click('#themeButton')
    check(L + 'the menu has Match device, 2 + Custom light, 2 + Custom dark', await p.locator('#themeMenu .theme-option').count() == 7)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def icons(browser, url):
    """The icons: every file the manifest and the page name loads, and they match tools/make-icons.py (the one drawing)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('make_icons', ROOT / 'tools/make-icons.py')
    mk = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mk)
    html = (PUBLIC / 'index.html').read_text()
    check('[icons] icon.svg and favicon.svg are what tools/make-icons.py draws',
          (PUBLIC / 'icon.svg').read_text() == mk.ICON and (PUBLIC / 'favicon.svg').read_text() == mk.FAVICON)
    check('[icons] the logo by the title is what tools/make-icons.py draws', mk.LOGO in html)
    p = await new_page(browser, url, 'en', 'dark')
    st = await p.evaluate("""(async()=>{const m=await (await fetch('manifest.webmanifest')).json();
      const srcs=[...m.icons.map(i=>i.src),document.querySelector('link[rel=icon]').getAttribute('href'),document.querySelector('link[rel=apple-touch-icon]').getAttribute('href')];
      const ok=await Promise.all(srcs.map(s=>fetch(s).then(r=>r.ok).catch(()=>false)));
      return {srcs,ok,purposes:m.icons.map(i=>i.purpose)}})()""")
    check('[icons] every icon in the manifest and the page loads', all(st['ok']), st)
    check('[icons] the manifest has any, maskable and monochrome icons', {'any', 'maskable', 'monochrome'} <= set(st['purposes']), st['purposes'])
    shown = await p.evaluate("[...document.querySelectorAll('.brand-mark .bm-curve,.brand-mark .bm-dot')].map(e=>getComputedStyle(e).stroke+'|'+getComputedStyle(e).fill)")
    check('[icons] the logo by the title takes the theme\'s colours', len(shown) == 2 and 'rgb(110, 168, 254)' in shown[0], shown)
    # tab icons: drawn, not symbol characters (iPhone drew ↔ ◷ tiny and low); € % $ and x= are letters
    await p.evaluate("openModes()")
    tabs = await p.evaluate("""[...document.querySelectorAll('#modesList .mode-pick')].map(b=>{const i=b.querySelector('.mode-pick-icon'),r=i.getBoundingClientRect();
      return {m:b.dataset.mode,svg:!!i.querySelector('svg'),text:i.textContent.trim(),w:Math.round(r.width),h:Math.round(r.height)}})""")
    await p.evaluate("closeModes()")
    drawn = [x for x in tabs if x['svg']]
    check('[icons] tab icons are drawn, except the letters € % $ and Equations\' x= (written in the name\'s font)',
          {x['m'] for x in tabs if not x['svg']} == {'vat', 'pct', 'currency', 'equation'} and len(drawn) == len(tabs) - 4, tabs)
    check('[icons] drawn tab icons are all the same size', len({(x['w'], x['h']) for x in drawn}) == 1, drawn)
    check('[icons] no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def no_fuel_log(browser, url):
    """The fuel log was removed: no save/list buttons in Fuel, and entries saved by older versions are cleared."""
    p = await new_page(browser, url, 'en', 'dark')
    await p.evaluate("localStorage.setItem('uc-fuel-log','[{\"d\":1,\"c\":1,\"p\":1}]')")
    await p.reload()
    await p.wait_for_timeout(200)
    await p.evaluate("switchMode('fuel')")
    await p.wait_for_timeout(100)
    got = await p.evaluate("[document.querySelectorAll('#fuelSaveButton,#fuelLogButton,.fuel-btn').length,localStorage.getItem('uc-fuel-log')]")
    check('[fuel] no fuel log buttons, old saved entries cleared', got == [0, None], got)
    check('[fuel] no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def tool_charts(browser, url, phone):
    """The tool charts: Fuel's what-if grid, VAT at every Greek rate, Energy per period, a loan year by year."""
    L = '[charts%s] ' % (' phone' if phone else '')
    p = await new_page(browser, url, 'en', 'dark', phone=phone)
    async def fill(m, fields, kind=None):
        await p.evaluate(f"switchMode('{m}')")
        if kind:
            await p.evaluate(f"setToolKind('loan','{kind}')")
        for fid, v in fields:
            await p.evaluate(f"(()=>{{const e=document.getElementById('{fid}');e.value='{v}';e.dispatchEvent(new Event('input',{{bubbles:true}}))}})()")
        await p.evaluate("showToolChart()")
        await p.wait_for_timeout(150)
        fits = await p.evaluate("(()=>{const c=document.querySelector('#howModal .modal-card');return c.scrollWidth<=c.clientWidth+1})()")
        check(L + f'{m} {kind or ""}: nothing sticks out sideways', fits)
    await fill('fuel', [['fuelD', '70'], ['fuelC', '4,5'], ['fuelP', '2,3']])
    got = await p.evaluate("[[...document.querySelectorAll('#howContent .what-if td')].map(t=>t.textContent),document.querySelector('#howContent .what-if td.me').textContent,document.querySelector('#result').textContent,document.querySelector('#toolChartLegend').textContent]")
    check(L + 'fuel: 3 × 3 grid, the middle is the result', len(got[0]) == 9 and got[0][4] == got[1] == got[2] == '7,25 €' and got[0][0] == '6,16 €' and got[0][8] == '8,40 €', got)
    check(L + 'fuel: return trip and per 100 km', '14,49 €' in got[3] and '10,35 €' in got[3], got[3])
    await p.evaluate("closeHow()")
    await fill('vat', [['amount', '100']])
    got = await p.evaluate("[...document.querySelectorAll('#toolChartBody .crow')].map(r=>r.querySelector('.cl').textContent+'='+r.querySelector('.cv').firstChild.textContent+(r.classList.contains('hl')?'*':''))")
    check(L + 'vat: the amount at 24, 13 and 6%, the rate typed highlighted', got == ['24%=124,00 €*', '13%=113,00 €', '6%=106,00 €'], got)
    await p.evaluate("closeHow()")
    await p.evaluate("(()=>{const e=document.getElementById('vatRate');e.value='17';e.dispatchEvent(new Event('input',{bubbles:true}))})()")
    await p.evaluate("showToolChart()")
    await p.wait_for_timeout(150)
    got = await p.evaluate("[...document.querySelectorAll('#toolChartBody .crow .cl')].map(r=>r.textContent)")
    check(L + 'vat: another rate typed is added in its place', got == ['24%', '17%', '13%', '6%'], got)
    await p.evaluate("closeHow()")
    await fill('energy', [['energyP', '2000'], ['energyH', '3'], ['energyD', '30'], ['energyR', '0,15']])
    got = await p.evaluate("[...document.querySelectorAll('#toolChartBody .crow')].map(r=>r.querySelector('.cl').textContent+'='+r.querySelector('.cv').textContent+(r.classList.contains('hl')?'*':''))")
    check(L + 'energy: hour, day, month (the days typed) and year with kWh',
          got == ['Hour=0,30 €2 kWh', 'Day=0,90 €6 kWh', 'Month=27,00 €180 kWh*', 'Year=328,50 €2.190 kWh'], got)
    await p.evaluate("closeHow()")
    # Energy from kWh: kWh × price, exact, in cents; no chart (nothing over time); History keeps the kind
    await p.evaluate("setToolKind('energy','kwh')")
    got = await p.evaluate("[...document.querySelectorAll('#toolPanel input[data-tool-input]')].map(i=>i.id+'='+i.value)")
    check(L + 'energy from kWh: two empty fields, kWh and price', got == ['energyK=', 'energyR='], got)
    for fid, v in [['energyK', '123,456'], ['energyR', '0,1234']]:
        await p.evaluate(f"(()=>{{const e=document.getElementById('{fid}');e.value='{v}';e.dispatchEvent(new Event('input',{{bubbles:true}}))}})()")
    got = await p.evaluate("[document.querySelector('#result').textContent,toolResult.detail,toolChartAvailable(),toolResult.how.steps.length]")
    check(L + 'energy from kWh: 123,456 kWh × 0,1234 €/kWh = 15,23 €, no chart', got == ['15,23 €', '123,456 kWh × 0,1234 €/kWh', False, 1], got)
    await p.evaluate("recordModeHistory();setToolKind('energy','device');restoreModeEntry(modeHistory('energy')[0])")
    got = await p.evaluate("[toolKind.energy,document.getElementById('energyK')?.value,document.querySelector('#result').textContent]")
    check(L + 'energy from kWh: History brings back the kind and its numbers', got == ['kwh', '123,456', '15,23 €'], got)
    await p.evaluate("setToolKind('energy','device')")
    for kind, fields, total in [('loan', [['loanAmount', '20000'], ['loanRate', '5'], ['loanYears', '5']], 2645.20),
                                ('payoff', [['payAmount', '10000'], ['payRate', '5'], ['payMonthly', '300']], 788.72)]:
        await fill('loan', fields, kind)
        got = await p.evaluate("[...document.querySelectorAll('#toolChartBody .crow .cv')].map(v=>v.firstChild.textContent)")
        cents = sum(int(x.replace(' €', '').replace('.', '').replace(',', '')) for x in got)
        check(L + f'{kind}: a row per year, the interest adds up to the total', len(got) == (5 if kind == 'loan' else 3) and cents == round(total * 100), [got, cents])
        await p.evaluate("closeHow()")
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def field_limits(browser, url, phone):
    """Number fields: thousands dots, pasted numbers, sensible tops (refused, the label says how far) and no − where it makes no sense."""
    L = '[fields%s] ' % (' phone' if phone else '')
    p = await new_page(browser, url, 'en', 'dark', phone=phone)
    keys = lambda fid, ks: p.evaluate(f"(()=>{{setActiveToolInput(document.getElementById('{fid}'));for(const k of {list(ks)!r})toolKeyInput(k)}})()")
    val = lambda fid: p.evaluate(f"document.getElementById('{fid}').value")
    await p.evaluate("switchMode('fuel')")
    await keys('fuelD', '10000')
    await keys('fuelC', '5')
    await keys('fuelP', '2')
    check(L + 'fuel: 10000 shows 10.000 and still counts as ten thousand', [await val('fuelD'), await p.evaluate(R)] == ['10.000', '1.000,00 €'], [await val('fuelD'), await p.evaluate(R)])
    await keys('fuelD', ['backspace'])
    check(L + 'fuel: ⌫ takes the last digit, the dots follow', await val('fuelD') == '1.000', await val('fuelD'))
    await keys('fuelC', ['backspace', '1', '0', '1'])
    check(L + 'fuel: consumption stops at 100 L/100 km', await val('fuelC') == '10', await val('fuelC'))
    await keys('fuelP', ['-'])
    check(L + 'fuel: no − for a price', await val('fuelP') == '2', await val('fuelP'))
    await p.evaluate("switchMode('vat')")
    await keys('vatRate', ['backspace', 'backspace', '5', '1'])
    got = await p.evaluate("[document.getElementById('vatRate').value,document.getElementById('vatRate').closest('.tool-field').querySelector('span').textContent]")
    check(L + 'VAT: the rate stops at 50%, the label says so', got == ['5', 'Up to 50%'], got)
    await p.wait_for_timeout(2000)
    got = await p.evaluate("document.getElementById('vatRate').closest('.tool-field').querySelector('span').textContent")
    check(L + 'VAT: the label comes back', got == 'VAT %' or 'VAT' in got, got)
    await keys('amount', ['-', '1', '2', '3', '4', ',', '5'])
    check(L + 'VAT: the amount may be negative, grouped', await val('amount') == '-1.234,5', await val('amount'))
    await p.evaluate("switchMode('energy')")
    await keys('energyH', '25')
    check(L + 'energy: at most 24 hours a day', await val('energyH') == '2', await val('energyH'))
    await p.evaluate("switchMode('loan')")
    await p.evaluate("setToolKind('loan','loan')")
    await keys('loanRate', '60')
    await keys('loanYears', '101')
    check(L + 'interest: rate up to 50%, years up to 100', [await val('loanRate'), await val('loanYears')] == ['6', '10'], [await val('loanRate'), await val('loanYears')])
    if not phone:
        # pasted on a computer: dots either way
        for text, want in [('12.5', '12,5'), ('1.234,5', '1.234,5'), ('1234567', '1.234.567'), ('1.234.567', '1.234.567')]:
            await p.evaluate("(()=>{const e=document.getElementById('loanAmount');e.value='';e.focus()})()")
            await p.evaluate(f"(()=>{{const e=document.getElementById('loanAmount');e.value={text!r};e.dispatchEvent(new InputEvent('input',{{bubbles:true,inputType:'insertFromPaste'}}))}})()")
            check(L + f'paste {text}', await val('loanAmount') == want, await val('loanAmount'))
    await p.evaluate("switchMode('net')")
    await p.evaluate("setToolKind('net','hosts')")
    await keys('netHosts', '1000')
    check(L + 'subnet: 1.000 hosts reads as a thousand', [await val('netHosts'), await p.evaluate(R)] == ['1.000', '/22'], [await val('netHosts'), await p.evaluate(R)])
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def screen_reader(browser, url):
    """Screen readers: symbol keys have spoken names in the language on screen, the language button says the language,
    chart bars are hidden from them, and a refused limit is announced."""
    L = '[screen reader] '
    p = await new_page(browser, url, 'en', 'dark')
    names = "Object.fromEntries([...document.querySelectorAll('#keypad button')].map(b=>[b.textContent.trim(),b.getAttribute('aria-label')]))"
    got = await p.evaluate(names)
    check(L + 'calculator: + − × ÷ = % , have names', [got.get(k) for k in ['+', '−', '×', '÷', '=', '%', ',']] == ['Plus', 'Minus', 'Times', 'Divided by', 'Equals', 'Percent', 'Decimal comma'], got)
    back = await p.evaluate("document.querySelector('#keypad [data-action=backspace]').getAttribute('aria-label')")
    check(L + 'calculator: ⌫ keeps its own name', back == 'Delete', back)
    check(L + 'language button says the language', await p.evaluate("langButton.getAttribute('aria-label')") == 'Language: English')
    await p.evaluate("setLanguage('el')")
    await p.wait_for_timeout(600)
    got = await p.evaluate(names)
    check(L + 'names follow a language switch', got.get('+') == 'Συν' and got.get('=') == 'Ίσον', got)
    check(L + 'language button in Greek', await p.evaluate("langButton.getAttribute('aria-label')") == 'Γλώσσα: Ελληνικά')
    await p.evaluate("setLanguage('en')")
    await p.wait_for_timeout(600)
    await p.evaluate("switchMode('graph')")
    await p.wait_for_timeout(100)
    got = await p.evaluate(names)
    check(L + 'graph keys: √, x², π, |x|, ( ) named', [got.get(k) for k in ['√', 'x²', 'π', '|x|', '( )']] == ['Square root', 'x squared', 'Pi', 'Absolute value', 'Parentheses'], got)
    await p.evaluate("switchMode('vat')")
    await p.wait_for_timeout(100)
    check(L + 'tools: the , key is named', (await p.evaluate(names)).get(',') == 'Decimal comma')
    await p.evaluate("(()=>{const e=document.getElementById('amount');e.value='100';e.dispatchEvent(new Event('input',{bubbles:true}));showToolChart()})()")
    await p.wait_for_timeout(150)
    check(L + 'chart bars are hidden from screen readers', await p.evaluate("[...document.querySelectorAll('.cbar')].every(b=>b.getAttribute('aria-hidden')==='true')"))
    await p.evaluate("closeHow();setActiveToolInput(document.getElementById('vatRate'));for(const k of ['backspace','backspace','9','9'])toolKeyInput(k)")
    await p.wait_for_function("document.getElementById('srNote')?.textContent", timeout=3000)
    check(L + 'a refused limit is announced', await p.evaluate("document.getElementById('srNote')?.textContent") == 'Up to 50%')
    check(L + 'the Tips link has a drawn icon, not ?', await p.evaluate("!!document.querySelector('#helpButton svg.help-link-icon')&&!document.querySelector('#helpButton').textContent.includes('?')"))
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()



async def upright_small_phones(browser, url):
    """Small phones held upright (old iPhone SE 320×568, small Android 360×640), filled in: every tab fits without the
    page scrolling (Scientific only from 360×640: its ten rows of keys don't fit 320×568), nothing sticks out, no label
    is cut (kind switches included), and keys stay at least 30px tall."""
    fill = {'vat': [['amount', '1234567,89']], 'pct': [['pctOfRate', '12,5'], ['pctOfNum', '1234567,89'], ['pctPrice', '1250'], ['pctOff', '25']], 'fuel': [['fuelD', '1250'], ['fuelC', '6,5'], ['fuelP', '1,85']],
            'energy': [['energyP', '2000'], ['energyH', '3'], ['energyD', '30'], ['energyR', '0,15'], ['energyK', '1234567,89']], 'loan': [['loanAmount', '250000'], ['loanRate', '4'], ['loanYears', '30']],
            'net': [['netIp', '192.168.100.100'], ['netPrefix', '26']], 'dates': [['dateTo', '2027-03-15']],
            'transfer': [['xfSize', '1250'], ['xfSpeed', '1000'], ['xfTime', '90'], ['xfLoss', '10']],
            'hours': [['hrFrom', '22:45'], ['hrTo', '07:20'], ['hrBreak', '30'], ['hrPay', '12,75'], ['hrMon', '10:45'], ['hrWed', '12:30'], ['hrSun', '8:00']],
            'compare': [['cmpP1', '12,49'], ['cmpW1', '1500'], ['cmpV1', '1500'], ['cmpN1', '1000'], ['cmpP2', '113,89'], ['cmpW2', '12500'], ['cmpV2', '12500'], ['cmpN2', '12'], ['cmpP3', '10'], ['cmpW3', '850'], ['cmpV3', '750'], ['cmpN3', '24']],
            'numbers': [['numA', '123456789012'], ['numB', '987654321'], ['numC', '360'], ['numN', '600851475143']],
            'prog': [['progHex', 'DEADBEEFCAFE']],
            'equation': [['eqA', '1'], ['eqB', '2'], ['eqC', '5'], ['sxA1', '2'], ['sxB1', '1'], ['sxC1', '5'], ['sxA2', '1'], ['sxB2', '-1'], ['sxC2', '1']]}
    # wide: label text a little wider, like a phone's (or GitHub's) font that measures wider than this one
    for w, h, lang, wide in [(320, 568, 'en', False), (320, 568, 'el', False), (360, 640, 'en', False), (360, 640, 'el', False), (320, 568, 'el', True)]:
        if True:
            L = f'[upright {w}x{h} {lang}{" wider font" if wide else ""}] '
            ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True)
            await ctx.add_init_script(SEED % (lang, 'dark'))
            p = await ctx.new_page()
            await p.goto(url)
            if wide:
                await p.add_style_tag(content='#toolPanel .tool-field span,#toolPanel .seg-toggle button{letter-spacing:.04em}')
            await p.wait_for_timeout(300)
            bad = []
            tabs = [('calc', None), ('units', None), ('currency', None), ('vat', None), ('pct', 'of'), ('pct', 'discount'), ('pct', 'tip'), ('loan', 'loan'),
                    ('loan', 'payoff'), ('loan', 'savings'), ('dates', 'between'), ('dates', 'add'), ('fuel', None), ('energy', 'device'), ('energy', 'kwh'), ('net', 'subnet'),
                    ('net', 'hosts'), ('transfer', 'time'), ('transfer', 'size'), ('transfer', 'speed'), ('hours', 'shift'), ('hours', 'sum'), ('compare', 'weight'), ('compare', 'volume'), ('compare', 'pieces'), ('numbers', 'gcd'), ('numbers', 'factors'), ('equation', 'quad'), ('equation', 'sys2'), ('stats', None), ('prog', None)]
            if w >= 360:
                tabs.append(('sci', None))
            for m, kind in tabs:
                await p.evaluate("switchMode('calc');if(sciMode)toggleSci()")
                if m == 'sci':
                    await p.evaluate("toggleSci()")
                else:
                    await p.evaluate(f"switchMode('{m}')")
                if kind:
                    await p.evaluate(f"setToolKind('{m}','{kind}')")
                for fid, v in fill.get(m, []):
                    await p.evaluate(f"(()=>{{const e=document.getElementById('{fid}');if(!e)return;e.value='{v}';e.dispatchEvent(new Event('input',{{bubbles:true}}))}})()")
                await p.wait_for_timeout(200)
                st = await p.evaluate("""(()=>{const W=innerWidth,out=[];if(document.documentElement.classList.contains('page-scroll'))out.push('scrolls');
                  document.querySelectorAll('#calculatorCard *').forEach(e=>{const r=e.getBoundingClientRect();if(r.width&&r.right>W+1&&!e.closest('.mode-tabs,.hidden'))out.push('off: '+e.tagName+'.'+String(e.className).slice(0,20))});
                  document.querySelectorAll('#toolPanel .tool-field span, .seg-toggle button').forEach(e=>{if(e.offsetParent&&labelCut(e))out.push('label cut: '+e.textContent)});
                  const d=document.getElementById('calculatorDisplay').getBoundingClientRect();
                  for(const id of ['expression','result']){const r=document.getElementById(id)?.getBoundingClientRect();if(r&&r.height&&(r.top<d.top-1||r.bottom>d.bottom+1))out.push(id+' outside the display')}
                  document.querySelectorAll('.unit-value').forEach(e=>{if(e.offsetParent&&parseFloat(getComputedStyle(e).fontSize)<20)out.push('unit value '+getComputedStyle(e).fontSize)});
                  const k=[...document.querySelectorAll('#keypad button')].filter(b=>b.offsetParent).map(b=>b.getBoundingClientRect().height);
                  if(k.length&&Math.min(...k)<30)out.push('keys '+Math.round(Math.min(...k))+'px');
                  return [...new Set(out)]})()""")
                if st:
                    bad.append([m + (':' + kind if kind else ''), st])
            await p.evaluate("if(sciMode)toggleSci()")
            check(L + 'every tab fits: no scrolling, nothing off screen, no cut label, keys big enough', not bad, bad)
            await ctx.close()


async def touch_areas(browser, url):
    """On phones every button, field and menu in every tab can be hit by a finger: at least 30×30 px, counting the
    invisible hit area (::after) small buttons get. Units' values count as their whole row (a tap there picks them)."""
    for w, h in [(390, 844), (320, 568)]:
        ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True)
        await ctx.add_init_script(SEED % ('en', 'dark'))
        p = await ctx.new_page()
        await p.goto(url)
        await p.wait_for_timeout(300)
        small = await p.evaluate("""async()=>{const r=[];
          for(const m of MODE_LABELS){switchMode(m);await new Promise(x=>setTimeout(x,120));
            if(m==='vat'){const e=document.getElementById('amount');e.value='100';e.dispatchEvent(new Event('input',{bubbles:true}));await new Promise(x=>setTimeout(x,100))}
            document.querySelectorAll('button,[role=button],input,select').forEach(e=>{if(!e.offsetParent||e.closest('.unit-row')&&e.tagName==='INPUT')return;
              const b=e.getBoundingClientRect(),a=getComputedStyle(e,'::after'),i=v=>parseFloat(v)||0;let W=b.width,H=b.height;
              if(a.content!=='none'&&a.position==='absolute'){W-=i(a.left)+i(a.right);H-=i(a.top)+i(a.bottom)}
              if(W<29.5||H<29.5)r.push(m+': '+(e.id||String(e.className).slice(0,24)||e.textContent.trim().slice(0,12))+' '+Math.round(W)+'×'+Math.round(H))})}
          switchMode('calc');return [...new Set(r)]}""")
        check(f'[touch {w}x{h}] every button and field is at least 30×30 px to a finger', not small, small)
        await ctx.close()


async def more_decimals(browser, url):
    """A result shows up to 10 decimals when the display has room (at 70% of its size or more), else its usual 6;
    copying copies what is shown."""
    for w, h, touch in [(390, 844, True), (1280, 860, False)]:
        ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=touch, has_touch=touch)
        await ctx.add_init_script(SEED % ('en', 'dark'))
        await ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
        p = await ctx.new_page()
        await p.goto(url)
        await p.wait_for_timeout(300)
        got = []
        for ks in ['1/7', '123456789/7', '2/4']:
            await p.keyboard.press('Escape')
            await p.keyboard.type(ks)
            await p.keyboard.press('Enter')
            await p.wait_for_timeout(250)
            got.append(await p.inner_text('#result'))
        await p.evaluate("copyResult()")
        await p.wait_for_timeout(100)
        await p.keyboard.press('Escape')
        await p.keyboard.type('1/7')
        await p.keyboard.press('Enter')
        await p.wait_for_timeout(250)
        await p.evaluate("copyResult()")
        await p.wait_for_timeout(150)
        clip = await p.evaluate("navigator.clipboard.readText()")
        # 6 decimals, or 8 where the column leaves room for them (the font decides: GitHub's runner has the wider DejaVu Sans;
        # on a computer the column narrows with the keys, layout.js deskKey)
        mid = ('17.636.684,142857', '17.636.684,14285714')
        check(f'[decimals {w}x{h}] up to 10 decimals when they fit, else fewer', got[0] == '0,1428571429' and got[1] in mid and got[2] == '0,5', got)
        check(f'[decimals {w}x{h}] copying the result copies what is shown', clip == '0,1428571429', clip)
        await ctx.close()


async def how_buttons_in_place(browser, url):
    """With a result in every tab, the ? and chart buttons sit inside the display, never over the mode tabs (v0.26.1-0.26.3
    moved them up onto the tabs on phones), from small phones to big screens, upright and sideways."""
    js = """async()=>{const r=[];const fill={vat:[['amount','874']],pct:[['pctOfRate','12'],['pctOfNum','540']],loan:[['loanAmount','10000'],['loanRate','4'],['loanYears','5']],fuel:[['fuelD','250'],['fuelC','7'],['fuelP','1,8']],energy:[['energyP','100'],['energyH','8'],['energyD','30'],['energyR','0,2']],net:[['netIp','192.168.1.10'],['netPrefix','24']],numbers:[['numA','48'],['numB','18']],equation:[['eqA','1'],['eqB','-3'],['eqC','2']],prog:[['progDec','255']],dates:[['dateTo','2027-03-15']]};
 const wait=ms=>new Promise(x=>setTimeout(x,ms));
 for(const m of MODE_LABELS){switchMode(m);await wait(80);
  if(m==='calc'){for(const k of '1/7')document.dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true}));document.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true}))}
  for(const [f,v] of fill[m]||[]){const e=document.getElementById(f);if(e){e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}}
  if(m==='stats'&&typeof statAdd==='function'){try{document.getElementById('statX').value='3';statAdd();document.getElementById('statX').value='5';statAdd()}catch(e){}}
  await wait(250);
  const d=document.getElementById('calculatorDisplay').getBoundingClientRect(),tb=document.querySelector('.calculator-toolbar')?.getBoundingClientRect();
  document.querySelectorAll('#calculatorDisplay .how-button').forEach(b=>{if(!b.offsetParent||b.classList.contains('hidden'))return;const x=b.getBoundingClientRect();if(!x.width)return;
   const out=x.top<d.top-1||x.bottom>d.bottom+1||x.left<d.left-1||x.right>d.right+1,hit=tb&&tb.height&&x.top<tb.bottom&&x.bottom>tb.top&&x.left<tb.right&&x.right>tb.left;
   if(out||hit)r.push(m+':'+(b.id||b.className)+(hit?' over the tabs':' outside the display'))})}
 switchMode('calc');return r}"""
    bad = {}
    for w, h, touch in [(320, 568, True), (360, 640, True), (390, 844, True), (430, 932, True), (667, 330, True), (844, 390, True),
                        (768, 1024, True), (1024, 768, False), (1280, 860, False), (1920, 1080, False)]:
        ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=touch, has_touch=touch)
        await ctx.add_init_script(SEED % ('en', 'dark'))
        p = await ctx.new_page()
        await p.goto(url)
        await p.wait_for_timeout(300)
        r = await p.evaluate(js)
        if r:
            bad[f'{w}x{h}'] = r
        await ctx.close()
    check('? and chart buttons stay inside the display, off the mode tabs, at every size', not bad, bad)

async def sideways_every_tab(browser, url):
    """Every tab held sideways, from a small phone in Safari (iPhone SE, 667×330) to a big one: nothing scrolls, nothing
    sticks out of the screen (Dates' list included), and every tab but Graph and Scientific has the same key size."""
    fill = {'vat': [['amount', '1234567,89']], 'pct': [['pctOfRate', '12,5'], ['pctOfNum', '1234567,89'], ['pctPrice', '1250'], ['pctOff', '25']], 'fuel': [['fuelD', '1250'], ['fuelC', '6,5'], ['fuelP', '1,85']],
            'energy': [['energyP', '2000'], ['energyH', '3'], ['energyD', '30'], ['energyR', '0,15'], ['energyK', '1234567,89']], 'loan': [['loanAmount', '250000'], ['loanRate', '4'], ['loanYears', '30']],
            'net': [['netIp', '192.168.100.100'], ['netPrefix', '26']], 'dates': [['dateTo', '2027-03-15']],
            'transfer': [['xfSize', '1250'], ['xfSpeed', '1000'], ['xfTime', '90'], ['xfLoss', '10']],
            'hours': [['hrFrom', '22:45'], ['hrTo', '07:20'], ['hrBreak', '30'], ['hrPay', '12,75'], ['hrMon', '10:45'], ['hrWed', '12:30'], ['hrSun', '8:00']],
            'compare': [['cmpP1', '12,49'], ['cmpW1', '1500'], ['cmpV1', '1500'], ['cmpN1', '1000'], ['cmpP2', '113,89'], ['cmpW2', '12500'], ['cmpV2', '12500'], ['cmpN2', '12'], ['cmpP3', '10'], ['cmpW3', '850'], ['cmpV3', '750'], ['cmpN3', '24']],
            'numbers': [['numA', '123456789012'], ['numB', '987654321'], ['numC', '360'], ['numN', '600851475143']],
            'prog': [['progHex', 'DEADBEEFCAFE']],
            'equation': [['eqA', '1'], ['eqB', '2'], ['eqC', '5'], ['sxA1', '2'], ['sxB1', '1'], ['sxC1', '5'], ['sxA2', '1'], ['sxB2', '-1'], ['sxC2', '1']]}
    for w, h in [(667, 330), (814, 409)]:
        for lang in ['en', 'el']:
            L = f'[sideways {w}x{h} {lang}] '
            ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True)
            await ctx.add_init_script(SEED % (lang, 'dark'))
            p = await ctx.new_page()
            p.errors = []
            p.on('pageerror', lambda e: p.errors.append(str(e)))
            await p.goto(url)
            await p.wait_for_timeout(300)
            bad, keys = [], {}
            for m, kind in [('calc', None), ('units', None), ('currency', None), ('vat', None), ('pct', 'of'), ('pct', 'discount'), ('pct', 'tip'), ('loan', 'loan'),
                            ('loan', 'payoff'), ('loan', 'savings'), ('dates', 'between'), ('dates', 'add'), ('fuel', None), ('energy', 'device'), ('energy', 'kwh'), ('net', 'subnet'),
                            ('transfer', 'time'), ('transfer', 'size'), ('transfer', 'speed'), ('hours', 'shift'), ('hours', 'sum'), ('compare', 'weight'), ('compare', 'volume'), ('compare', 'pieces'), ('numbers', 'gcd'), ('numbers', 'factors'), ('equation', 'quad'), ('equation', 'sys2'), ('stats', None), ('prog', None)]:
                await p.evaluate(f"switchMode('{m}')")
                if kind:
                    await p.evaluate(f"setToolKind('{m}','{kind}')")
                if m == 'stats':
                    await p.evaluate("for(const v of ['12','1234,75','-3','15,5','9']){statX.value=v;statX.dispatchEvent(new Event('input',{bubbles:true}));statAdd()}")
                for fid, v in fill.get(m, []):
                    await p.evaluate(f"(()=>{{const e=document.getElementById('{fid}');if(!e)return;e.value='{v}';e.dispatchEvent(new Event('input',{{bubbles:true}}))}})()")
                await p.wait_for_timeout(200)
                st = await p.evaluate("""(()=>{const W=innerWidth,out=[];if(document.documentElement.classList.contains('page-scroll'))out.push('scrolls');
                  document.querySelectorAll('#calculatorCard *').forEach(e=>{const r=e.getBoundingClientRect();if(r.width&&r.right>W+1&&!e.closest('.mode-tabs,.hidden'))out.push('off: '+e.tagName+'.'+String(e.className).slice(0,20))});
                  document.querySelectorAll('#toolPanel .tool-field span').forEach(e=>{if(e.offsetParent&&e.scrollWidth>e.clientWidth+1)out.push('label cut: '+e.textContent)});
                  const k=[...document.querySelectorAll('#keypad button:not(.mem-key)')].filter(b=>b.offsetParent).map(b=>Math.round(b.getBoundingClientRect().height));
                  return {out:[...new Set(out)],k:k.length?Math.min(...k):null}})()""")
                if st['out']:
                    bad.append([m + (':' + kind if kind else ''), st['out']])
                if st['k'] and m != 'prog':  # Programmer's keypad has 4 rows (A–F beside the digits), so its keys are taller
                    keys[m + (':' + kind if kind else '')] = st['k']
            check(L + 'every tab fits: no scrolling, nothing off screen, no cut label', not bad, bad)
            check(L + 'keys are the same size in every tab', len(set(keys.values())) == 1, keys)
            check(L + 'no JavaScript errors', not p.errors, p.errors)
            await ctx.close()


async def all_modes(browser, url):
    """Navigation: the strip shows the pinned modes (and the one on screen); ⊞ opens the launcher with every mode as a round
    icon, four a row, and a search; Edit chooses the pinned ones (a press pins or unpins, All | Default | None), and they are
    kept; Ctrl+K opens it, Esc closes; a popover under the button on a computer or tablet, a sheet from the bottom on a phone
    (dragged down or its handle pressed to close); the pinned tabs fit a phone (the others show as icons)."""
    L = '[all modes] '
    p = await new_page(browser, url, 'en', 'dark')
    strip = "[...document.querySelectorAll('#modeTabs .mode-tab')].map(b=>b.dataset.mode)"
    gone = "modesModal.classList.contains('hidden')"
    check(L + 'the strip starts with Calculator, Units, Currency, VAT', await p.evaluate(strip) == ['calc', 'units', 'currency', 'vat'], await p.evaluate(strip))
    await p.click('#modesButton')
    await p.wait_for_timeout(300)
    got = await p.evaluate("[modesOpen(),[...document.querySelectorAll('#modesList .mode-pick')].map(b=>b.dataset.mode),document.activeElement.id]")
    check(L + 'the launcher has every mode, the search has the focus', got[0] and sorted(got[1]) == sorted(['calc', 'units', 'currency', 'graph', 'vat', 'pct', 'loan', 'dates', 'fuel', 'energy', 'net', 'transfer', 'prog', 'numbers', 'equation', 'stats', 'hours', 'compare']) and got[2] == 'modesSearch', got)
    check(L + 'every mode there is has a place in it', await p.evaluate("MODE_LABELS.slice().sort().join()===MODE_ORDER.slice().sort().join()&&MODE_LABELS.every(m=>MODE_WORDS[m])"))
    st = await p.evaluate("""(()=>{const r=s=>document.querySelector(s).getBoundingClientRect(),c=r('.modes-card'),b=r('#modesButton'),t=[...document.querySelectorAll('#modesList .mode-pick')].map(e=>e.getBoundingClientRect());
      return [Math.abs(c.right-b.right)<2,c.top>b.bottom&&c.top<b.bottom+14,new Set(t.map(x=>Math.round(x.top))).size,new Set(t.map(x=>Math.round(x.left))).size,
        getComputedStyle(document.querySelector('#closeModes')).display,getComputedStyle(modesModal).backgroundColor,
        [...document.querySelectorAll('#modesList .mode-pick-icon')].every(i=>{const x=i.getBoundingClientRect();return Math.abs(x.width-x.height)<1&&getComputedStyle(i).borderRadius==='50%'})]})()""")
    check(L + 'a computer: a popover under the ⊞ button, rows of four round icons, no handle, nothing dimmed', st == [True, True, 5, 4, 'none', 'rgba(0, 0, 0, 0)', True], st)
    for q, want in [('tip', ['pct']), ('loan', ['loan']), ('ip', ['net']), ('καυσ', ['fuel']), ('ΦΠΑ', ['vat']), ('download', ['transfer']), ('λήψη', ['transfer']), ('φθην', ['compare']), ('υπερωρ', ['hours']), ('overtime', ['hours']), ('zzz', [])]:
        await p.fill('#modesSearch', q)
        got = await p.evaluate("[...document.querySelectorAll('#modesList .mode-pick')].map(b=>b.dataset.mode)")
        check(L + f'search "{q}"', got == want, got)
    check(L + 'nothing found says so', await p.evaluate("!!document.querySelector('#modesList .modes-none')"))
    await p.fill('#modesSearch', 'subnet')
    await p.keyboard.press('Enter')
    check(L + 'Enter opens the first match and the launcher is closed for the keys at once', await p.evaluate("[mode,modesOpen()]") == ['net', False])
    await p.wait_for_timeout(350)
    got = await p.evaluate(f"[mode,{gone},{strip},document.querySelector('.mode-tab.active').classList.contains('unpinned')]")
    check(L + 'it fades away; the mode joins the strip while open', got == ['net', True, ['calc', 'units', 'currency', 'vat', 'net'], True], got)
    await p.evaluate("switchMode('calc')")
    check(L + 'and leaves the strip after', await p.evaluate(strip) == ['calc', 'units', 'currency', 'vat'])
    await p.keyboard.press('Control+k')
    await p.wait_for_timeout(300)
    check(L + 'Ctrl+K opens it', await p.evaluate("modesOpen()"))
    st = await p.evaluate("(()=>{const t=document.querySelector('#modesList .mode-tile.on'),i=getComputedStyle(t.querySelector('.mode-pick-icon')),o=getComputedStyle(document.querySelector('#modesList .mode-tile:not(.on) .mode-pick-icon'));return [t.querySelector('.mode-pick').dataset.mode,i.backgroundColor!==o.backgroundColor,getComputedStyle(t.querySelector('.mode-pick')).outlineStyle]})()")
    check(L + 'the mode on screen is marked by its filled icon, not a focus-like outline', st == ['calc', True, 'none'], st)
    icon = "getComputedStyle(document.querySelector('#modesList .mode-pick[data-mode=pct] .mode-pick-icon')).backgroundColor"
    await p.mouse.move(1, 1)
    await p.wait_for_timeout(200)
    rest = await p.evaluate(icon)
    await p.hover('#modesList .mode-pick[data-mode=pct] .mode-pick-name')
    await p.wait_for_timeout(200)
    check(L + 'the mouse over a mode (its name too) lights up its icon', await p.evaluate(icon) != rest, rest)
    await p.focus('#modesSearch')
    await p.keyboard.press('ArrowDown')
    await p.keyboard.press('ArrowDown')
    await p.keyboard.press('ArrowRight')
    got = [await p.evaluate("document.activeElement.dataset.mode")]
    await p.keyboard.press('ArrowUp')
    got.append(await p.evaluate("document.activeElement.dataset.mode"))
    await p.keyboard.press('ArrowUp')
    got.append(await p.evaluate("document.activeElement.id"))
    check(L + 'the arrows move between the icons, a row up or down at a time; up from the first row is the search', got == ['loan', 'units', 'modesSearch'], got)
    # Edit: choosing what shows in the bar
    shown = "[getComputedStyle(modesPins).display,getComputedStyle(modesSearch).display,getComputedStyle(modesTitle).display,getComputedStyle(modesHint).display,getComputedStyle(document.querySelector('#modesList .mode-badge')).display]"
    check(L + 'at first no pins show: the search, no title, no All | Default | None', await p.evaluate(shown) == ['none', 'block', 'none', 'none', 'none'], await p.evaluate(shown))
    await p.click('#modesEdit')
    got = await p.evaluate(f"[{shown},modesTitle.textContent,modesEdit.textContent,modesEdit.getAttribute('aria-pressed'),modesHint.textContent]")
    check(L + 'Edit: the title, All | Default | None and a hint take the search\'s place, each icon gets its mark, the button says Done',
          got == [['flex', 'none', 'block', 'block', 'grid'], 'Pinned modes', 'Done', 'true', 'Tap the ones you want in the bar at the top.'], got)
    lit = "[...document.querySelectorAll('#modesPins [aria-pressed=true]')].map(b=>b.dataset.pins)"
    check(L + 'the All | Default | None switch shows Default at first', await p.evaluate(lit) == ['default'], await p.evaluate(lit))
    await p.click('#modesPins [data-pins=all]')
    got = await p.evaluate(f"[{strip}.length,{lit},modesOpen(),document.querySelectorAll('#modesList .mode-tile.pinned').length]")
    check(L + 'All pins every mode at once, the launcher stays open', got == [18, ['all'], True, 18], got)
    await p.click('#modesPins [data-pins=nopins]')
    got = await p.evaluate(f"[{strip},{lit},JSON.parse(localStorage.getItem('uc-pins'))]")
    check(L + 'None unpins them all (the mode on screen still shows)', got == [['calc'], ['nopins'], []], got)
    await p.click('#modesList .mode-pick[data-mode=vat]')
    got = await p.evaluate(f"[{lit},mode,modesOpen(),{strip}]")
    check(L + 'in Edit a press pins instead of opening; pinning by hand lights no choice', got == [[], 'calc', True, ['calc', 'vat']], got)
    await p.click('#modesPins [data-pins=default]')
    check(L + 'Default brings back the starting four', await p.evaluate(strip) == ['calc', 'units', 'currency', 'vat'], await p.evaluate(strip))
    await p.click('#modesList .mode-pick[data-mode=fuel]')
    await p.click('#modesList .mode-tile:has([data-mode=units]) .mode-badge', force=True)
    got = await p.evaluate(f"[{strip},modesOpen(),document.querySelector('#modesList [data-mode=fuel]').getAttribute('aria-pressed'),document.querySelector('#modesList [data-mode=fuel]').getAttribute('aria-label'),document.querySelector('#modesList [data-mode=units]').getAttribute('aria-pressed')]")
    check(L + 'pinning and unpinning (the mark counts as its icon) change the strip at once and are said to a screen reader', got == [['calc', 'currency', 'vat', 'fuel'], True, 'true', 'Unpin from the bar: Fuel', 'false'], got)
    await p.click('#modesEdit')
    got = await p.evaluate(f"[{shown},modesEdit.textContent.trim(),modesOpen()]")
    check(L + 'Done goes back to the launcher', got == [['none', 'block', 'none', 'none', 'none'], 'Edit', True], got)
    await p.click('#modesEdit')
    await p.keyboard.press('Escape')
    check(L + 'Esc closes it', not await p.evaluate("modesOpen()"))
    await p.wait_for_timeout(350)
    await p.click('#modesButton')
    await p.wait_for_timeout(300)
    check(L + 'opened again it is the launcher, not Edit', await p.evaluate(shown) == ['none', 'block', 'none', 'none', 'none'], await p.evaluate(shown))
    await p.keyboard.press('Escape')
    await p.reload()
    await p.wait_for_timeout(300)
    check(L + 'pins are kept', await p.evaluate(strip) == ['calc', 'currency', 'vat', 'fuel'], await p.evaluate(strip))
    await p.keyboard.press('Alt+Digit2')
    check(L + 'Alt+2 still goes to Units', await p.evaluate('mode') == 'units')
    await p.click('#modesButton')
    await p.wait_for_timeout(300)
    await p.click('#modesEdit')
    await p.evaluate("setLanguage('el')")
    await p.wait_for_timeout(600)
    got = await p.evaluate("[modesOpen(),modesTitle.textContent,modesEdit.textContent,modesHint.textContent,modesButton.getAttribute('aria-label'),document.querySelector('#modesList .mode-pick-name').textContent,document.querySelector('#modesPins button').textContent]")
    check(L + 'a change of language while it is open (in Edit) changes its text in place', got == [True, 'Καρφιτσωμένες', 'Τέλος', 'Πάτα όσες θέλεις στη γραμμή επάνω.', 'Όλες οι λειτουργίες', 'Αριθμομηχανή', 'Όλες'], got)
    await p.click('#modesEdit')
    got = await p.evaluate("[modesSearch.placeholder,modesEdit.textContent.trim(),modesEdit.getAttribute('aria-label')]")
    check(L + 'in Greek', got == ['Ψάξε ή ρώτα', 'Αλλαγές', 'Διάλεξε ποιες φαίνονται στη γραμμή επάνω'], got)
    cut = await p.evaluate("[...document.querySelectorAll('#modesList .mode-pick-name')].filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>n.textContent)")
    check(L + 'in Greek on a computer, no name is cut', not cut, cut)
    await p.mouse.click(5, 5)
    await p.wait_for_timeout(350)
    check(L + 'a press outside closes it', await p.evaluate(gone))
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()
    for size in [(390, 844), (814, 409), (344, 770)]:
        p = await new_page(browser, url, 'el', 'light', phone=True, size=size)
        P = L + f'phone {size[0]}: '
        got = await p.evaluate("(()=>{const t=document.querySelector('#modeTabs .mode-tabs-track');return [t.scrollWidth<=t.clientWidth+1,[...t.querySelectorAll('.mode-tab')].filter(b=>b.querySelector('.mode-tab-label').offsetParent).map(b=>b.dataset.mode)]})()")
        check(P + 'the 4 pinned tabs fit, only the current one with its name', got == [True, ['calc']], got)
        await p.tap('#modesButton')
        await p.wait_for_timeout(450)
        got = await p.evaluate("""[document.activeElement.id,[...document.querySelectorAll('#modesList .mode-pick-name')].filter(n=>n.scrollWidth>n.clientWidth+1).map(n=>n.textContent)]""")
        check(P + 'no keyboard pops up, no name is cut', got[0] != 'modesSearch' and not got[1], got)
        st = await p.evaluate("""(()=>{const c=document.querySelector('.modes-card').getBoundingClientRect(),t=[...document.querySelectorAll('#modesList .mode-pick')].map(e=>e.getBoundingClientRect());
          return [Math.abs(c.bottom-innerHeight)<2,c.top>=0,Math.round(c.left+c.right-innerWidth),getComputedStyle(document.querySelector('#closeModes')).display,new Set(t.map(x=>Math.round(x.left))).size]})()""")
        check(P + 'a sheet at the bottom of the screen with a handle; four icons a row (three on a very narrow phone, eight sideways)',
              st == [True, True, 0, 'block', {390: 4, 814: 8, 344: 3}[size[0]]], st)
        await p.tap('#modesEdit')
        st = await p.evaluate("(()=>{const h=document.querySelector('.modes-head'),s=document.querySelector('#modesPins'),r=e=>e.getBoundingClientRect();return [h.scrollWidth<=h.clientWidth+1,[...s.querySelectorAll('button')].every(b=>b.scrollWidth<=b.clientWidth+1),r(document.querySelector('#modesTitle')).height<30,r(s).right<=r(h).right+1,s.scrollWidth<=s.clientWidth+1]})()")
        check(P + 'Edit: the title, Done and the All | Default | None switch fit, nothing wraps or is cut', st == [True, True, True, True, True], st)
        await p.tap('#modesEdit')
        # dragging the handle a little lets it spring back; far closes it; a press on the handle closes it too
        h = await p.evaluate("(()=>{const r=document.querySelector('#closeModes').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
        cdp = await p.context.new_cdp_session(p)

        async def drag(dy):
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': h[0], 'y': h[1]}]})
            for i in range(1, 9):
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': h[0], 'y': h[1] + dy * i / 8}]})
                await p.wait_for_timeout(40)
            moved = await p.evaluate("new DOMMatrix(getComputedStyle(document.querySelector('.modes-card')).transform).m42")
            await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
            await p.wait_for_timeout(450)
            return moved
        moved = await drag(40)
        st = await p.evaluate("[modesOpen(),Math.abs(document.querySelector('.modes-card').getBoundingClientRect().bottom-innerHeight)<2]")
        check(P + 'dragged down a little by its handle the sheet follows the finger and goes back up', moved > 15 and st == [True, True], [moved, st])
        moved = await drag(160)
        check(P + 'dragged far down it closes', moved > 120 and await p.evaluate(gone), moved)
        await p.tap('#modesButton')
        await p.wait_for_timeout(450)
        check(P + 'opened again it is back in place', await p.evaluate("Math.abs(document.querySelector('.modes-card').getBoundingClientRect().bottom-innerHeight)<2"))
        await p.tap('#closeModes')
        await p.wait_for_timeout(550)
        check(P + 'a press on the handle closes it', await p.evaluate(gone))
        await p.tap('#modesButton')
        await p.wait_for_timeout(450)
        await p.tap('#modesList .mode-pick[data-mode=dates]')
        await p.wait_for_timeout(550)
        check(P + 'a press on an icon opens the mode and closes the sheet', await p.evaluate(f"[mode,{gone}]") == ['dates', True])
        await p.tap('#modesButton')
        await p.wait_for_timeout(450)
        await p.touchscreen.tap(size[0] / 2, 12)
        await p.wait_for_timeout(550)
        check(P + 'a press above the sheet closes it', await p.evaluate(gone))
        check(P + 'no JavaScript errors', not p.errors, p.errors)
        await p.context.close()


async def pill_drag(browser, url):
    """Dragging from the tab on screen, with a mouse (computer) or a finger (phone): the pill follows the pointer one to one,
    even a few pixels; once it is nearer the next tab that mode opens while still held (names fold and unfold); let go and
    it springs onto the tab on screen, whole, with its name shown. A small move is still a tap, a drag up or down springs back, and other
    tabs still work with a tap."""
    L = '[pill drag] '
    st_js = """(()=>{const t=document.querySelector('#modeTabs .mode-tabs-track'),a=t.querySelector('.mode-tab.active'),cs=getComputedStyle(t.querySelector('.tabs-pill')),x=new DOMMatrixReadOnly(cs.transform).m41,l=a.querySelector('.mode-tab-label');
      return [mode==='units'&&unitView==='currency'?'currency':mode,Math.abs(x-a.offsetLeft)<=1&&Math.abs(parseFloat(cs.width)-a.offsetWidth)<=1,!!l.offsetParent&&l.scrollWidth<=l.clientWidth+1,modeTabs.classList.contains('pill-drag')]})()"""
    pill = "(()=>{const t=document.querySelector('#modeTabs .mode-tabs-track'),cs=getComputedStyle(t.querySelector('.tabs-pill'));return new DOMMatrixReadOnly(cs.transform).m41+parseFloat(cs.width)/2})()"
    centre = "(m=>{const r=document.querySelector('.mode-tab[data-mode='+m+']').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})"
    cur = "(mode==='units'&&unitView==='currency'?'currency':mode)"
    for phone, lang in [(False, 'en'), (True, 'en'), (True, 'el')]:
        T = L + f"{'phone' if phone else 'computer'} {lang}: "
        p = await new_page(browser, url, lang, 'dark' if lang == 'en' else 'light', phone=phone)
        cdp = await p.context.new_cdp_session(p) if phone else None
        # a resize (iOS sends them while its bars move) in the middle of a slide still leaves the pill on its tab
        wrong = []
        for delay in [40, 100, 180]:
            await p.evaluate(f"(()=>{{const m=mode==='calc'?'vat':'calc';switchMode(m);setTimeout(()=>syncModeTabs(true),{delay})}})()")
            await p.wait_for_timeout(600)
            st = await p.evaluate(st_js)
            if not st[1]: wrong.append([delay, st])
        check(T + 'a resize in the middle of a switch: the pill still covers its whole tab', not wrong, wrong)
        # a slow phone draws the slide's first frame late (the page busy right after the press), or the pill is left
        # somewhere else while the names slide: once the bar stops moving it is on its whole tab
        wrong = []
        for busy in [150, 400]:
            await p.evaluate(f"(()=>{{const m=mode==='calc'?'vat':'calc';switchMode(m);const t=performance.now();while(performance.now()-t<{busy});}})()")
            await p.wait_for_timeout(700)
            st = await p.evaluate(st_js)
            if not st[1]: wrong.append(['busy', busy, st])
        for at in [30, 120]:
            await p.evaluate(f"(()=>{{const m=mode==='calc'?'vat':'calc';switchMode(m);setTimeout(()=>{{const e=document.querySelector('#modeTabs .tabs-pill');e.style.transform='translateX(0px)';e.style.width='30px'}},{at})}})()")
            await p.wait_for_timeout(900)
            st = await p.evaluate(st_js)
            if not st[1]: wrong.append(['moved', at, st])
        check(T + 'a late first frame or a pill left elsewhere: it still ends on its whole tab', not wrong, wrong)
        await p.evaluate("switchMode('calc')")
        await p.wait_for_timeout(450)

        async def down(x, y):
            if phone: await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': y}]})
            else: await p.mouse.move(x, y); await p.mouse.down()

        async def move(x, y):
            if phone: await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y}]})
            else: await p.mouse.move(x, y)

        async def up():
            if phone: await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
            else: await p.mouse.up()

        tabs = await p.evaluate("[...document.querySelectorAll('#modeTabs .mode-tab')].map(t=>t.dataset.mode)")
        x0, y = await p.evaluate(centre + f"('{tabs[0]}')")
        x1, _ = await p.evaluate(centre + f"('{tabs[1]}')")
        start = await p.evaluate(pill)
        await down(x0, y)
        await move(x0 + 3, y)
        await p.wait_for_timeout(30)
        a = await p.evaluate(pill)
        await move(x0 + 3 + (x1 - x0) * .3, y)
        await p.wait_for_timeout(30)
        b = await p.evaluate(pill)
        check(T + 'the pill follows the pointer one to one, even 3px', abs(a - start - 3) <= 1 and abs(b - start - 3 - (x1 - x0) * .3) <= 2, [start, a, b])
        await up()
        await p.wait_for_timeout(450)
        st = await p.evaluate(st_js)
        check(T + 'let go nearer its own tab: it goes back and the mode stays', st == [tabs[0], True, True, False], st)
        # pushed past the first tab: the pill stays against the end and gets a little smaller from its free side (the name still on it)
        edge = """(()=>{const t=document.querySelector('#modeTabs .mode-tabs-track'),e=t.querySelector('.tabs-pill'),r=e.getBoundingClientRect(),
          q=t.querySelector('.mode-tab.active').getBoundingClientRect(),f=t.querySelector('.pill-face'),l={left:f.firstChild.getBoundingClientRect().left,right:f.lastChild.getBoundingClientRect().right},v=t.getBoundingClientRect();
          return [Math.abs(r.left-q.left)<=.5&&r.right<=q.right-1&&r.left>=v.left-.5, r.width<q.width-1&&r.width>=q.width*.68, r.left<=l.left+.5&&r.right>=l.right-.5]})()"""
        for far in [12, 80, 400]:
            await down(x0, y)
            for k in range(1, 4):
                await move(x0 - far * k / 3, y)
                await p.wait_for_timeout(16)
            await p.wait_for_timeout(40)
            got = await p.evaluate(edge)
            check(T + f'pushed {far}px past the first tab: the pill stays against the end, smaller only from its free side, its name still on it', got == [True, True, True], got)
            await up()
            await p.wait_for_timeout(450)
        st = await p.evaluate(st_js)
        check(T + 'let go after pushing past the end: back on its whole tab', st == [tabs[0], True, True, False], st)
        await down(x0, y)
        for k in range(1, 6):
            await move(x0 + (x1 - x0) * .7 * k / 5, y)
            await p.wait_for_timeout(16)
        await p.wait_for_timeout(350)
        face = await p.evaluate("""(()=>{const e=document.querySelector('.tabs-pill'),f=e.children,r=e.getBoundingClientRect(),a=f[0].firstChild.getBoundingClientRect(),b=f[0].lastChild.getBoundingClientRect();
          return [f.length,f[0].dataset.mode,a.left>=r.left+3&&b.right<=r.right-3,document.querySelector('.mode-tab.active .mode-tab-label').textContent===f[0].lastChild.textContent]})()""")
        check(T + 'the held pill carries the name of that mode, whole', face == [1, tabs[1], True, True], face)
        held = await p.evaluate(f"""(()=>{{const l=m=>document.querySelector('.mode-tab[data-mode='+m+'] .mode-tab-label');
          return [{cur}, modeTabs.classList.contains('pill-drag'), !!l('{tabs[1]}').offsetParent, !modeTabs.classList.contains('icons')||!l('{tabs[0]}').offsetParent]}})()""")
        check(T + 'past half way the next mode opens while still held: its name unfolds, the old one folds to its icon', held == [tabs[1], True, True, True], held)
        await up()
        await p.wait_for_timeout(450)
        st = await p.evaluate(st_js)
        check(T + 'let go nearer the next tab: that mode opens, the pill on it, its name in full', st == [tabs[1], True, True, False], st)
        # a quick fling to the far end, let go at once: still a whole tab
        xa, y = await p.evaluate(centre + f"('{tabs[1]}')")
        xb, _ = await p.evaluate(centre + f"('{tabs[-1]}')")
        await down(xa, y)
        for k in range(1, 3):
            await move(xa + (xb - xa) * k / 2, y)
        await up()
        await p.wait_for_timeout(450)
        st = await p.evaluate(st_js)
        check(T + 'a quick fling ends on a whole tab with its name', st == [tabs[-1], True, True, False], st)
        x, y = await p.evaluate(centre + f"('{tabs[-1]}')")
        await down(x, y); await move(x + 3, y); await up()  # hardly moves: a tap
        await p.wait_for_timeout(450)
        st = await p.evaluate(st_js)
        check(T + 'a press that hardly moves is a tap (nothing changes)', st == [tabs[-1], True, True, False], st)
        await down(x, y)
        for k in range(1, 6):
            await move(x - 2 * k, y + 14 * k)
        await up()
        await p.wait_for_timeout(450)
        st = await p.evaluate(st_js)
        check(T + 'a drag up or down springs back and changes nothing', st == [tabs[-1], True, True, False], st)
        await p.tap('.mode-tab[data-mode=vat]') if phone else await p.click('.mode-tab[data-mode=vat]')
        await p.wait_for_timeout(450)
        st = await p.evaluate(st_js)
        check(T + 'a tap on another tab still switches', st == ['vat', True, True, False], st)
        check(T + 'no page errors', not p.errors, p.errors)
        await p.context.close()


async def tab_bar(browser, url):
    """The tabs sit in one bar and one pill marks the tab on screen: it is on that tab (place and width) after a press,
    a mode that joins the bar, a change of language and a resize, on a phone and a computer in both languages."""
    L = '[tab bar] '
    for phone, lang, size in [(True, 'en', None), (True, 'el', (344, 770)), (True, 'el', (844, 390)), (False, 'en', None), (False, 'el', None)]:
        T = L + f"{'phone' if phone else 'computer'} {lang}{' ' + str(size[0]) if size else ''}: "
        p = await new_page(browser, url, lang, 'dark' if lang == 'en' else 'light', phone=phone, size=size)
        press = p.tap if phone else p.click
        probe = """(()=>{const z=window.__uiZoom||1,nav=document.querySelector('#modeTabs').getBoundingClientRect(),t=document.querySelector('#modeTabs .mode-tabs-track'),
          a=t.querySelector('.mode-tab.active'),r=a.getBoundingClientRect(),cs=getComputedStyle(t.querySelector('.tabs-pill')),x=new DOMMatrixReadOnly(cs.transform).m41;
          return [mode,a.dataset.mode,r.left>=nav.left-1&&r.right<=nav.right+1,
            [...t.querySelectorAll('.mode-tab-label')].filter(n=>n.offsetParent&&n.scrollWidth>n.clientWidth+1).length,
            [...document.querySelectorAll('.mode-tab,#historyButton')].filter(b=>b.offsetParent).every(b=>{const q=b.getBoundingClientRect();return q.width/z>=30&&q.height/z>=30}),
            Math.abs(x-a.offsetLeft)<=1&&Math.abs(parseFloat(cs.width)-a.offsetWidth)<=1]})()"""
        st = await p.evaluate(probe)
        check(T + 'the Calculator is on, in view, nothing cut, tabs big enough, the pill on its tab', st == ['calc', 'calc', True, 0, True, True], st)
        look = await p.evaluate("""(()=>{const n=getComputedStyle(modeTabs),t=document.querySelector('.mode-tabs-track'),a=getComputedStyle(t.querySelector('.mode-tab.active')),
          o=getComputedStyle(t.querySelector('.mode-tab:not(.active)')),pill=getComputedStyle(t.querySelector('.tabs-pill')),c=k=>{const e=document.createElement('i');e.style.color='var('+k+')';document.body.append(e);const v=getComputedStyle(e).color;e.remove();return v};
          return [n.backgroundColor===c('--key'),pill.backgroundColor===c('--accent'),pill.color===c('--on-accent')&&[...t.querySelectorAll('.mode-tab.active>span')].every(e=>getComputedStyle(e).opacity==='0'),a.backgroundColor==='rgba(0, 0, 0, 0)'&&o.backgroundColor==='rgba(0, 0, 0, 0)',o.borderTopWidth,
            t.scrollWidth<=t.clientWidth+1&&Math.abs(t.lastElementChild.getBoundingClientRect().right-t.getBoundingClientRect().right)<=1.5]})()""")
        check(T + 'one bar in the key colour, the pill in the accent, the tabs themselves plain, and they fill the bar', look == [True, True, True, True, '0px', True], look)
        row = await p.evaluate("""(()=>{const b=document.querySelector('.calculator-toolbar').getBoundingClientRect(),n=modeTabs.getBoundingClientRect(),h=historyButton;
          return [h.parentElement.classList.contains('top-actions')&&h.nextElementSibling===modesButton,Math.abs(n.left-b.left)<=1&&Math.abs(n.right-b.right)<=1]})()""")
        check(T + 'History is in the header before the All modes button, and the bar has the whole row', row == [True, True], row)
        if phone and lang == 'en':
            # only the tab on screen shows its name: mid-way the old name folds away and the new one unfolds (no jump)
            mid = await p.evaluate("""new Promise(r=>{const t=document.querySelector('.mode-tabs-track'),lab=m=>t.querySelector('.mode-tab[data-mode='+m+'] .mode-tab-label'),
              part=l=>!!l.offsetParent&&l.getBoundingClientRect().width>2&&l.getBoundingClientRect().width<l.scrollWidth-1;
              t.querySelector('.mode-tab[data-mode=units]').click();setTimeout(()=>r([modeTabs.classList.contains('icons'),part(lab('calc')),part(lab('units'))]),90)})""")
            check(T + 'switching tabs: the names fold and unfold while the pill slides', mid == [True, True, True], mid)
            await p.wait_for_timeout(400)
            end = await p.evaluate("(()=>{const l=document.querySelector('.mode-tab[data-mode=calc] .mode-tab-label');return [l.offsetParent===null,l.style.display,l.style.overflow]})()")
            check(T + 'after the slide the old name is hidden and nothing is left behind', end == [True, '', ''], end)
        await press('.mode-tab[data-mode=units]')
        await p.wait_for_timeout(450)
        st = await p.evaluate(probe)
        check(T + 'a press on a tab switches mode and the pill slides to it', st == ['units', 'units', True, 0, True, True], st)
        await p.evaluate("switchMode('graph')")
        await p.wait_for_timeout(450)
        st = await p.evaluate(probe)
        check(T + 'a mode that is not in the bar gets its tab, in view, with the pill', st == ['graph', 'graph', True, 0, True, True], st)
        await p.evaluate("setLanguage(lang==='el'?'en':'el')")
        await p.wait_for_timeout(450)
        st = await p.evaluate(probe)
        check(T + 'after a language switch the pill is still on its tab', st == ['graph', 'graph', True, 0, True, True], st)
        w, h = size or ((390, 844) if phone else (1280, 860))
        await p.set_viewport_size({'width': w - 30, 'height': h})
        await p.wait_for_timeout(120)
        st = await p.evaluate(probe)
        check(T + 'after a resize the pill is on its tab at once', st == ['graph', 'graph', True, 0, True, True], st)
        check(T + 'no page errors', not p.errors, p.errors)
        await p.context.close()
    p = await new_page(browser, url, phone=True)
    await p.evaluate("openModes();setModesEdit(true);document.querySelector('[data-pins=all]').click();closeModes()")
    await p.wait_for_timeout(350)
    await p.evaluate("switchMode('stats')")
    await p.wait_for_timeout(600)
    st = await p.evaluate("""(()=>{const t=document.querySelector('#modeTabs .mode-tabs-track'),a=t.querySelector('.mode-tab.active'),r=a.getBoundingClientRect(),q=t.getBoundingClientRect(),cs=getComputedStyle(t.querySelector('.tabs-pill'));
      return [t.querySelectorAll('.mode-tab').length,t.scrollWidth>t.clientWidth,r.left>=q.left-1&&r.right<=q.right+1,Math.abs(new DOMMatrixReadOnly(cs.transform).m41-a.offsetLeft)<=1&&Math.abs(parseFloat(cs.width)-a.offsetWidth)<=1]})()""")
    check(L + 'every mode pinned: the bar scrolls, the tab on screen is in view and the pill is on it', st == [18, True, True, True], st)
    await p.context.close()


async def esc_everywhere(browser, url):
    """Esc clears every mode like its AC key, also from a focused field; an open window (Tips) closes first."""
    L = '[esc] '
    p = await new_page(browser, url, 'en', 'dark')
    bad = []
    for m, fid, v in [('vat', 'amount', '100'), ('pct', 'pctOfNum', '540'), ('loan', 'loanAmount', '1000'), ('fuel', 'fuelD', '250'), ('energy', 'energyP', '100'), ('net', 'netIp', '10.0.0.1'), ('transfer', 'xfSize', '200'), ('dates', 'dateDays', '5')]:
        await p.evaluate(f"switchMode('{m}')")
        if m == 'dates':
            await p.evaluate("setToolKind('dates','add')")
        await p.click(f'#{fid}')
        await p.keyboard.type(v)
        await p.keyboard.press('Escape')
        got = await p.evaluate(f"[document.getElementById('{fid}').value,document.querySelector('#result').textContent]")
        if got[0] != '':
            bad.append([m, got])
    check(L + 'Esc clears every tool, from a focused field too', not bad, bad)
    await p.evaluate("switchMode('vat')")
    await p.click('#amount')
    await p.keyboard.type('100')
    await p.evaluate("showHelp()")
    await p.keyboard.press('Escape')
    got = await p.evaluate("[document.getElementById('howModal').classList.contains('hidden'),document.getElementById('amount').value]")
    check(L + 'with Tips open, Esc only closes it', got == [True, '100'], got)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def history_per_mode(browser, url):
    """History per mode: each tool, Units, Currency and Graph keep their own results (saved on leaving, AC/Esc, copy, kind
    change, =), shown in their language; tapping one brings its numbers back; the Calculator's History is unchanged."""
    L = '[history per mode] '
    p = await new_page(browser, url, 'en', 'dark', size=(1100, 860))  # the sheet: no side panels at this width
    fill = lambda fid, v: p.evaluate(f"(()=>{{const e=document.getElementById('{fid}');e.value='{v}';e.dispatchEvent(new Event('input',{{bubbles:true}}))}})()")
    rows = "[...document.querySelectorAll('#historyList .history-item')].map(r=>r.querySelector('.history-expression').textContent+' | '+r.querySelector('.history-result').textContent)"
    await calc(p, '6*7')
    await p.evaluate("switchMode('vat')")
    await fill('amount', '100')
    await p.evaluate("switchMode('fuel')")
    for fid, v in [['fuelD', '250'], ['fuelC', '7,2'], ['fuelP', '1,85']]:
        await fill(fid, v)
    await p.keyboard.press('Escape')
    await p.evaluate("switchMode('vat')")
    await fill('amount', '50')
    await p.evaluate("setVatAction('remove')")
    await p.evaluate("copyResult()")
    await p.wait_for_timeout(50)
    await p.evaluate("openHistory()")
    await p.wait_for_timeout(250)
    got = await p.evaluate(f"[historyTitle.textContent,{rows},document.getElementById('historyChartButton').classList.contains('hidden')]")
    check(L + 'VAT shows only its own results, newest first, no chart button',
          got[0] == 'History · VAT' and got[1] == ['50,00 € with 24% VAT | 40,32 €', '100,00 € + 24% VAT | 124,00 €'] and got[2], got)
    await p.click('#historyList .history-main >> nth=1')
    await p.wait_for_timeout(250)
    got = await p.evaluate("[mode,amount.value,vatAction,document.querySelector('#result').textContent]")
    check(L + 'tapping one brings back its amount and add/remove', got == ['vat', '100', 'add', '124,00 €'], got)
    await p.evaluate("switchMode('fuel');openHistory()")
    await p.wait_for_timeout(250)
    got = await p.evaluate(rows)
    check(L + 'Fuel has its own (saved by Esc)', got == ['250 km × 7,2 L/100 km × 1,85 €/L | 33,30 €'], got)
    await p.evaluate("closeHistory();setLanguage('el')")
    await p.wait_for_timeout(600)
    await p.evaluate("openHistory()")
    await p.wait_for_timeout(250)
    got = await p.evaluate(f"[historyTitle.textContent,{rows}]")
    check(L + 'after a language switch it reads in the new language', got[0] == 'Ιστορικό · Καύσιμα' and '33,30 €' in got[1][0] and 'L/100 km' in got[1][0], got)
    await p.evaluate("closeHistory();setLanguage('en')")
    await p.wait_for_timeout(600)
    await p.evaluate("switchMode('calc');openHistory()")
    await p.wait_for_timeout(250)
    got = await p.evaluate(f"[historyTitle.textContent,{rows},document.getElementById('historyChartButton').classList.contains('hidden')]")
    check(L + 'the Calculator keeps its own History and chart', got[0] == 'History' and got[1] == ['6×7 | 42'] and not got[2], got)
    await p.evaluate("closeHistory()")
    # Units: = saves; tapping brings back the category, units and number
    await p.evaluate("switchMode('units')")
    await p.select_option('#unitCategory', 'mass')
    for k in ['2', '5']:
        await p.evaluate(f"toolKeyInput('{k}')")
    await p.evaluate("window._equalsUnits()")
    await p.wait_for_timeout(50)
    await p.evaluate("switchMode('calc');switchMode('units');openHistory()")
    await p.wait_for_timeout(250)
    got = await p.evaluate(rows)
    check(L + 'Units keeps its conversions', len(got) == 1 and got[0].startswith('25 kg | = ') and got[0].endswith(' lb') or len(got) == 1 and got[0].startswith('25 '), got)
    await p.click('#historyList .history-main')
    await p.wait_for_timeout(250)
    got = await p.evaluate("[unitCategory.value,unitValueFrom.value]")
    check(L + 'tapping a conversion brings it back', got[0] == 'mass' and got[1] == '25', got)
    # the same result twice is kept once; an empty tool has nothing to save
    await p.evaluate("switchMode('vat')")
    await fill('amount', '100')
    await p.evaluate("switchMode('calc');switchMode('vat')")
    await fill('amount', '100')
    await p.evaluate("switchMode('calc');switchMode('pct');switchMode('calc');switchMode('vat');openHistory()")
    await p.wait_for_timeout(250)
    got = await p.evaluate(rows)
    check(L + 'the same result twice is kept once', got.count('100,00 € + 24% VAT | 124,00 €') == 1, got)
    await p.evaluate("closeHistory();switchMode('pct');openHistory()")
    await p.wait_for_timeout(250)
    check(L + 'a mode with nothing saved says so', await p.evaluate("!!document.querySelector('#historyList .empty')"))
    await p.evaluate("closeHistory();switchMode('vat');openHistory()")
    await p.click('#clearHistory')
    await p.click('#historyTitle')
    await p.wait_for_timeout(100)
    await p.click('#clearHistory')
    await p.wait_for_timeout(100)
    await p.mouse.click(20, 20)  # outside the sheet, on the dimmed page
    await p.wait_for_timeout(350)
    st = await p.evaluate("[historyPanel.classList.contains('open'),clearHistory.textContent,modeHistory('vat').length>0]")
    check(L + 'a press outside the sheet only takes "Delete all?" back, History stays open', st == [True, 'Clear all', True], st)
    await p.click('#clearHistory')
    await p.keyboard.press('Escape')
    await p.wait_for_timeout(350)
    st = await p.evaluate("[historyPanel.classList.contains('open'),clearHistory.textContent]")
    check(L + 'Esc takes "Delete all?" back first, History stays open', st == [True, 'Clear all'], st)
    check(L + 'a press elsewhere takes "Delete all?" back', await p.evaluate("[clearHistory.textContent,clearHistory.classList.contains('armed'),modeHistory('vat').length>0]") == ['Clear all', False, True])
    await p.click('#clearHistory')
    await p.wait_for_timeout(4300)
    check(L + '"Delete all?" goes back by itself after 4 seconds', await p.evaluate("[clearHistory.textContent,clearHistory.classList.contains('armed')]") == ['Clear all', False])
    await p.click('#clearHistory')
    await p.click('#clearHistory')  # the second press deletes
    await p.wait_for_timeout(150)
    got = await p.evaluate("[!!document.querySelector('#historyList .empty'),historyItems().length,modeHistory('fuel').length]")
    check(L + 'Delete all in VAT empties only VAT', got == [True, 1, 1], got)
    st = await p.evaluate("[clearHistory.disabled,(closeHistory(),switchMode('calc'),openHistory(),clearHistory.disabled),historyChartButton.disabled]")
    check(L + 'nothing to clear: Clear all is dimmed; one calculation: no chart', st == [True, False, True], st)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def history_groups(browser, url):
    """History is grouped by when, like the iPhone's (Today, Yesterday, Previous 7 / 30 days, months, older years with the
    year), in both languages; on a phone the list scrolls under the frosted bar and the group's title stays just under it."""
    L = '[history groups] '
    p = await new_page(browser, url, 'en', 'dark', phone=True)
    keys = await p.evaluate("""(()=>{const now=new Date(2026,10,6,12),d=(y,m,day)=>new Date(y,m-1,day,9).getTime();
      return [d(2026,11,6),d(2026,11,5),d(2026,10,30),d(2026,10,29),d(2026,10,7),d(2026,10,6),d(2026,1,3),d(2025,12,31),NaN].map(x=>historyGroupKey(x,now))})()""")
    check(L + 'today, yesterday, 7 and 30 days, then months', keys == ['today', 'yesterday', 'days7', 'days30', 'days30', '2026-10', '2026-1', '2025-12', None], keys)
    await p.evaluate("""(()=>{const D=86400000,now=Date.now(),ages=[0,0,1,3,3,9,12,40,45,400,400,400];
      store.set('uc-history',JSON.stringify(ages.map((a,i)=>({id:now-a*D-i+Math.random()/2,expression:i+'+1',shown:i+'+1',result:String(i+1)}))));openHistory()})()""")
    await p.wait_for_timeout(400)
    titles = "[...document.querySelectorAll('#historyList .history-group-title')].map(e=>e.textContent)"
    got = await p.evaluate(titles)
    check(L + 'titles in English', got[:4] == ['Today', 'Yesterday', 'Previous 7 days', 'Previous 30 days'] and len(got) in (6, 7) and got[-1][-4:].isdigit() and got[-2][-1:].isalpha(), got)  # months, the older year's with its year
    check(L + 'every entry is shown once', await p.evaluate("document.querySelectorAll('#historyList .history-item').length") == 12)
    await p.evaluate("setLanguage('el')")
    await p.wait_for_timeout(150)
    got = await p.evaluate(titles)
    check(L + 'titles in Greek after a live switch', got[:4] == ['Σήμερα', 'Χθες', 'Προηγούμενες 7 ημέρες', 'Προηγούμενες 30 ημέρες'], got)
    await p.evaluate("historySheet.snap(true)")
    await p.wait_for_timeout(400)
    at_rest = await p.evaluate("(()=>{const b=document.querySelector('.history-bar').getBoundingClientRect(),t=document.querySelector('.history-group-title').getBoundingClientRect();return t.top-b.bottom})()")
    check(L + 'at the top the first title starts under the bar', -1 <= at_rest <= 6, at_rest)
    await p.evaluate("historyList.scrollTop=100")
    await p.wait_for_timeout(150)
    st = await p.evaluate("""(()=>{const b=document.querySelector('.history-bar').getBoundingClientRect(),bar=getComputedStyle(document.querySelector('.history-bar'));
      const stuck=[...document.querySelectorAll('#historyList .history-group-title')].map(e=>e.getBoundingClientRect()).filter(r=>Math.abs(r.top-b.bottom)<=1.5);
      const under=document.elementFromPoint(40,b.bottom-4);
      const glass=getComputedStyle(historyPanel,'::before');
      return [stuck.length,!!(bar.backdropFilter||bar.webkitBackdropFilter||'').includes('blur'),!!under?.closest('.history-bar'),
        document.querySelectorAll('#historyList .history-group-title.stuck').length,historyPanel.classList.contains('scrolled'),!/, 0?\\.\\d+\\)|transparent/.test(glass.backgroundColor)]})()""")
    check(L + 'scrolled: one title stays just under the frosted bar (marked stuck), which covers what scrolls under it; the sheet itself is solid', st == [1, True, True, 1, True, True], st)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def history_drag(browser, url):
    """The History sheet follows the finger from anywhere on it, entries too (like the iPhone's): up from an entry opens it
    fully, down from the list's top shrinks it, a flick down closes it; a tap still brings an entry back; a long list scrolls."""
    L = '[history drag] '
    p = await new_page(browser, url, 'en', 'dark', phone=True)
    await p.evaluate("store.set('uc-history',JSON.stringify(Array.from({length:40},(_,i)=>({id:Date.now()-i*3e7-i,expression:i+'+1',shown:i+'+1',result:String(i+1)}))));renderHistory()")
    cdp = await p.context.new_cdp_session(p)
    touch = lambda kind, y: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': 200, 'y': y}]})
    state = "(()=>{const r=historyPanel.getBoundingClientRect();return [Math.round(r.top),historyPanel.classList.contains('expanded'),historyPanel.classList.contains('hidden'),Math.round(historyList.scrollTop),scrollY]})()"

    async def drag(y0, y1, steps=15, ms=20):
        await touch('touchStart', y0)
        for i in range(1, steps + 1):
            await touch('touchMove', y0 + (y1 - y0) * i / steps)
            await p.wait_for_timeout(ms)
        mid = await p.evaluate(state)
        await touch('touchEnd', 0)
        await p.wait_for_timeout(650)
        return mid, await p.evaluate(state)
    await p.evaluate("openHistory()")
    await p.wait_for_timeout(600)
    top0 = (await p.evaluate(state))[0]
    mid, after = await drag(700, 450)
    check(L + 'dragging up from an entry moves the sheet with the finger', 225 <= top0 - mid[0] <= 250 and mid[3] == 0, [top0, mid])
    check(L + 'let go high: fully open', after[1] and after[0] == 10, after)
    # only the position moves (transform): the height never animates, and once still the sheet has its own height again
    check(L + 'it moves by its position only, then rests at its own height', await p.evaluate(
        "[getComputedStyle(historyPanel).transitionProperty,historyPanel.classList.contains('sheet-moving'),Math.round(historyPanel.getBoundingClientRect().height)===innerHeight-10]") == ['transform', False, True])
    mid, after = await drag(700, 300)
    check(L + 'fully open: the list scrolls', after[3] > 300 and after[0] == 10, after)
    before = await p.evaluate(state)
    mid, after = await drag(300, 500)
    check(L + 'scrolled down: dragging down scrolls the list back, the sheet stays', mid[0] == 10 and after[0] == 10 and after[3] < before[3] - 100, [before, mid, after])
    await p.evaluate("historyList.scrollTop=0")
    mid, after = await drag(300, 600, ms=30)
    check(L + 'at the list\'s top, dragging down shrinks the sheet to half', mid[0] > 250 and not after[1] and after[0] == top0, [mid, after])
    check(L + 'half open again: resting at half height, nothing left pushed down', await p.evaluate(
        "[historyPanel.classList.contains('sheet-moving'),historyPanel.style.transform,Math.round(innerHeight-historyPanel.getBoundingClientRect().height)]") == [False, '', top0])
    mid, after = await drag(600, 800, steps=4, ms=10)
    check(L + 'a flick down closes it, the page behind did not move', after[2] and after[4] == 0, after)
    await p.evaluate("openHistory()")
    await p.wait_for_timeout(600)
    await touch('touchStart', top0 + 150)
    await touch('touchEnd', 0)
    await p.wait_for_timeout(500)
    check(L + 'a tap on an entry still brings it back', await p.evaluate("[historyPanel.classList.contains('hidden'),lastShown]") == [True, '0+1'])
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def history_swipe(browser, url):
    """One line per entry, the result at the right edge (under the calculation when they don't fit side by side). On a touch screen
    a swipe to the left uncovers Delete and a long one deletes; up and down still scrolls or drags the sheet; with a mouse there is a ×."""
    L = '[history swipe] '
    p = await new_page(browser, url, 'en', 'dark', phone=True)
    await p.evaluate("""store.set('uc-history',JSON.stringify([['1+1','2'],['(1.250,75+3.480,2+99.120,55)×1,24−150+88','129127.4'],['3+3','6'],['4+4','8'],['5+5','10']].map((x,i)=>
      ({id:Date.now()-i*1000-i/10,expression:x[0],shown:x[0],result:x[1]}))));openHistory()""")
    await p.wait_for_timeout(600)
    rows = await p.evaluate("""[...document.querySelectorAll('#historyList .history-item')].map(i=>{const a=i.querySelector('.history-expression').getBoundingClientRect(),b=i.querySelector('.history-result').getBoundingClientRect();
      return [b.top>=a.bottom-1,Math.round(b.right)]})""")
    check(L + 'the result is beside the calculation, or under a long one, always at the right edge', [r[0] for r in rows] == [False, True, False, False, False] and len({r[1] for r in rows}) == 1, rows)
    cdp = await p.context.new_cdp_session(p)

    async def swipe(n, dx, dy=0, ms=16):
        x, y = await p.evaluate(f"(()=>{{const r=document.querySelectorAll('#historyList .history-item')[{n}].getBoundingClientRect();return [r.left+r.width*.85,r.top+r.height/2]}})()")
        send = lambda kind, a, b: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [] if kind == 'touchEnd' else [{'x': a, 'y': b}]})
        await send('touchStart', x, y)
        for i in range(1, 11):
            await send('touchMove', x + dx * i / 10, y + dy * i / 10)
            await p.wait_for_timeout(ms)
        await send('touchEnd', 0, 0)
        await p.wait_for_timeout(500)
    state = """(()=>{const items=[...document.querySelectorAll('#historyList .history-item')];return [items.length,items.map(i=>getComputedStyle(i).getPropertyValue('--sx')||'0').join(' '),
      !historyPanel.classList.contains('open'),historyPanel.classList.contains('expanded')]})()"""
    await swipe(0, -70)
    got = await p.evaluate(state)
    box = await p.evaluate("(()=>{const r=document.querySelector('#historyList .history-delete').getBoundingClientRect();return [r.width>=80,r.right<=innerWidth,r.height>=30,getComputedStyle(document.querySelector('#historyList .history-delete'),'::before').content]})()")
    check(L + 'a swipe uncovers Delete, nothing else moves', got == [5, '-88px 0 0 0 0', False, False] and box == [True, True, True, '"Delete"'], [got, box])
    await swipe(2, -70)
    got = await p.evaluate(state)
    check(L + 'only one entry is open at a time', got[1] == '0 0 -88px 0 0', got)
    r = await p.evaluate("(()=>{const r=document.querySelector('#historyList .history-item').getBoundingClientRect();return [r.left+40,r.top+r.height/2]})()")
    await p.touchscreen.tap(*r)
    await p.wait_for_timeout(400)
    got = await p.evaluate(state)
    check(L + 'a tap elsewhere only closes it', got == [5, '0 0 0 0 0', False, False], got)
    await swipe(2, -70)
    r = await p.evaluate("(()=>{const r=document.querySelectorAll('#historyList .history-delete')[2].getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    await p.touchscreen.tap(*r)
    await p.wait_for_timeout(300)
    check(L + 'Delete deletes that entry', await p.evaluate("historyItems().map(x=>x.expression[0]).join('')") == '1(45', await p.evaluate("historyItems().map(x=>x.expression)"))
    await swipe(0, -300)
    check(L + 'a long swipe deletes at once', await p.evaluate("historyItems().map(x=>x.expression[0]).join('')") == '(45', await p.evaluate("historyItems().map(x=>x.expression)"))
    await swipe(0, 60)
    await swipe(1, -10, -300)
    got = await p.evaluate(state)
    check(L + 'a swipe to the right does nothing; up still opens the sheet fully', got == [3, '0 0 0', False, True], got)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()
    p = await new_page(browser, url, 'en', 'dark')
    await p.evaluate("store.set('uc-history',JSON.stringify([1,2].map(i=>({id:Date.now()-i*1000,expression:i+'+1',shown:i+'+1',result:String(i+1)}))));renderHistory()")
    await p.wait_for_timeout(200)
    await p.click('#sideHistoryList .history-delete')
    check(L + 'with a mouse the × deletes', await p.evaluate("historyItems().length") == 1 and await p.evaluate("getComputedStyle(document.querySelector('#sideHistoryList .history-delete'),'::before').content") == '"×"')
    await p.context.close()


async def result_bar(browser, url):
    """The bar under a tool's result that shows its parts (VAT, Interest, discount, tip): there before anything is typed, so nothing moves;
    left out, with the words above the result instead, where the keys would get small for it."""
    L = '[result bar] '
    put = lambda *kv: ''.join(f"(()=>{{const e=document.getElementById('{k}');e.value='{v}';e.dispatchEvent(new Event('input',{{bubbles:true}}))}})();" for k, v in kv)
    p = await new_page(browser, url, 'en', 'dark', phone=True)
    await p.evaluate("switchMode('vat')")
    await p.wait_for_timeout(300)
    look = "(()=>{const s=document.querySelector('.split'),k=document.querySelector('#keypad button').getBoundingClientRect(),i=[...s.querySelectorAll('.split-bar i')].map(e=>e.getBoundingClientRect().width);return [s.offsetHeight,s.classList.contains('empty'),Math.round(k.top),Math.round(k.height),i[0]/(i[0]+i[1])]})()"
    a = await p.evaluate(look)
    await p.evaluate(put(('amount', '100')))
    await p.wait_for_timeout(400)
    b = await p.evaluate(look)
    check(L + 'an empty bar first; with a result only its colours change', a[0] == 44 and a[1] and not b[1] and a[2:4] == b[2:4] and abs(b[4] - 100 / 124) < .02, [a, b])
    check(L + 'VAT: its parts', await p.evaluate(TOOL_LINE) == 'Total|Without VAT 100,00 €|VAT 24% 24,00 €', await p.evaluate(TOOL_LINE))
    await p.evaluate("setVatAction('remove')")
    check(L + 'VAT taken off', await p.evaluate(TOOL_LINE) == 'Without VAT|Without VAT 80,65 €|VAT 24% 19,35 €', await p.evaluate(TOOL_LINE))
    await p.evaluate("setVatAction('add');" + put(('amount', '999999999999')))
    await p.wait_for_timeout(200)
    check(L + 'long amounts go under their names, nothing cut', await p.evaluate("(()=>{const k=document.querySelector('.split-key');return document.querySelector('.split').classList.contains('two')&&k.scrollWidth<=k.clientWidth&&document.querySelector('.split').scrollHeight<=44})()"))
    await p.evaluate("switchMode('pct');setToolKind('pct','tip');" + put(('tipBill', '60'), ('tipRate', '10'), ('tipPeople', '4')))
    check(L + 'tip between four', await p.evaluate(TOOL_LINE) == 'Each · Total: 66,00 €|Bill 60,00 €|Tip 6,00 €', await p.evaluate(TOOL_LINE))
    await p.evaluate("setToolKind('pct','change');" + put(('pctFrom', '80'), ('pctTo', '100')))
    check(L + 'a kind without parts has no bar', await p.evaluate(TOOL_LINE) == 'Difference: +20', await p.evaluate(TOOL_LINE))
    await p.evaluate("switchMode('units')")
    check(L + 'no bar in Units', not await p.evaluate("!!document.querySelector('.split')?.offsetParent"))
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()
    p = await new_page(browser, url, 'en', 'dark', phone=True, size=(375, 553))
    await p.evaluate("switchMode('loan')")
    await p.evaluate(put(('loanAmount', '10000'), ('loanRate', '4'), ('loanYears', '5')))
    await p.wait_for_timeout(300)
    check(L + 'a short phone: no bar, the line says it', await p.evaluate(TOOL_LINE) == 'Monthly payment · Interest: 1.050,20 €', await p.evaluate(TOOL_LINE))
    await p.set_viewport_size({'width': 390, 'height': 844})
    await p.wait_for_timeout(500)
    check(L + 'a taller screen: the bar is back', await p.evaluate(TOOL_LINE) == 'Monthly payment|Loan 10.000,00 €|Interest 1.050,20 €', await p.evaluate(TOOL_LINE))
    await p.context.close()


async def shortcuts(browser, url):
    """Home-screen shortcuts: the manifest lists them with icons that load and match tools/make-shortcut-icons.py's list,
    and ./?mode=… opens that mode, then the address goes back to plain ./ ."""
    L = '[shortcuts] '
    import importlib.util
    spec = importlib.util.spec_from_file_location('msi', ROOT / 'tools/make-shortcut-icons.py')
    msi = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(msi)
    p = await new_page(browser, url, 'en', 'dark')
    st = await p.evaluate("""(async()=>{const m=await (await fetch('manifest.webmanifest')).json();const s=m.shortcuts||[];
      const ok=await Promise.all(s.flatMap(x=>x.icons.map(i=>fetch(i.src).then(r=>r.ok))));return {s,ok}})()""")
    check(L + 'the manifest has the shortcuts the script makes, every icon loads', st['s'] == msi.manifest_entries() and st['ok'] and all(st['ok']), st)
    for m in ['vat', 'currency', 'fuel']:
        await p.goto(url + '?mode=' + m)
        await p.wait_for_timeout(300)
        got = await p.evaluate("[currentTab(),location.search]")
        check(L + f'?mode={m} opens {m}, the address is plain again', got == [m, ''], got)
    await p.goto(url + '?mode=nonsense')
    await p.wait_for_timeout(300)
    check(L + 'an unknown mode opens the Calculator', await p.evaluate("currentTab()") == 'calc')
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def update_keeps_themes(browser, url):
    """An update reloads the page: own themes, the chosen theme and the language stay; colours being edited are kept."""
    # An old copy opened (a slow network makes sw.js open the saved one): the app asks at start and reloads, but only
    # once, even if the reload still shows the old version.
    ctx = await browser.new_context(viewport={'width': 1280, 'height': 860}, service_workers='block')
    await ctx.add_init_script(SEED % ('en', 'dark'))
    p = await ctx.new_page()
    pages = []

    async def root(route):
        pages.append(route.request.resource_type)
        r = await route.fetch()
        body = await r.text()
        if len(pages) > 1:
            body = body.replace(f'>v{VERSION}<', '>v9.9.9<')
        await route.fulfill(response=r, body=body)
    await p.route(url, root)
    await p.goto(url)
    await p.wait_for_timeout(2500)
    navs = pages.count('document')
    check('[update] an old copy updates as soon as the app opens, with one reload only', navs == 2 and len(pages) == 4, pages)
    await ctx.close()

    L = '[update] '
    p = await new_page(browser, url, 'el', 'dark')
    await p.evaluate("customThemes.dark={bg:'#101820',accent:'#ff8800'};saveCustomThemes();writeCustomCss();setTheme('custom-dark')")
    await p.wait_for_timeout(600)
    await p.reload()
    await p.wait_for_timeout(300)
    got = await p.evaluate("[document.documentElement.dataset.theme,localStorage.getItem('uc-lang'),customThemes.dark&&customThemes.dark.accent]")
    check(L + 'own theme, its colours and the language survive a reload', got == ['custom-dark', 'el', '#ff8800'], got)
    await p.evaluate("openThemeEditor('dark')")
    await p.evaluate("themeDraft.accent='#22aaff';writeCustomCss()")
    # pretend a newer version is out: the check must wait while the editor is open (it would close the colour picker)
    fetched = await p.evaluate("""(async()=>{let n=0;const f=window.fetch;window.fetch=(...a)=>{n++;return f(...a)};
      lastVersionCheck=0;checkForUpdate();await new Promise(r=>setTimeout(r,200));window.fetch=f;return n})()""")
    check(L + 'no update check while the own theme editor is open', fetched == 0, fetched)
    await p.reload()
    await p.wait_for_timeout(300)
    got = await p.evaluate("[document.documentElement.dataset.theme,JSON.parse(localStorage.getItem('uc-custom-themes')).dark.accent]")
    check(L + 'a reload with the editor open keeps the colours being edited', got == ['custom-dark', '#22aaff'], got)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def ios_app(browser, url):
    """iPhone home-screen app (navigator.standalone): the page starts below iOS's blur under the status bar and still fits."""
    for size in [(390, 844), (375, 667), (844, 390)]:
        ctx = await browser.new_context(viewport={'width': size[0], 'height': size[1]}, is_mobile=True, has_touch=True)
        await ctx.add_init_script(SEED % ('en', 'dark') + ";Object.defineProperty(navigator,'standalone',{get:()=>true})")
        p = await ctx.new_page()
        p.errors = []
        p.on('pageerror', lambda e: p.errors.append(str(e)))
        await p.goto(url)
        await p.wait_for_timeout(300)
        L = f'[iPhone app {size[0]}x{size[1]}] '
        st = await p.evaluate("""(()=>{const h=document.documentElement,pad=parseFloat(getComputedStyle(document.querySelector('.app-shell')).paddingTop),
          k=document.querySelector('#keypad').getBoundingClientRect();
          return {ios:h.classList.contains('ios-app'),landscape:h.classList.contains('landscape'),pad,fits:k.bottom<=innerHeight+1&&!h.classList.contains('page-scroll')}})()""")
        upright = size[1] > size[0]
        check(L + 'marked as the iPhone app', st['ios'], st)
        check(L + ('the page starts lower, below the status bar blur' if upright else 'sideways: no extra space at the top'),
              (st['pad'] >= 28) if upright else (st['pad'] < 28 and st['landscape']), st)
        check(L + 'the keypad still fits without scrolling', st['fits'], st)
        icons = [await p.evaluate("[themeButton.dataset.icon,!!themeButton.querySelector('svg'),themeButton.textContent.trim()]")]
        await p.evaluate("setTheme('light')")
        await p.wait_for_timeout(700)
        icons.append(await p.evaluate("[themeButton.dataset.icon,!!themeButton.querySelector('svg'),themeButton.textContent.trim()]"))
        check(L + 'the theme button draws a moon / sun, no ☀ ☾ characters', icons == [['moon', True, ''], ['sun', True, '']], icons)
        check(L + 'no JavaScript errors', not p.errors, p.errors)
        await ctx.close()
    p = await new_page(browser, url, 'en', 'dark')
    check('[not the iPhone app] no extra space at the top', not await p.evaluate("document.documentElement.classList.contains('ios-app')"))
    await p.context.close()


async def offline_status_and_turning(browser, url):
    """Currency says offline as soon as the connection goes (no tap needed); numbers re-fit after turning the phone;
    Subnet shows its details sideways when there is room."""
    ctx = await browser.new_context(viewport={'width': 430, 'height': 932}, is_mobile=True, has_touch=True)
    await ctx.add_init_script(SEED % ('en', 'dark'))
    await ctx.route('https://api.frankfurter.dev/**', lambda r: r.fulfill(status=200, content_type='application/json', body=RATES_JSON,
                                                                          headers={'Access-Control-Allow-Origin': '*'}))
    p = await ctx.new_page()
    p.errors = []
    p.on('pageerror', lambda e: p.errors.append(str(e)))
    await p.goto(url)
    await p.evaluate("switchMode('currency')")
    await p.wait_for_function("!rateInfo.classList.contains('loading')")
    check('[offline] online: the rate line does not say offline', 'offline' not in await p.inner_text('#rateInfo'))
    await ctx.set_offline(True)
    await p.wait_for_timeout(150)
    check('[offline] the connection drops: it says offline straight away, no tap needed', 'offline' in await p.inner_text('#rateInfo'))
    await ctx.set_offline(False)
    await p.wait_for_function("!rateInfo.textContent.includes('offline')", timeout=4000)
    check('[offline] back online: "offline" goes away by itself', True)
    # a result sized upright must re-fit when the phone turns (the column beside the keys is narrower)
    await p.evaluate("switchMode('net');for(const[k,v] of [['netIp','192.168.100.100'],['netPrefix','26']]){const i=document.getElementById(k);i.value=v;i.dispatchEvent(new Event('input',{bubbles:true}))}")
    await p.wait_for_timeout(300)
    for w, h in [(700, 360), (932, 430)]:
        await p.set_viewport_size({'width': w, 'height': h})
        await p.wait_for_timeout(500)
        st = await p.evaluate("""(()=>{const r=document.querySelector('#result'),d=document.querySelector('#calculatorDisplay').getBoundingClientRect(),b=r.getBoundingClientRect();
          return {inside:b.right<=d.right+1&&b.left>=d.left-1,fits:r.scrollWidth<=r.clientWidth+1||r.classList.contains('fade-end')}})()""")
        check(f'[turning] {w}x{h}: the result re-fits after turning the phone', st['inside'] and st['fits'], st)
    # iOS reports a turned phone's new width late, after the app has laid itself out: the space shrinks with no resize
    # event. Fitted text must follow its own box, so narrow the page without resizing the window.
    await p.evaluate("document.querySelector('.app-shell').style.width='560px'")
    await p.wait_for_timeout(400)
    st = await p.evaluate("""(()=>{const r=document.querySelector('#result'),d=document.querySelector('#calculatorDisplay').getBoundingClientRect(),b=r.getBoundingClientRect();
      return {inside:b.right<=d.right+1&&b.left>=d.left-1,fits:r.scrollWidth<=r.clientWidth+1||r.classList.contains('fade-end'),font:getComputedStyle(r).fontSize}})()""")
    check('[turning] the space shrinks without a resize event: the result still re-fits', st['inside'] and st['fits'], st)
    await p.evaluate("document.querySelector('.app-shell').style.width=''")
    await p.wait_for_timeout(300)
    shown = await p.evaluate("getComputedStyle(document.querySelector('#netDetails')).display!=='none'")
    check('[turning] 932x430: Subnet shows its details sideways', shown)
    await p.set_viewport_size({'width': 390, 'height': 844})
    await p.wait_for_timeout(400)
    cut = await p.evaluate("[...document.querySelectorAll('#netDetails strong')].filter(s=>s.scrollWidth>s.clientWidth+1).map(s=>s.textContent)")
    check('[turning] upright again: no Subnet value cut off', not cut, cut)
    check('[offline/turning] no JavaScript errors', not p.errors, p.errors)
    await ctx.close()


async def sideways_and_chips(browser, url):
    """Sideways on a big iPhone (its space without the notch and home bar): Subnet's keys are as big as the other tabs'
    and its details readable; the tab bar follows a width change with no resize event; f(x) lines up with History."""
    sizes = {}
    for mode in ['energy', 'net', 'calc']:
        ctx = await browser.new_context(viewport={'width': 814, 'height': 409}, is_mobile=True, has_touch=True)
        await ctx.add_init_script(SEED % ('en', 'dark'))
        p = await ctx.new_page()
        await p.goto(url)
        await p.wait_for_timeout(300)
        await p.evaluate(f"switchMode('{mode}')")
        if mode == 'net':
            await p.evaluate("for(const[k,v] of [['netIp','192.168.100.100'],['netPrefix','26']]){const i=document.getElementById(k);i.value=v;i.dispatchEvent(new Event('input',{bubbles:true}))}")
        await p.wait_for_timeout(400)
        sizes[mode] = await p.evaluate("Math.round(document.querySelector('#keypad button:not(.mem-key)').getBoundingClientRect().height)")
        if mode == 'net':
            st = await p.evaluate("""(()=>{const s=[...document.querySelectorAll('#netDetails strong')];return {shown:s.length&&s[0].offsetParent!==null,
              cut:s.filter(e=>e.scrollWidth>e.clientWidth+1).map(e=>e.textContent),font:Math.min(...s.map(e=>parseFloat(getComputedStyle(e).fontSize)))}})()""")
            check('[sideways 814x409] Subnet: details shown, nothing cut, readable size', st['shown'] and not st['cut'] and st['font'] >= 12, st)
        await ctx.close()
    check('[sideways 814x409] Subnet keys are as big as Energy and Calculator keys', sizes['net'] == sizes['energy'] == sizes['calc'], sizes)
    p = await new_page(browser, url, 'en', 'dark', phone=True)
    await p.evaluate("toggleSci()")
    for k in ['5', '+', '3']:
        await p.tap(f'#keypad [data-value="{k}"]')
    await p.tap('#keypad [data-action="equals"]')
    await p.wait_for_timeout(200)
    st = await p.evaluate("""(()=>{const r=s=>document.querySelector(s).getBoundingClientRect(),f=r('[data-bar=sci]'),h=r('#modeTabs'),q=[...document.querySelectorAll('.how-button')].find(b=>b.offsetParent).getBoundingClientRect();
      return {fxLeft:Math.round(f.left),histLeft:Math.round(h.left),fxH:Math.round(f.height),howH:Math.round(q.height),on:document.querySelector('[data-bar=sci]').classList.contains('on')}})()""")
    # the Working days chip belongs to Dates only: leaving Dates hides it in every other tab
    left = []
    for m in ['calc', 'units', 'currency', 'graph', 'vat', 'net']:
        await p.evaluate("switchMode('dates')")
        await p.evaluate(f"switchMode('{m}')")
        if await p.evaluate("(()=>{const b=document.querySelector('#dateBar');return !!b&&getComputedStyle(b).display!=='none'})()"):
            left.append(m)
    check('[Working days] leaving Dates hides its chip in every other tab', not left, left)
    shown = []
    for m in ['units', 'currency', 'graph', 'vat', 'dates', 'net']:
        await p.evaluate("switchMode('calc')")
        await p.evaluate(f"switchMode('{m}')")
        if await p.evaluate("(()=>{const b=document.querySelector('#sciBar');return !!b&&b.offsetParent!==null&&getComputedStyle(b).display!=='none'})()"):
            shown.append(m)
    check('[f(x)] shows only in the Calculator', not shown, shown)
    await p.evaluate("switchMode('calc')")
    check('[f(x)] lines up with the bar of tabs and is as tall as ?', abs(st['fxLeft'] - st['histLeft']) <= 1 and st['fxH'] == st['howH'] and st['on'], st)
    # f(x) looks like a tab of the bar: the key colour and no border while off, the accent (like the tab on screen) while on
    look = await p.evaluate("""(()=>{const f=document.querySelector('[data-bar=sci]'),bg=e=>getComputedStyle(e).backgroundColor,v=n=>{const d=document.createElement('div');d.style.background='var('+n+')';document.body.appendChild(d);const c=bg(d);d.remove();return c};
      const on={bg:bg(f),border:getComputedStyle(f).borderTopWidth};toggleSci();const g=document.querySelector('[data-bar=sci]'),off={bg:bg(g),border:getComputedStyle(g).borderTopWidth};toggleSci();
      return {on,off,accent:v('--accent'),key:v('--key')}})()""")
    check('[f(x)] like a tab: key colour, no border; accent while on', look['off']['bg'] == look['key'] and look['on']['bg'] == look['accent'] and look['on']['border'] == look['off']['border'] == '0px', look)
    check('[sideways/chips] no JavaScript errors (f(x))', not p.errors, p.errors)
    await p.context.close()
    # the tab bar: measured for a wide strip, then the strip narrows with no resize event (iOS reports a turned phone late)
    p = await new_page(browser, url, 'en', 'dark', phone=True, size=(430, 932))
    await p.evaluate("switchMode('net');flashTabsBar(5000)")
    await p.wait_for_timeout(400)
    await p.evaluate("document.querySelector('.app-shell').style.width='250px'")
    await p.wait_for_timeout(400)
    st = await p.evaluate("""(()=>{const t=document.querySelector('#modeTabs .tabs-scrollbar span').getBoundingClientRect(),n=document.querySelector('#modeTabs .tabs-scrollbar').getBoundingClientRect();
      return {thumbRight:Math.round(t.right),barRight:Math.round(n.right),thumbLeft:Math.round(t.left),barLeft:Math.round(n.left)}})()""")
    check('[tab bar] after the width changes without a resize event, the thumb is re-measured: inside the bar, at its end for the last tab',
          st['thumbLeft'] >= st['barLeft'] - 1 and abs(st['thumbRight'] - st['barRight']) <= 2, st)
    check('[sideways/chips] no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def press_feedback(browser, url):
    """Pressing keys, the same with a mouse and a finger: they light up at once, grow a little when held a moment, and fade
    after. Android phones tick (vibrate); iPhones tick through an invisible switch over each key that the finger itself
    taps (iOS 26.5+ ignores script-made clicks), no vibrate there. A fast double tap can't start selecting a key's label."""
    IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
    scale = "(s=>{const m=getComputedStyle(document.querySelector(s)).transform;return m==='none'?1:+m.split('(')[1].split(',')[0]})"
    for name, ua in [('desktop', None), ('Android', None), ('iPhone', IPHONE)]:
        kw = dict(viewport={'width': 1280, 'height': 860}) if name == 'desktop' else dict(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
        if ua:
            kw['user_agent'] = ua
        ctx = await browser.new_context(**kw)
        await ctx.add_init_script(SEED % ('en', 'dark') + ";window.__vib=[];if(navigator.vibrate)navigator.vibrate=v=>{window.__vib.push(v);return true}")
        p = await ctx.new_page()
        p.errors = []
        p.on('pageerror', lambda e: p.errors.append(str(e)))
        await p.goto(url)
        await p.wait_for_timeout(300)
        L = f'[press {name}] '
        key = p.locator('#keypad [data-value="7"]')
        box = await key.bounding_box()
        x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] / 2
        if name == 'desktop':
            await p.mouse.move(x, y)
            await p.mouse.down()
        else:
            await p.evaluate(f"(()=>{{const b=document.querySelector('#keypad [data-value=\"7\"]'),o={{bubbles:true,pointerType:'touch',clientX:{x},clientY:{y}}};b.dispatchEvent(new PointerEvent('pointerdown',o))}})()")
        lit = await p.evaluate("(()=>{const b=document.querySelector('#keypad [data-value=\"7\"]');return [b.classList.contains('pressed'),getComputedStyle(b,'::after').opacity]})()")
        check(L + 'a key lights up the moment it is touched', lit[0] and float(lit[1]) > 0.1, lit)
        quick = await p.evaluate(scale + "('#keypad [data-value=\"7\"]')")
        check(L + 'at first it only lights up (a quick tap does not grow or shrink)', abs(quick - 1) < 0.01, quick)
        await p.wait_for_timeout(450)
        held = await p.evaluate(scale + "('#keypad [data-value=\"7\"]')")
        check(L + 'held a moment, it grows', 1.1 < held < 1.15, held)
        if name == 'desktop':
            await p.mouse.up()
        else:
            await p.evaluate("document.querySelector('#keypad [data-value=\"7\"]').dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerType:'touch'}))")
        await p.wait_for_timeout(450)
        after_up = await p.evaluate("(()=>{const b=document.querySelector('#keypad [data-value=\"7\"]');return [b.classList.contains('pressed'),getComputedStyle(b).transform]})()")
        check(L + 'and settles back after it is let go', not after_up[0] and after_up[1] in ('none', 'matrix(1, 0, 0, 1, 0, 0)'), after_up)
        if name == 'desktop':
            check(L + 'no vibrate with a mouse', not await p.evaluate("window.__vib.length"))
            check(L + 'no iPhone switches off iPhone', not await p.evaluate("document.querySelectorAll('.key-tick').length"))

            async def hold(sel, ms=700):
                b = await p.locator('#keypad ' + sel).bounding_box()
                await p.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2)
                await p.mouse.down()
                await p.wait_for_timeout(ms)
                st = await p.evaluate(f"(()=>{{const b=document.querySelector('#keypad {sel}');return [b.textContent,b.classList.contains('pressed'),{scale}('#keypad {sel}')]}})()".replace('{scale}', scale))
                await p.mouse.up()
                await p.wait_for_timeout(100)
                return st
            # the f(x) keys and the f(x) chip react to a mouse over them and to a press, like the other keys
            await p.click('[data-bar="sci"]')
            await p.wait_for_timeout(200)
            bg = "(s=>getComputedStyle(document.querySelector(s)).backgroundColor)"
            for sel in ['#keypad [data-sci="sin"]', '#keypad [data-mem="ms"]', '#sciBar [data-bar="sci"]']:
                await p.mouse.move(0, 0)
                await p.wait_for_timeout(250)
                before = await p.evaluate(f"{bg}('{sel}')")
                await p.hover(sel)
                await p.wait_for_timeout(250)
                check(L + f'{sel} lights up under the mouse', await p.evaluate(f"{bg}('{sel}')") != before)
                await p.mouse.down()
                check(L + f'{sel} shows it is pressed', await p.evaluate(f"document.querySelector('{sel}').classList.contains('pressed')"))
                await p.mouse.move(0, 0)
                await p.mouse.up()
                await p.wait_for_timeout(250)
                check(L + f'{sel} lets go', not await p.evaluate(f"document.querySelector('{sel}').classList.contains('pressed')"))
            if await p.evaluate("sciMode"):
                await p.click('[data-bar="sci"]')
            await p.wait_for_timeout(200)
            # holding C (like the iPhone's calculator): turns into AC while still held and big, and clears everything
            await p.evaluate("clearAll()")
            for k in ['1', '2', '+', '3']:
                await p.click(f'#keypad [data-value="{k}"]')
            st = await hold('[data-action="clear"]')
            after = await p.evaluate("[expression,current,document.querySelector('#result').textContent,document.querySelector('#clearButton').textContent]")
            check(L + 'holding C turns it into AC while still held and big', st[0] == 'AC' and st[1] and st[2] > 1.1, st)
            check(L + 'and clears everything, letting go does nothing more', after == ['', '', '0', 'AC'], after)
            for k in ['4', '5']:
                await p.click(f'#keypad [data-value="{k}"]')
            await p.click('#keypad [data-action="clear"]')
            check(L + 'a tap on C still clears just the number', await p.evaluate("[current,document.querySelector('#clearButton').textContent]") == ['', 'AC'])
            await p.evaluate("switchMode('units')")
            await p.click('#keypad [data-value="7"]')
            await hold('[data-action="clear"]')
            st = await p.evaluate("[unitValueFrom.value,unitValueTo.value,document.querySelector('#clearButton').textContent]")
            check(L + 'Units: holding C clears both values', st[0] in ('', '0') and st[1] in ('', '0') and st[2] == 'AC', st)
            for k in ['5', '+']:
                await p.click(f'#keypad [data-value="{k}"]')
            check(L + 'Units: the key stays C after an operator (5+)', await p.evaluate("document.querySelector('#clearButton').textContent") == 'C')
            await p.click('#keypad [data-value="5"]')
            await p.click('#keypad [data-action="paren"]')
            check(L + 'Units: ( ) after 5+5 puts it in brackets', await p.evaluate("unitValueFrom.value") == '(5+5)', await p.evaluate("unitValueFrom.value"))
            await hold('[data-action="clear"]')
            await p.evaluate("switchMode('fuel')")
            await p.click('#keypad [data-value="6"]')
            await p.click('#keypad [data-value="8"]')
            await hold('[data-action="clear"]')
            st = await p.evaluate("[...document.querySelectorAll('#toolPanel input[data-tool-input]')].map(i=>i.value).join('')")
            check(L + 'tools: holding C clears every field, like AC', st == '', st)
            # holding AC clears while still held (like C; on a phone a long press may never end in a click), the
            # defaults come back
            def fill(fid, v):
                return p.evaluate(f"(()=>{{const e=document.getElementById('{fid}');e.value='{v}';e.dispatchEvent(new Event('input',{{bubbles:true}}))}})()")
            await p.evaluate("switchMode('vat')")
            await fill('amount', '100')
            await fill('vatRate', '13')
            b = await p.locator('#keypad [data-action="clear-all"]').bounding_box()
            await p.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2)
            await p.mouse.down()
            await p.wait_for_timeout(700)
            st = await p.evaluate("[amount.value,vatRate.value]")
            await p.mouse.up()
            check(L + 'VAT: holding AC clears while still held, the rate goes back to 24', st == ['', '24'], st)
            await p.evaluate("switchMode('pct')")
            await fill('pctOfNum', '540')
            await p.evaluate("""document.querySelector('#keypad [data-action="clear-all"]').dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,pointerType:'touch',clientX:1,clientY:1}))""")
            await p.wait_for_timeout(700)
            st = await p.evaluate("pctOfNum.value")
            await p.evaluate("""document.querySelector('#keypad [data-action="clear-all"]').dispatchEvent(new PointerEvent('pointercancel',{bubbles:true,pointerType:'touch'}))""")
            check(L + 'a finger held on AC clears even when the press ends without a click', st == '', st)
            await p.evaluate("switchMode('graph');graph.fns=['x^2','2x+1'];graph.active=1;graphChanged()")
            await p.click('#keypad [data-g="clear"]')
            st = await p.evaluate("JSON.stringify(graph.fns)")
            check(L + 'Graph: a tap on AC clears the function typed in', st == '["x^2",""]', st)
            await hold('[data-g="clear"]')
            st = await p.evaluate("[JSON.stringify(graph.fns),graph.active]")
            check(L + 'Graph: holding AC clears every function', st == ['[""]', 0], st)
            await ctx.close()
            continue
        await p.evaluate("clearAll()")
        before = await p.evaluate("[window.__vib.length,document.querySelector('#keypad [data-value=\"8\"] .key-tick input')?.checked??null]")
        await p.tap('#keypad [data-value="8"]')
        after = await p.evaluate("[window.__vib.length,document.querySelector('#keypad [data-value=\"8\"] .key-tick input')?.checked??null,document.querySelector('#result').textContent]")
        if name == 'Android':
            check(L + 'a tap vibrates once, lightly', after[0] == before[0] + 1 and await p.evaluate("window.__vib.at(-1)") <= 5, [before, after])
            check(L + 'no iPhone switches on Android', not await p.evaluate("document.querySelectorAll('.key-tick').length"))
            # one tick as the finger touches the key; the press happens when it lets go, also after holding a while
            cdp = await ctx.new_cdp_session(p)
            async def finger(sel, ms, move=0):
                b = await p.locator('#keypad ' + sel).bounding_box()
                fx, fy = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': fx, 'y': fy}]})
                await p.wait_for_timeout(ms // 2)
                mid = await p.evaluate("[window.__vib.length,document.querySelector('#result').textContent]")
                if move:
                    await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': fx, 'y': fy + move}]})
                await p.wait_for_timeout(ms - ms // 2)
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
                await p.wait_for_timeout(80)
                return mid
            await p.wait_for_timeout(150)  # never two ticks within 80 ms
            v0 = await p.evaluate("window.__vib.length")
            mid = await finger('[data-value="9"]', 900)
            st = await p.evaluate("[window.__vib.length,document.querySelector('#result').textContent]")
            check(L + 'a finger on a key ticks once at once, the key is not pressed yet', mid == [v0 + 1, '8'], mid)
            check(L + 'let go after holding, the key is pressed once, no second tick', st == [v0 + 1, '89'], st)
            mid = await finger('[data-value="4"]', 200, move=200)
            st = await p.evaluate("[window.__vib.length,document.querySelector('#result').textContent]")
            check(L + 'a finger that slides off the key presses nothing', st == [v0 + 2, '89'], st)
            await finger('[data-action="clear"]', 900)
            st = await p.evaluate("[window.__vib.length,document.querySelector('#result').textContent]")
            check(L + 'holding C: a tick on touch, one as it clears, none on letting go', st == [v0 + 4, '0'], st)
            await p.evaluate("window.__vib=[];keyTick();keyTick()")
            check(L + 'never two ticks at once', await p.evaluate("window.__vib") == [1])
        else:
            check(L + "a tap toggles the key's own switch (the tick), no vibrate", before[1] is False and after[1] is True and after[0] == before[0], [before, after])
            hit = await p.evaluate(f"document.elementFromPoint({x},{y}).className")
            check(L + 'the finger lands on the switch label over the key', hit == 'key-tick', hit)
        check(L + 'the tap types the digit once', after[2] == '8', after)
        if name == 'iPhone':
            await p.tap('#clearButton')
            await p.tap('#keypad [data-value="5"]')
            await p.wait_for_timeout(50)
            st = await p.evaluate("""[document.querySelector('#result').textContent,document.querySelector('#clearButton').textContent,
              [...document.querySelectorAll('#keypad button')].every(b=>b.querySelector(':scope>.key-tick input[switch]'))]""")
            check(L + 'every key keeps its switch after re-labelling (C/AC), and its text is unchanged', st == ['5', 'C', True], st)
            await p.evaluate("toggleSci()")
            await p.tap('#keypad [data-sci="2nd"]')
            await p.wait_for_timeout(50)
            st = await p.evaluate("[document.querySelector('#keypad [data-sci=\"2nd\"]').classList.contains('on'),[...document.querySelectorAll('#keypad button')].every(b=>b.querySelector(':scope>.key-tick'))]")
            check(L + 'keys drawn again (2nd) get their switches too', st == [True, True], st)
            await p.evaluate("toggleSci()")
            await p.tap('#themeButton')
            await p.wait_for_timeout(150)
            await p.tap('#keypad [data-value="2"]')
            st = await p.evaluate("[themeMenuOpen(),document.querySelector('#result').textContent]")
            check(L + 'a key tap still counts as a press outside the theme menu, and types once', st == [False, '52'], st)
        sel = await p.evaluate("""(()=>{const t=document.querySelector('#keypad [data-value="9"]').firstChild||document.querySelector('#keypad [data-value="9"]');
          const e=new Event('selectstart',{bubbles:true,cancelable:true});t.dispatchEvent(e);
          const i=document.createElement('input');document.body.appendChild(i);const f=new Event('selectstart',{bubbles:true,cancelable:true});i.dispatchEvent(f);i.remove();
          return [e.defaultPrevented,f.defaultPrevented]})()""")
        check(L + 'selecting a key label never starts (no magnifier bubble); fields still can', sel == [True, False], sel)
        check(L + 'no JavaScript errors', not p.errors, p.errors)
        await ctx.close()


async def explanations(browser, url):
    """The working under ?: the calculation shrinks step by step in school order, each step says why, the new number
    is marked; scientific steps, percentages, rounded numbers; Units, Currency, Subnet's bits, Interest, Dates."""
    L = '[explanations] '
    p = await new_page(browser, url, 'en', 'dark')
    await p.route('**/api.frankfurter.dev/**', lambda r: r.fulfill(status=200, content_type='application/json', body=RATES_JSON))
    async def how(e):
        return await p.evaluate("(e)=>{const h=explanationForExpression(e,evalExpr(e));return h&&{f:h.formula,t:h.steps.map(s=>s.title),x:h.steps.map(s=>s.text),l:h.steps.map(s=>(s.before||'').replace(/\\u0001/g,'[').replace(/\\u0002/g,']')),r:h.result}}", e)
    h = await how('12+7×3-4÷8')
    check(L + 'school order, with the reason', h['t'] == ['Multiply first', 'Divide first', 'Add', 'Subtract'] and h['x'][0] == '7 × 3 = 21', h)
    check(L + 'the calculation shrinks, the part worked out marked', h['l'] == ['12 + [7 × 3] − 4 ÷ 8', '12 + 21 − [4 ÷ 8]', '[12 + 21] − 0,5', '[33 − 0,5]'], h['l'])
    check(L + 'a spaced formula', h['f'] == '12 + 7 × 3 − 4 ÷ 8', h)
    h = await how('(2+3)×4')
    check(L + 'brackets first', h['t'][0] == 'Brackets first: add' and h['l'] == ['[(2 + 3)] × 4', '[5 × 4]'], h)
    h = await how('(25-(-69)+(-34)×17)×7')
    check(L + '"Brackets first" once, then "Inside the brackets"', h['t'][:3] == ['Brackets first: multiply', 'Inside the brackets: subtract', 'Inside the brackets: add'], h['t'])
    h = await how('(165+25)×(-45+36)')
    check(L + 'a second pair of brackets says "Next brackets"', h['t'] == ['Brackets first: add', 'Next brackets: add', 'Multiply'], h['t'])
    h = await how('((2+3)×4-1)×2')
    check(L + 'the outer brackets after the inner ones: "Inside the brackets"', h['t'][:3] == ['Brackets first: add', 'Inside the brackets: multiply', 'Inside the brackets: subtract'], h['t'])
    await p.evaluate("setLanguage('el')")
    await p.wait_for_function("lang==='el'")
    h = await how('(165+25)×(-45+36)')
    check(L + 'Greek: "Επόμενη παρένθεση"', h['t'] == ['Πρώτα η παρένθεση: πρόσθεση', 'Επόμενη παρένθεση: πρόσθεση', 'Πολλαπλασιασμός'], h['t'])
    await p.evaluate("setLanguage('en')")
    await p.wait_for_function("lang==='en'")
    h = await how('sin(30)+2^3+15%')
    check(L + 'functions in degrees, powers written out, percent of the number before',
          h['x'][:2] == ['sin(30°) = 0,5', '2³ = 2 × 2 × 2 = 8'] and h['t'][3] == '15% of 8,5' and h['x'][3] == '8,5 × 15 ÷ 100 = 1,275' and h['r'] == '9,775', h)
    h = await how('-2^2')
    check(L + 'a minus in front comes last', h['t'] == ['Power', 'The minus in front'] and h['r'] == '−4', h)
    h = await how('1÷3×3')
    check(L + 'a rounded number gets …', h['x'] == ['1 ÷ 3 = 0,3333333333…', '0,3333333333… × 3 = 1'], h)
    h = await how('√(9)+5!')
    check(L + 'roots checked by hand, factorial written out', h['t'][0] == 'Square root: 3 × 3 = 9' and h['x'][1] == '5! = 5 × 4 × 3 × 2 × 1 = 120', h)
    bad = await p.evaluate("""(()=>{const out=[];for(const e of ['2+3×4−5÷2','(1+2)×(3+4)','2^10−1','((2+3)×4)^2','100−10%','50×10%','ln(e)+log(100)','−(2+3)×−4',
      '3!+2^−2','sin(90)×cos(0)','1÷7×7','2^(1÷2)','∛(−27)','99999999×99999999','0,1+0,2','π×2^2','5−−3','10%','12,5%+100']){
      try{const v=evalExpr(e.replace(/,/g,'.'));if(!explanationForExpression(e.replace(/,/g,'.'),v))out.push(e)}catch(x){out.push(e+': '+x)}}return out})()""")
    check(L + 'every calculation gets a working that ends in its result', not bad, bad)
    await p.evaluate("angleUnit='rad'")
    h = await how('sin(0)')
    check(L + 'radians say so', h['t'] == ['Sine (radians)'] and h['x'] == ['sin(0) = 0'], h)
    await p.evaluate("angleUnit='deg'")
    # the working shows the full number, like the display: e + 5 = 7,7182818285, not 7,718282
    h = await p.evaluate("(()=>{const d=explanationForExpression('e+5',evalExpr('e+5'));return [d.result,d.steps.map(s=>s.text)]})()")
    check(L + 'working shows up to 10 decimals', h[0] == '7,7182818285' and h[1][-1] == 'e + 5 = 7,7182818285…', h)
    # what the symbols are worth, first: e = 2,7182818285… · Euler’s number; constants with their unit and name
    h = await p.evaluate("(()=>{const d=explanationForExpression('⟨c⟩*2+e+e',evalExpr('⟨c⟩*2+e+e'));return d.steps[0]})()")
    check(L + 'working says what the symbols are worth', h['text'].split('\n') == ['c = 299.792.458 m/s · Speed of light', 'e = 2,7182818285… · Euler’s number'], h)
    # tiny numbers keep the power of ten instead of 0,0000000003
    h = await p.evaluate("(()=>{const d=explanationForExpression('⟨G⟩*5',evalExpr('⟨G⟩*5'));return [d.result,d.steps.map(s=>s.text)]})()")
    check(L + 'tiny results keep the power of ten', h[0] == '3,33715 × 10⁻¹⁰' and h[1][-1] == 'G × 5 = 3,33715 × 10⁻¹⁰', h)
    # Units' working: small factors in full (1 in = 0,0000254 km, was 0,000025)
    await p.evaluate("switchMode('units');const c=document.getElementById('unitCategory');c.value='length';c.dispatchEvent(new Event('change',{bubbles:true}));for(const [id,v] of [['unitFrom','in'],['unitTo','km']]){const s=document.getElementById(id);s.value=v;s.dispatchEvent(new Event('change',{bubbles:true}))}")
    await p.click('#keypad [data-value="1"]')
    h = await p.evaluate("unitsHow()?.steps.map(s=>s.title)")
    check(L + 'Units working: small factor in full', h == ['1 in = 0,0000254 km'], h)
    await p.evaluate("switchMode('calc')")
    # Units and Currency have their own ? now
    await p.evaluate("switchMode('units');const c=document.getElementById('unitCategory');c.value='temperature';c.dispatchEvent(new Event('change',{bubbles:true}))")
    await p.evaluate("for(const [id,v] of [['unitFrom','°F'],['unitTo','K']]){const s=document.getElementById(id);s.value=v;s.dispatchEvent(new Event('change',{bubbles:true}))}")
    for k in '212':
        await p.click(f'#keypad [data-value="{k}"]')
    await p.wait_for_timeout(150)
    await p.evaluate('unitHow.click()')  # hidden beside the side panels
    st = await p.evaluate("[document.querySelector('#howModal').classList.contains('hidden'),[...document.querySelectorAll('#howContent .how-line-body div')].map(d=>d.textContent),document.querySelector('.how-result strong').textContent]")
    check(L + 'Units: °F → K through °C', not st[0] and st[1] == ['(212 − 32) ÷ 1,8 = 100 °C', '100 + 273,15 = 373,15 K'] and st[2] == '373,15 K', st)
    await p.evaluate("closeHow();switchMode('currency')")
    await p.wait_for_timeout(200)
    await p.evaluate("for(const [id,v] of [['unitFrom','USD'],['unitTo','GBP']]){const s=document.getElementById(id);s.value=v;s.dispatchEvent(new Event('change',{bubbles:true}))}")
    for k in '100':
        await p.click(f'#keypad [data-value="{k}"]')
    st = await p.evaluate("unitsHow().steps.map(s=>s.text)")
    check(L + 'Currency: USD → GBP through euros, at the ECB rates', st == ['100,00 USD ÷ 1,1206 = 89,24 EUR', '89,24 EUR × 0,84763 = 75,64 GBP'], st)
    # Interest names the monthly rate i and writes powers small
    await p.evaluate("switchMode('loan');setToolKind('loan','loan')")
    await p.evaluate("for(const [f,v] of [['loanAmount','150000'],['loanRate','3,5'],['loanYears','25']]){const e=document.getElementById(f);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}")
    st = await p.evaluate("howData.steps.map(s=>s.text)")
    check(L + 'Interest: i is said, (1 + i)⁻³⁰⁰', st[0].endswith('i = 0,00291667') and '(1 + i)⁻³⁰⁰' in st[2], st)
    # Dates: adding working days says what was skipped
    await p.evaluate("switchMode('dates');setToolKind('dates','add');setDateCount('work')")
    await p.evaluate("for(const [f,v] of [['dateStart','2026-10-20'],['dateDays','10']]){const e=document.getElementById(f);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))}")
    st = await p.evaluate("howData&&howData.steps.map(s=>s.text)")
    check(L + 'Dates: the weekend days and the holiday skipped', st and '4 weekend days and 1 public holiday (28 October)' in st, st)
    await p.evaluate("setDateCount('all')")
    await p.context.close()
    # Subnet: the bits lined up, and on a phone the whole working fits without scrolling
    for lang in ['en', 'el']:
        p = await new_page(browser, url, lang, 'dark', phone=True)
        await p.evaluate("switchMode('net');setToolKind('net','subnet')")
        await p.evaluate("for(const [f,v] of [['netIp','192.168.10.77'],['netPrefix','26']]){const e=document.getElementById(f);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}")
        await p.evaluate("showHow()")
        st = await p.evaluate("""(()=>{const c=document.querySelector('#howModal .modal-card'),rows=[...document.querySelectorAll('.how-bits-row')];
          return [c.scrollHeight<=c.clientHeight+1,rows.length,rows[0].querySelector('.nb').textContent.replace(/\\./g,'').length,rows[0].querySelector('.hb').textContent,
          rows.every(r=>r.querySelector('code').scrollWidth<=r.querySelector('code').clientWidth+1)]})()""")
        check(f'[explanations phone {lang}] Subnet: fits without scrolling, 26 network bits and 6 host bits, nothing cut', st == [True, 4, 26, '001101', True], st)
        await p.context.close()


async def side_panels(browser, url):
    """Big screens: History on the left and the working on the right, live; none where there is no room."""
    L = '[side panels] '
    p = await new_page(browser, url, 'en', 'dark', size=(1920, 1080))
    await p.wait_for_timeout(100)
    geo = "(()=>{const r=s=>document.querySelector(s).getBoundingClientRect(),c=r('#calculatorCard'),a=r('#sideHistory'),b=r('#sideWork');return [document.documentElement.classList.contains('side-panels'),a.right<=c.left-10,b.left>=c.right+10,a.left>=0,b.right<=innerWidth,Math.abs(a.top-c.top)<2,Math.abs(b.top-c.top)<2,a.width>=260]})()"
    st = await p.evaluate(geo)
    check(L + 'beside the card, level with it, on the screen', st == [True] * 8, st)
    check(L + 'before a result: a hint', 'Press =' in await p.evaluate("sideWorkBody.textContent"))
    for k in ['1', '2', '+', '7', '*', '3']:
        await p.keyboard.type(k)
    await p.keyboard.press('Enter')
    await p.wait_for_timeout(100)
    st = await p.evaluate("[[...document.querySelectorAll('#sideWorkBody .how-line strong')].map(s=>s.textContent),document.querySelector('#sideHistoryList .history-result').textContent]")
    check(L + 'the working and the History update by themselves', st == [['Multiply first', 'Add'], '33'], st)
    st = await p.evaluate("(()=>{const v=s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!=='none'&&e.getBoundingClientRect().width>0};return [v('#historyButton'),v('#howButton'),v('#sideHistoryHead #clearHistory'),v('#sideHistoryHead #historyChartButton')]})()")
    check(L + 'no History or ? button beside the panels; Clear all and the chart are in the History panel', st == [False, False, True, True], st)
    check(L + 'one calculation: the History chart button is dimmed', await p.evaluate("historyChartButton.disabled"))
    for k in ['4', '0', '-', '7']:
        await p.keyboard.type(k)
    await p.keyboard.press('Enter')
    await p.wait_for_timeout(100)
    await p.click('#historyChartButton')
    await p.wait_for_timeout(200)
    st = await p.evaluate("[!!document.querySelector('#sideHistory #historyChartWrap:not(.hidden)'),document.querySelector('#historyChart').getBoundingClientRect().width>100]")
    check(L + 'the History chart opens in the panel', st == [True, True], st)
    await p.click('#historyChartButton')
    await p.keyboard.press('Escape')
    await p.wait_for_timeout(100)
    await p.click('#sideHistoryList .history-main')
    await p.wait_for_timeout(100)
    check(L + 'a History entry brings the calculation back', await p.evaluate(R) == '33', await p.evaluate(R))
    await p.evaluate("switchMode('vat');(()=>{const e=document.getElementById('amount');e.value='100';e.dispatchEvent(new Event('input',{bubbles:true}))})()")
    await p.wait_for_timeout(150)
    st = await p.evaluate("[sideHistoryTitle.textContent,document.querySelectorAll('#sideWorkBody .how-line').length,[...document.querySelectorAll('#sideChart .crow .cl')].map(x=>x.textContent)]")
    check(L + 'VAT: its own History, the working and the chart under it', st == ['History · VAT', 2, ['24%', '13%', '6%']], st)
    st = await p.evaluate("['#chartButton','#historyChartButton','#howButton'].map(s=>{const e=document.querySelector(s);return !!e&&getComputedStyle(e).display!=='none'})")
    check(L + 'VAT: no chart or ? button beside the panels, no History chart button', st == [False, False, False], st)
    st = await p.evaluate("""(()=>{switchMode('equation');const base=el=>{const m=document.createElement('span');m.style.cssText='display:inline-block;width:0;height:0;vertical-align:baseline';el.appendChild(m);const y=m.getBoundingClientRect().top;m.remove();return y};
      const t=document.querySelector('.mode-tab.active');return Math.abs(base(t.querySelector('.eq-icon'))-base(t.querySelector('.mode-tab-label')))})()""")
    check(L + 'the Equations icon x= sits on the same line as its name', st < 0.5, st)
    await p.click('#themeButton')
    await p.hover('#themeButton')
    await p.wait_for_timeout(250)
    st = await p.evaluate("[getComputedStyle(themeButton).backgroundColor,getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()]")
    acc = await p.evaluate(f"(()=>{{const d=document.createElement('div');d.style.color='{st[1]}';document.body.appendChild(d);const c=getComputedStyle(d).color;d.remove();return c}})()")
    check(L + 'the theme button stays lit under the mouse while its menu is open', st[0] == acc, [st, acc])
    await p.evaluate("closeThemeMenu()")
    await p.evaluate("switchMode('graph')")
    await p.wait_for_timeout(250)
    check(L + 'Graph: its key points', await p.evaluate("sideWorkTitle.textContent") == 'Key points' and await p.evaluate("document.querySelectorAll('#sideWorkBody .graph-point-line').length") >= 3)
    await p.evaluate("setLanguage('el')")
    await p.wait_for_timeout(900)
    await p.evaluate("switchMode('calc')")
    await p.wait_for_timeout(100)
    check(L + 'a language switch reaches the panels', await p.evaluate("[sideHistoryTitle.textContent,sideWorkTitle.textContent]") == ['Ιστορικό', 'Πώς υπολογίστηκε;'], await p.evaluate("[sideHistoryTitle.textContent,sideWorkTitle.textContent]"))
    pos = "[...document.querySelectorAll('#sideHistoryTitle,#sideHistoryList,#clearHistory')].map(e=>Math.round(e.getBoundingClientRect().top))"
    before = await p.evaluate(pos)
    await p.click('#clearHistory')
    await p.wait_for_timeout(250)
    st = await p.evaluate("[clearHistory.textContent,clearHistory.classList.contains('armed'),document.querySelectorAll('#sideHistoryList .history-item').length>0]")
    check(L + 'Clear all asks first: the button turns into "Delete all?", nothing deleted yet', st == ['Διαγραφή όλων;', True, True], st)
    check(L + 'asking moves nothing', await p.evaluate(pos) == before, [before, await p.evaluate(pos)])
    await p.click('#clearHistory')  # the second press deletes
    await p.wait_for_timeout(150)
    check(L + 'nothing left: Clear all and the chart button are dimmed', await p.evaluate("[clearHistory.disabled,historyChartButton.disabled]") == [True, True])
    check(L + 'Delete all in the History panel', await p.evaluate("[document.querySelectorAll('#sideHistoryList .history-item').length,store.get('uc-history')]") == [0, None], await p.evaluate("[document.querySelectorAll('#sideHistoryList .history-item').length,store.get('uc-history')]"))
    for k in ['2', '+', '2']:
        await p.keyboard.type(k)
    await p.keyboard.press('Enter')
    await p.set_viewport_size({'width': 1100, 'height': 800})
    await p.wait_for_timeout(250)
    st = await p.evaluate("[getComputedStyle(historyButton).display!=='none',getComputedStyle(howButton).display!=='none',!!document.querySelector('#historyPanel #historyClearWrap'),!!document.querySelector('#historyPanel #historyChartWrap')]")
    check(L + 'no panels: the History and ? buttons are back, and the sheet has Clear all and the chart again', st == [True, True, True, True], st)
    check(L + 'no room, no panels', await p.evaluate("[document.documentElement.classList.contains('side-panels'),getComputedStyle(sideWork).display]") == [False, 'none'])
    await p.context.close()
    p = await new_page(browser, url, 'en', 'dark', phone=True)
    await p.wait_for_timeout(100)
    check('[side panels phone] none on a phone', not await p.evaluate("document.documentElement.classList.contains('side-panels')"))
    st = await p.evaluate("(()=>{installButton.classList.remove('hidden');fitBrand();const n=document.querySelector('.brand-name'),r=s=>document.querySelector(s).getBoundingClientRect();return [n.scrollWidth<=n.clientWidth+1,r('#modesButton').top<r('#calculatorCard').top,r('#modesButton').right<=r('#langButton').left]})()")
    check('[side panels phone] All modes at the top before EN; with Install too the name shrinks instead of being cut', st == [True, True, True], st)
    bg = "getComputedStyle(document.getElementById('themeButton')).backgroundColor"
    plain = await p.evaluate(bg)
    await p.tap('#themeButton')
    await p.wait_for_timeout(300)
    lit = await p.evaluate(bg)
    await p.evaluate("closeThemeMenu()")
    await p.wait_for_timeout(300)
    check('[side panels phone] the theme button is lit while its menu is open, and not after', lit != plain and await p.evaluate(bg) == plain, [plain, lit])
    await p.dispatch_event('#langButton', 'pointerdown')
    check('[side panels phone] a top button shows it is pressed', await p.evaluate("langButton.classList.contains('pressed')"))
    await p.dispatch_event('#langButton', 'pointerup')
    await p.wait_for_timeout(250)
    check('[side panels phone] and lets go', not await p.evaluate("langButton.classList.contains('pressed')"))
    await p.context.close()


async def memory_keys(browser, url):
    """Memory: MS, M+, M−, MR, MC, the first row of the scientific keys, kept across visits, shown beside f(x), Ctrl shortcuts."""
    L = '[memory] '
    p = await new_page(browser, url, 'en', 'dark')
    check(L + 'the basic calculator has no memory keys', await p.evaluate("document.querySelectorAll('#keypad [data-mem]').length") == 0)
    await p.evaluate("toggleSci()")
    st = await p.evaluate("[...document.querySelectorAll('#keypad .mem-key')].map(b=>{const r=document.createRange();r.selectNodeContents(b);return Math.round(r.getBoundingClientRect().top-b.getBoundingClientRect().top)})")
    check(L + 'MC and MR (dimmed) line up with M+ M− MS', len(set(st)) == 1, st)
    check(L + 'f(x): MC MR M+ M− MS are the first row of the scientific keys', await p.evaluate("[...document.querySelectorAll('#keypad .sci-key')].slice(0,5).map(b=>b.textContent)") == ['MC', 'MR', 'M+', 'M−', 'MS'])
    mem = "[localStorage.getItem('uc-memory'),document.querySelector('.mem-chip')?.textContent||'',document.querySelector('.mem-key[data-mem=\"mr\"]').classList.contains('mem-empty')]"
    check(L + 'nothing in memory: MR and MC look empty, no chip', await p.evaluate(mem) == [None, '', True])
    await p.keyboard.type('450+380')
    await p.keyboard.press('Enter')
    await p.click('.mem-key[data-mem="ms"]')
    st = await p.evaluate(mem)
    check(L + 'MS keeps the result; the chip shows it', st[0].startswith('830') and st[1] == 'M 830' and not st[2], st)
    await p.keyboard.type('20')
    await p.click('.mem-key[data-mem="m+"]')
    check(L + 'M+ adds the number being typed', await p.evaluate("fmt(memory)") == '850')
    await p.keyboard.type('5')
    check(L + 'after a memory key the next digit starts a new number', await p.evaluate(R) == '5', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.keyboard.type('2*')
    await p.click('.mem-key[data-mem="mr"]')
    await p.keyboard.press('Enter')
    check(L + 'MR brings it back into a calculation', await p.evaluate(R) == '1.700', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.keyboard.type('1/3')
    await p.keyboard.press('Enter')
    await p.click('.mem-key[data-mem="m-"]')
    check(L + 'M− takes the result away, exactly', await p.evaluate("ratEq(memory,ratFromString('849').n?ratSub(ratFromString('850'),ratDiv(rat(1n),rat(3n))):null)"))
    await p.reload()
    await p.wait_for_timeout(300)
    check(L + 'kept across visits', await p.evaluate("fmt(memory)") == '849,666667' and await p.evaluate("document.querySelector('.mem-chip').textContent") == 'M 849,666667')
    await p.keyboard.press('Control+l')
    check(L + 'Ctrl+L clears it (MC)', await p.evaluate(mem) == [None, '', True])
    await p.keyboard.type('7')
    await p.keyboard.press('Control+m')
    await p.keyboard.press('Control+p')
    await p.keyboard.press('Escape')
    await p.keyboard.press('Control+r')
    check(L + 'Ctrl+M stores, Ctrl+P adds, Ctrl+R recalls', await p.evaluate(R) == '14', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.click('.mem-key[data-mem="mc"]')
    await p.click('.mem-key[data-mem="mr"]')
    check(L + 'MR with nothing in memory does nothing', await p.evaluate(R) == '0')
    await p.keyboard.type('9')
    await p.keyboard.press('Control+m')
    await p.evaluate("toggleSci()")
    check(L + 'scientific off: no memory keys, the chip still shows what is kept', await p.evaluate("[document.querySelectorAll('#keypad [data-mem]').length,document.querySelector('.mem-chip')?.textContent]") == [0, 'M 9'])
    await p.evaluate("memKey('mc');switchMode('units')")
    check(L + 'other modes have no memory keys', await p.evaluate("document.querySelectorAll('[data-mem]').length") == 0)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def no_magnifier(browser, url):
    """iPhone: a long press or a fast double tap on a key never starts a text selection (the magnifier bubble). Each key
    holds a hidden switch for the tap tick; it, read-only tool fields (phones) and everything else can't be selected."""
    L = '[no magnifier] '
    p = await new_page(browser, url, 'en', 'dark', phone=True)
    st = await p.evaluate("""(()=>{const key=document.querySelector('#keypad [data-value="7"]');
      const l=document.createElement('label'),i=document.createElement('input');l.className='key-tick';i.type='checkbox';i.setAttribute('switch','');l.appendChild(i);key.appendChild(l);
      const sel=e=>{const ev=new Event('selectstart',{bubbles:true,cancelable:true});e.dispatchEvent(ev);return ev.defaultPrevented};
      const css=e=>getComputedStyle(e).webkitUserSelect||getComputedStyle(e).userSelect;
      const r=[sel(i),css(i),sel(key)];switchMode('vat');const f=document.querySelector('#amount');
      return [...r,sel(f),css(f),f.readOnly]})()""")
    check(L + 'a key, its hidden switch and a read-only field never start a selection', st == [True, 'none', True, True, 'none', True], st)
    await p.evaluate("switchMode('calc');openModes()")
    st = await p.evaluate("(()=>{const s=document.querySelector('#modesSearch'),ev=new Event('selectstart',{bubbles:true,cancelable:true});s.dispatchEvent(ev);return ev.defaultPrevented})()")
    check(L + 'a field you type in (the modes search) still can be selected', st is False, st)
    await p.evaluate("closeModes?.()")
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def more_functions(browser, url):
    """Scientific: hyp, nCr/nPr, mod, |x|, φ, the ⋯ sheet of functions and constants, all worked out exactly where possible."""
    L = '[functions] '
    p = await new_page(browser, url, 'en', 'dark')
    vals = await p.evaluate("""['5C2','5P2','10C0','3C5','17m5','-17m5','7.5m2','2×4C2','cot(45)','cot(90)','sec(60)','csc(30)','acot(1)','asec(2)','acsc(2)',
      'sinh(0)','cosh(0)','tanh(0)','acosh(1)','atanh(0)','asinh(0)','abs(-2.5)','φ^2-φ','⟨c⟩','⟨NA⟩×⟨k⟩÷⟨R⟩'].map(e=>{try{return formatRat(evalExpr(e))}catch(x){return x.message}})""")
    want = ['10', '20', '1', '0', '2', '3', '1,5', '12', '1', '0', '2', '2', '45', '60', '30', '0', '1', '0', '0', '0', '0', '2,5', '1', '299.792.458', '1']
    check(L + 'nCr, nPr, mod, cot/sec/csc and inverses, hyperbolic, |x|, φ, constants', vals == want, list(zip(vals, want)))
    vals = await p.evaluate("['log₂(8)','log₂(0.25)','log₂(1)','log₂(1024)','log₂(10)','log₂(-8)','2^10','log₂(0)'].map(e=>{try{return fmt(evalExpr(e))}catch(x){return x.message}})")
    check(L + 'log₂: exact for powers of 2, complex for a negative number, an error at 0', vals == ['3', '-2', '0', '10', '3,321928', '3 + 4,53236i', '1.024', 'MATH'], vals)
    st = await p.evaluate("(()=>{clearAll();sciKey('rand');const a=current;clearAll();digit('2');operator('×');sciKey('rand');const b=expression;equals();return [a,b,lastResult&&ratToFloat(lastResult)]})()")
    check(L + 'Rand types a number from 0 to 1 with up to 10 decimals, and works in a calculation', bool(re.fullmatch(r'0(\.\d{1,10})?', st[0])) and st[1] == '2×' and 0 <= st[2] < 2, st)
    st = await p.evaluate("(()=>{clearAll();digit('5');sciKey('close');return expression+current})()")
    check(L + ') with nothing open does nothing', st == '5', st)
    st = await p.evaluate("(()=>{clearAll();digit('8');sciKey('log2');equals();return howData.steps.map(s=>s.title+' | '+s.text)})()")
    check(L + 'the working of log₂(8) checks it by hand: 2³ = 8', any('2³ = 8' in x and 'log₂(8) = 3' in x for x in st), st)
    errs = await p.evaluate("['5.5C2','-1C1','5m0','acosh(0.5)','atanh(1)','coth(0)','csc(0)'].map(e=>{try{return formatRat(evalExpr(e))}catch(x){return x.message}})")
    check(L + 'outside their domain they say why', errs == ['MATH', 'MATH', 'DIV0', 'MATH', 'MATH', 'MATH', 'MATH'], errs)
    await p.evaluate("toggleSci()")
    await p.click('[data-sci="hyp"]')
    check(L + 'hyp turns sin cos tan into sinh cosh tanh', await p.evaluate("[...document.querySelectorAll('#keypad [data-sci]')].slice(2,5).map(b=>b.textContent)") == ['sinh', 'cosh', 'tanh'])
    await p.click('[data-sci="2nd"]')
    check(L + 'and 2nd into their inverses', await p.evaluate("document.querySelector('[data-sci=\"asinh\"]').textContent") == 'sinh⁻¹')
    await p.click('[data-sci="2nd"]')
    await p.keyboard.type('1')
    await p.click('[data-sci="sinh"]')
    await p.keyboard.press('Enter')
    check(L + '1 sinh = 1,175201 (or 1,1752011936 when it fits)', await p.evaluate(R) in ('1,175201', '1,1752011936'), await p.evaluate(R))
    await p.click('[data-sci="hyp"]')
    await p.keyboard.press('Escape')
    # Greek: the key labels stay (the owner's choice), screen readers hear them in Greek; Greek unit names (no English left)
    await p.evaluate("setLanguage('el')")
    await p.wait_for_timeout(400)  # the switch runs in a view transition
    st = await p.evaluate("['2nd','angle','hyp','ee','sin','pi'].map(k=>{const b=document.querySelector('#keypad [data-sci=\"'+k+'\"]');return [b.textContent,b.getAttribute('aria-label')]})")
    check(L + 'Greek: hyp, 2nd, Deg, EE keep their labels, sin and π are named in Greek', st == [['2nd', 'Δεύτερες συναρτήσεις'], ['Deg', 'Μοίρες (πάτα για ακτίνια)'], ['hyp', 'Υπερβολικές συναρτήσεις'], ['EE', 'Επί 10 εις τη δύναμη'], ['sin', 'Ημίτονο'], ['π', 'Πι']], st)
    st = await p.evaluate("[UNIT_LABELS.energy.kWh[0],UNIT_LABELS.time.ms[0],UNIT_LABELS.temperature.K[0],UNIT_LABELS.length.m[1],Object.values(UNIT_LABELS).flatMap(c=>Object.values(c).map(x=>x[0])).filter(n=>/[a-z]{3}/.test(n)&&!/^(Bit|Byte|PSI)$/.test(n))]")
    check(L + 'Greek unit names: Κιλοβατώρα, Χιλιοστό δευτ., Κέλβιν; English ones say metre', st == ['Κιλοβατώρα', 'Χιλιοστό δευτ.', 'Κέλβιν', 'Metre', []], st)
    await p.evaluate("setLanguage('en')")
    await p.wait_for_timeout(400)
    for k in ['5']:
        await p.keyboard.type(k)
    await p.click('[data-sci="ncr"]')
    await p.keyboard.type('2')
    check(L + 'nCr shows as 5C2', await p.evaluate(R) == '5C2', await p.evaluate(R))
    await p.keyboard.press('Enter')
    st = await p.evaluate("[document.querySelector('#result').textContent,howData.steps[0].text]")
    check(L + '5C2 = 10, written out in the working', st == ['10', '5 C 2 = 5! ÷ (2! × 3!) = 10'], st)
    await p.click('[data-sci="mod"]')
    await p.keyboard.type('4')
    check(L + 'mod after a result goes on from it', await p.evaluate(R) == '10 mod 4', await p.evaluate(R))
    await p.keyboard.press('Enter')
    check(L + '10 mod 4 = 2', await p.evaluate(R) == '2')
    await p.keyboard.press('Escape')
    await p.keyboard.type('2')
    await p.click('[data-sci="more"]')
    check(L + '⋯ opens the sheet with its groups', await p.evaluate("[document.querySelector('#howModal').classList.contains('fn-open'),document.querySelectorAll('#howContent .fn-group').length,document.querySelectorAll('#howContent .fn-const').length]") == [True, 5, 44])
    await p.keyboard.type('speed light')
    check(L + 'the search finds the speed of light', await p.evaluate("[...document.querySelectorAll('#howContent [data-fn]')].filter(b=>!b.hidden).map(b=>b.dataset.fn)") == ['const:c'])
    await p.keyboard.press('Enter')
    st = await p.evaluate("[document.querySelector('#howModal').classList.contains('hidden'),document.querySelector('#result').textContent]")
    check(L + 'Enter puts it in, after × , and closes the sheet', st == [True, '2×c'], st)
    await p.keyboard.press('Backspace')
    check(L + '⌫ removes a constant whole', await p.evaluate("expression+current") == '2×', await p.evaluate("expression+current"))
    await p.click('[data-sci="more"]')
    await p.click('#howContent [data-fn="acot"]')
    await p.keyboard.type('1')
    await p.keyboard.press('Enter')
    check(L + 'a function from the sheet: 2 × cot⁻¹(1) = 90', await p.evaluate("[document.querySelector('#expression').textContent,document.querySelector('#result').textContent]") == ['2×cot⁻¹(1)', '90'], await p.evaluate("[document.querySelector('#expression').textContent,document.querySelector('#result').textContent]"))
    await p.keyboard.press('Escape')
    await p.evaluate("sciKey('phi')")
    await p.keyboard.press('Enter')
    check(L + 'φ = 1,618034 (or 1,6180339887 when it fits)', await p.evaluate(R) in ('1,618034', '1,6180339887'), await p.evaluate(R))
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def live_result(browser, url):
    """While a calculation is typed its result shows under it, without =; = still does everything it did."""
    for phone in (False, True):
        L = 'live result ' + ('phone' if phone else 'desktop') + ': '
        p = await new_page(browser, url, phone=phone)
        live = "[document.querySelector('#result').textContent,document.querySelector('#resultAlt')?.textContent??null]"
        await p.keyboard.type('125*8+36')
        check(L + 'shows the result as it is typed', await p.evaluate(live) == ['125×8+36', '1.036'], await p.evaluate(live))
        above = await p.evaluate("(()=>{const a=document.querySelector('#resultAlt').getBoundingClientRect(),r=document.querySelector('#result').getBoundingClientRect(),fa=parseFloat(getComputedStyle(document.querySelector('#resultAlt')).fontSize),fr=parseFloat(getComputedStyle(document.querySelector('#result')).fontSize);return a.bottom<=r.top+1&&fa<fr})()")
        check(L + 'above the calculation and smaller', above)
        check(L + 'typing saves nothing to History', await p.evaluate("JSON.parse(store.get('uc-history')||'[]').length") == 0)
        await p.keyboard.type('+')
        check(L + 'an operator at the end keeps the last result', await p.evaluate(live) == ['125×8+36+', '1.036'])
        await p.keyboard.press('Backspace')
        await p.keyboard.press('Enter')
        await p.wait_for_timeout(60)  # an animation would still be running
        check(L + '= shows the result at once, no animation', await p.evaluate("document.querySelector('#result').getAnimations().length") == 0)
        st = await p.evaluate("[document.querySelector('#expression').textContent,document.querySelector('#result').textContent,document.querySelector('#resultAlt')?.textContent??null,document.querySelector('#howButton').classList.contains('hidden'),JSON.parse(store.get('uc-history')||'[]').length]")
        check(L + '= works as before: calculation above, result, ?, History', st == ['125×8+36', '1.036', None, False, 1], st)
        await p.keyboard.type('+5')
        check(L + 'carrying on from a result', await p.evaluate(live) == ['1.036+5', '1.041'], await p.evaluate(live))
        for keys, why in (('7', 'a number alone'), ('5/0', 'an error (shown only on =)'), ('(5)', 'a number in brackets'), ('2*', 'one number and an operator'), ('9^99999', 'too large')):
            await p.keyboard.press('Escape')
            await p.keyboard.type(keys)
            check(L + 'nothing for ' + why, await p.evaluate("document.querySelector('#resultAlt')") is None, await p.evaluate(live))
        await p.keyboard.press('Escape')
        await p.keyboard.type('(2+3')
        check(L + 'open brackets count as closed', await p.evaluate(live) == ['(2+3', '5'])
        await p.keyboard.type(')/3')
        check(L + 'Greek number format, 6 decimals', await p.evaluate(live) == ['(2+3)÷3', '1,666667'])
        await p.evaluate("setLanguage('el')")
        check(L + 'stays after a language switch', await p.evaluate(live) == ['(2+3)÷3', '1,666667'])
        await p.evaluate("switchMode('units')")
        check(L + 'only in the Calculator', await p.evaluate("document.querySelector('#resultAlt')") is None)
        await p.evaluate("switchMode('calc')")
        await p.keyboard.type('1+1')
        check(L + 'back in the Calculator it works again', await p.evaluate(live) == ['1+1', '2'], await p.evaluate(live))
        check(L + 'no page errors', not p.errors, p.errors)
        await p.context.close()


async def complex_numbers(browser, url):
    """Complex numbers: i, r∠θ, exact arithmetic, functions, a+bi / r∠θ, carrying on, History, memory, the working."""
    L = '[complex] '
    p = await new_page(browser, url, 'en', 'dark')
    vals = await p.evaluate("""['(3+2×i)×(1-i)','i×i','√(-4)','(-4)^0.5','1÷i','(3+4×i)÷(1-2×i)','e^(π×i)','ln(-1)','2∠30','2∠90','abs(3+4×i)','(1+i)^10',
      'i^i','√(i)','(2+i)-(2+i)','sin(i)','(1+i)!','5m(1+i)'].map(e=>{try{return fmt(evalExpr(e))}catch(x){return x.message}})""")
    want = ['5 − i', '-1', '2i', '2i', '-i', '-1 + 2i', '-1', '3,141593i', '1,732051 + i', '2i', '5', '32i', '0,20788', '0,707107 + 0,707107i',
            '0', '0,017454i', 'MATH', 'MATH']
    check(L + 'arithmetic exact, functions, √ and ln of negatives, polar entry', vals == want, list(zip(vals, want)))
    await p.evaluate("toggleSci()")
    await p.keyboard.type('98+25')
    check(L + 'a real calculation shows only its live result', await p.evaluate("[document.querySelector('#resultAlt')?.textContent,document.querySelector('#calculatorDisplay').classList.contains('has-alt')]") == ['123', False])
    await p.keyboard.type('i')
    check(L + 'pressing i shows the polar form at once', await p.evaluate("[document.querySelector('#result').textContent,document.querySelector('#resultAlt')?.textContent]") == ['98+25i', '101,138519 ∠ 14,311041°'])
    await p.keyboard.press('Enter')
    check(L + '98 + 25i: both forms on screen, ? explains the polar form', await p.evaluate("[document.querySelector('#result').textContent,document.querySelector('#resultAlt')?.textContent,document.querySelector('#howButton').classList.contains('hidden'),howData.steps.map(s=>s.title)]") == ['98 + 25i', '101,138519 ∠ 14,311041°', False, ['Polar form: size ∠ angle']])
    await p.evaluate("switchMode('vat')")
    check(L + 'other modes never show the line', await p.evaluate("document.querySelector('#resultAlt')") is None)
    await p.evaluate("switchMode('calc')")
    await p.keyboard.press('Escape')
    await p.evaluate("toggleSci()")
    check(L + 'real calculations are unchanged (√2, ln 2, (−8)^(1/3))', await p.evaluate("['√(2)','ln(2)','(-8)^(1÷3)'].map(e=>fmt(evalExpr(e)))") == ['1,414214', '0,693147', '-2'])
    await p.evaluate("toggleSci()")
    for k in ['(', '3', '+', '2']:
        await p.keyboard.type(k)
    await p.keyboard.type('i')
    await p.keyboard.type(')*(1-')
    await p.click('[data-sci="i"]')
    await p.keyboard.type(')')
    check(L + 'typed with the i key and the keyboard, shown as 2i', await p.evaluate(R) == '(3+2i)×(1−i)', await p.evaluate(R))
    check(L + 'while typing, the line under it shows the value in both forms', await p.evaluate("document.querySelector('#resultAlt')?.textContent") == '= 5 − i  ·  5,09902 ∠ -11,309932°')
    await p.keyboard.press('Enter')
    check(L + '(3 + 2i)(1 − i) = 5 − i, with r ∠ θ under it, no button to press', await p.evaluate("[document.querySelector('#result').textContent,document.querySelector('#resultAlt')?.textContent,document.querySelectorAll('.cx-chip').length]") == ['5 − i', '5,09902 ∠ -11,309932°', 0])
    st = await p.evaluate("[howData.formula,howData.steps.map(s=>s.title)]")
    check(L + 'the working multiplies them out (i² = −1), then gives size and angle', st == ['(3 + 2i) × (1 − i)', ['Multiply (i² = −1)', 'Polar form: size ∠ angle']], st)
    st = await p.evaluate("howData.steps[1].text")
    check(L + 'r = √(5² + (-1)²), θ = atan2(-1; 5)', st == 'r = √(5² + (−1)²) = 5,09902… · θ = atan2(−1; 5) = −11,309932…°', st)
    await p.keyboard.type('*2')
    check(L + 'carried on whole: (5−i)×2', await p.evaluate(R) == '(5−i)×2', await p.evaluate(R))
    await p.keyboard.press('Enter')
    check(L + '= 10 − 2i', await p.evaluate(R) == '10 − 2i')
    st = await p.evaluate("historyItems()[0]")
    check(L + 'History keeps it written out', st['expression'] == '(5-1×i)×2' and st['result'] == '10|-2' and st['shown'] == '(5−i)×2', st)
    await p.click('.mem-key[data-mem="ms"]')
    check(L + 'memory keeps a complex number', await p.evaluate("[localStorage.getItem('uc-memory'),document.querySelector('.mem-chip').textContent]") == ['10|-2', 'M 10 − 2i'])
    await p.keyboard.press('Escape')
    await p.click('.mem-key[data-mem="mr"]')
    await p.keyboard.type('+1')
    await p.keyboard.press('Enter')
    check(L + 'MR brings it back: 11 − 2i', await p.evaluate(R) == '11 − 2i', await p.evaluate(R))
    await p.keyboard.press('Escape')
    await p.keyboard.type('2')
    await p.click('[data-sci="polar"]')
    await p.keyboard.type('90')
    await p.keyboard.press('Enter')
    check(L + '2∠90 = 2i exactly', await p.evaluate("[document.querySelector('#expression').textContent,document.querySelector('#result').textContent,howData.steps[0].title]") == ['2∠90', '2i', 'Polar form: r(cos θ + i sin θ)'])
    await p.keyboard.press('Escape')
    # (5 + 5i) × 1∠45 with the ∠ key: sin 45° and cos 45° are the same number, so no 5 × 10⁻¹⁵ is left in the real part
    await p.keyboard.type('(5+5')
    await p.click('[data-sci="i"]')
    await p.keyboard.type(')*1')
    await p.click('[data-sci="polar"]')
    await p.keyboard.type('45')
    await p.keyboard.press('Enter')
    st = await p.evaluate("[document.querySelector('#expression').textContent,document.querySelector('#result').textContent,document.querySelector('#resultAlt')?.textContent,!!howData&&howData.steps.map(s=>s.title)]")
    check(L + '(5 + 5i) × 1∠45 = 7,071068i, with its working', st[:3] == ['(5+5i)×1∠45', '7,071068i', '7,071068 ∠ 90°'] and st[3] and 'Polar form: r(cos θ + i sin θ)' in st[3], st)
    check(L + 'sin 45° − cos 45° = 0, sin 135° = cos 45°, cos 225° = −sin 45°', await p.evaluate("['sin(45)-cos(45)','sin(135)-cos(45)','cos(225)+sin(45)','sin(60)-cos(30)','(5+5×i)×1∠135'].map(e=>fmt(evalExpr(e)))") == ['0', '0', '0', '0', '-7,071068'])
    check(L + 'Rand is the ∠ key\'s 2nd', await p.evaluate("(()=>{sciSecond=true;renderCalcKeypad();const k=[document.querySelector('[data-sci=rand]')?.textContent,document.querySelector('[data-sci=i]')?.textContent];sciSecond=false;renderCalcKeypad();return k})()") == ['Rand', 'i'])
    await p.keyboard.press('Escape')
    await p.keyboard.type('2')
    await p.click('[data-sci="polar"]')
    await p.keyboard.type('90')
    await p.keyboard.press('Enter')
    await p.keyboard.press('Escape')
    await p.evaluate("historyClick({target:document.querySelector('#historyList .history-main')})")
    check(L + 'a complex calculation comes back from History', await p.evaluate(R) == '2i')
    await p.reload()
    await p.wait_for_timeout(300)
    check(L + 'History and memory survive a reload', await p.evaluate("[document.querySelector('#historyList .history-result').textContent,document.querySelector('.mem-chip').textContent]") == ['2i', 'M 10 − 2i'])
    await p.evaluate("memKey('mc')")
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()
    # Scientific on short phones (Pixel 9a ~412×780, 360×640): the result and its polar line don't overlap
    for w, h in ((412, 780), (360, 640)):
        p = await new_page(browser, url, 'en', 'dark', phone=True, size=(w, h))
        await p.evaluate("store.set('uc-sci','1');sciMode=true;renderCalcKeypad();expression='(9+9×i)×5';current='';equals();fitLayout()")
        await p.wait_for_timeout(200)
        box = await p.evaluate("""(()=>{const r=document.querySelector('#result').getBoundingClientRect(),a=document.querySelector('#resultAlt').getBoundingClientRect(),
          d=document.querySelector('#calculatorDisplay').getBoundingClientRect();return [Math.round(r.bottom-a.top),Math.round(a.bottom-d.bottom),Math.round(r.height)]})()""")
        check(L + f'{w}×{h} Scientific: result and polar line apart, inside the display', box[0] <= 0 and box[1] <= 0 and box[2] >= 26, box)
        await p.context.close()


async def numbers_equations(browser, url):
    """Numbers (GCD and LCM, prime factors and divisors) and Equations (ax² + bx + c = 0 with complex roots, a 2×2 system),
    typed on the keypad, in both languages, with the working and History."""
    L = '[numbers & equations] '
    p = await new_page(browser, url, 'en', 'dark')
    run = """([m,k,f])=>{switchMode(m);setToolKind(m,k);for(const[id,v] of Object.entries(f)){const e=document.getElementById(id);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}
      return [document.querySelector('#result').textContent,document.querySelector('#expression').textContent]}"""
    cases = [('numbers', 'gcd', {'numA': '48', 'numB': '18', 'numC': '30'}, ['GCD 6 · LCM 720', '48 = 2⁴ × 3 · 18 = 2 × 3² · 30 = 2 × 3 × 5']),
             ('numbers', 'gcd', {'numA': '12', 'numB': '35', 'numC': ''}, ['GCD 1 · LCM 420', '12 = 2² × 3 · 35 = 5 × 7']),
             ('numbers', 'factors', {'numN': '360'}, ['2³ × 3² × 5', 'Divisors: 24 · sum 1.170']),
             ('numbers', 'factors', {'numN': '97'}, ['97', 'A prime number']),
             ('numbers', 'factors', {'numN': '600851475143'}, ['71 × 839 × 1.471 × 6.857', 'Divisors: 16 · sum 610.544.148.480']),
             ('numbers', 'factors', {'numN': '999999794345459'}, ['3.162.277 × 316.227.767', 'Divisors: 4 · sum 1.000.000.113.735.504']),
             ('equation', 'quad', {'eqA': '1', 'eqB': '2', 'eqC': '-1'}, ['x₁ = 0,414214, x₂ = -2,414214', 'Δ = 8 · two real roots']),
             ('equation', 'quad', {'eqA': '1', 'eqB': '2', 'eqC': '5'}, ['x₁ = -1 + 2i, x₂ = -1 − 2i', 'Δ = -16 · two complex roots']),
             ('equation', 'quad', {'eqA': '1', 'eqB': '-2', 'eqC': '1'}, ['x = 1', 'Δ = 0 · one double root']),
             ('equation', 'quad', {'eqA': '2', 'eqB': '', 'eqC': '-8'}, ['x₁ = 2, x₂ = -2', 'Δ = 64 · two real roots']),
             ('equation', 'quad', {'eqA': '0', 'eqB': '2', 'eqC': '-4'}, ['x = 2', 'Linear (a = 0)']),
             ('equation', 'sys2', {'sxA1': '2', 'sxB1': '1', 'sxC1': '5', 'sxA2': '1', 'sxB2': '-1', 'sxC2': '1'}, ['x = 2, y = 1', 'D = -3']),
             ('equation', 'sys2', {'sxA1': '1', 'sxB1': '1', 'sxC1': '2', 'sxA2': '2', 'sxB2': '2', 'sxC2': '4'}, ['Infinitely many solutions', 'D = 0']),
             ('equation', 'sys2', {'sxA1': '1', 'sxB1': '1', 'sxC1': '2', 'sxA2': '2', 'sxB2': '2', 'sxC2': '5'}, ['No solution', 'D = 0'])]
    bad = []
    for m, k, f, want in cases:
        got = await p.evaluate(run, [m, k, f])
        if got != want:
            bad.append((k, f, got, want))
    check(L + 'GCD/LCM, prime factors (big ones too), quadratic (complex, double, linear), 2×2 system', not bad, bad)
    st = await p.evaluate("[howData.formula,howData.steps.map(s=>s.title).join(' | ')]")
    check(L + 'the system has its working (Cramer)', st[0] and 'D' in st[1], st)
    await p.evaluate(run, ['equation', 'quad', {'eqA': '1', 'eqB': '0', 'eqC': '-2'}])
    st = await p.evaluate("howData.steps.map(s=>s.text||'').join(' | ')")
    check(L + 'the working gives the exact roots: ±√2', '√2' in st, st)
    # typed on the keypad: ± for a negative coefficient; the counting fields take no comma
    await p.evaluate("switchMode('equation');setToolKind('equation','quad')")
    await p.click('.tool-key[data-action="clear-all"]')
    await p.click('#eqA')
    for k in ['1']:
        await p.click(f'#keypad [data-value="{k}"]')
    await p.click('#eqB')
    await p.click('#keypad [data-value="4"]')
    await p.click('#eqC')
    await p.click('#keypad [data-value="3"]')
    await p.click('#keypad [data-value="-"]')
    check(L + 'typed with ± : x² + 4x − 3', await p.evaluate("[eqC.value,document.querySelector('#result').textContent]") == ['-3', 'x₁ = 0,645751, x₂ = -4,645751'], await p.evaluate("[eqC.value,document.querySelector('#result').textContent]"))
    await p.evaluate("switchMode('numbers');setToolKind('numbers','factors')")
    await p.click('.tool-key[data-action="clear-all"]')
    await p.click('#numN')
    for k in ['1', '2']:
        await p.click(f'#keypad [data-value="{k}"]')
    await p.keyboard.type(',5')
    check(L + 'a number to factor takes no comma', await p.evaluate("numN.value") == '125', await p.evaluate("numN.value"))
    check(L + '125 = 5³', await p.evaluate("document.querySelector('#result').textContent") == '5³')
    await p.evaluate("setLanguage('el')")
    await p.wait_for_timeout(500)
    check(L + 'Greek after a live switch', await p.evaluate("[document.querySelector('#expression').textContent,document.querySelector('[data-tab=\\'numbers\\']')?.textContent||MODE_TRANSLATIONS.numbers[0]]") == ['Διαιρέτες: 4 · άθροισμα 156', 'Αριθμοί'],
          await p.evaluate("[document.querySelector('#expression').textContent]"))
    await p.evaluate("switchMode('calc')")
    st = await p.evaluate("(JSON.parse(localStorage.getItem('uc-history-modes')||'{}').numbers||[]).length")
    check(L + 'History keeps the factorisation when leaving the mode', st >= 1, st)
    await p.evaluate("setLanguage('en')")
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def statistics(browser, url):
    """Statistics: numbers added one at a time (keypad Add, Enter) or pasted, taken out by a tap or brought back with ⌫;
    average, median, both standard deviations, min, max, sum; the working, History, Greek, AC."""
    L = '[statistics] '
    p = await new_page(browser, url, 'en', 'dark')
    add = """(vs)=>{switchMode('stats');for(const v of vs){statX.value=v;statX.dispatchEvent(new Event('input',{bubbles:true}));statAdd()}
      return [document.querySelector('#result').textContent,document.querySelector('#expression').textContent,[...document.querySelectorAll('#statDetails strong')].map(s=>s.textContent)]}"""
    got = await p.evaluate(add, ['2', '4', '4', '4', '5', '5', '7', '9'])
    check(L + 'average, median, s, σ, min, max, sum', got == ['5', 'Average of 8 numbers', ['4,5', '2,13809', '2', '2', '9', '40']], got)
    st = await p.evaluate("[howData.steps.length,howData.steps.map(s=>s.title).join(' | '),howData.steps.map(s=>s.text).join(' | ')]")
    check(L + 'the working: sum, average, median, variance, both deviations, range, mode', st[0] >= 9 and 'Median' in st[1] and 'Mode' in st[1] and '4 (3 times)' in st[2], st)
    chips = "[...document.querySelectorAll('#statList .stat-chip')].map(c=>c.firstChild.textContent)"
    await p.click('.tool-key[data-action="clear-all"]')
    check(L + 'AC empties the list', await p.evaluate(chips) == [] and await p.evaluate("document.querySelector('#result').textContent") == '0')
    # the keypad: digits, comma, ±, Add; Add with nothing typed does nothing
    for k in ['1', '2', ',', '5']:
        await p.click(f'#keypad [data-value="{k}"]')
    await p.click('#keypad [data-value="-"]')
    await p.click('#keypad .stat-add')
    await p.click('#keypad .stat-add')
    for k in ['1', '0', '0', '0']:
        await p.click(f'#keypad [data-value="{k}"]')
    await p.keyboard.press('Enter')
    await p.keyboard.type('3')
    await p.keyboard.press('Enter')
    check(L + 'typed with the keypad (± too) and Enter; Add on an empty field adds nothing', await p.evaluate(chips) == ['-12,5', '1.000', '3'], await p.evaluate(chips))
    await p.keyboard.press('Backspace')
    st = await p.evaluate("[statX.value," + chips + "]")
    check(L + '⌫ on an empty field brings the last number back', st == ['3', ['-12,5', '1.000']], st)
    await p.click('#statList .stat-chip[data-i="0"]')
    check(L + 'a tap on a number takes it out', await p.evaluate(chips) == ['1.000'], await p.evaluate(chips))
    await p.evaluate("""(()=>{const dt=new DataTransfer();dt.setData('text/plain','1,5\\n2\\n2,5\\n');statX.value='';
      statX.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))})()""")
    check(L + 'a pasted column adds every number', await p.evaluate(chips) == ['1.000', '1,5', '2', '2,5'], await p.evaluate(chips))
    got = await p.evaluate(add, [])
    check(L + 'the median of an even count, s needs 2 numbers', got[0] == '251,5' and got[2][0] == '2,25', got)
    got = await p.evaluate("(()=>{clearToolFields();statX.value='7';statX.dispatchEvent(new Event('input',{bubbles:true}));statAdd();return [...document.querySelectorAll('#statDetails strong')].map(s=>s.textContent)})()")
    check(L + 'one number: no sample deviation (–), σ = 0', got == ['7', '–', '0', '7', '7', '7'], got)
    await p.evaluate(add, ['10', '20'])
    await p.evaluate("setLanguage('el')")
    await p.wait_for_timeout(300)
    st = await p.evaluate("[document.querySelector('#expression').textContent,document.querySelector('#keypad .stat-add').textContent,document.querySelector('#statDetails span').textContent," + chips + "]")
    check(L + 'Greek after a live switch, the list kept', st == ['Μέσος όρος 3 αριθμών', 'Προσθήκη', 'Διάμεσος', ['7', '10', '20']], st)
    await p.evaluate("setLanguage('en');switchMode('calc')")
    entry = await p.evaluate("(JSON.parse(localStorage.getItem('uc-history-modes')||'{}').stats||[])[0]")
    check(L + 'History keeps the list when leaving', bool(entry) and entry['inputs'].get('statList') == '7;10;20', entry)
    await p.evaluate("restoreModeEntry((JSON.parse(localStorage.getItem('uc-history-modes')).stats)[0])")
    st = await p.evaluate("[mode," + chips + ",document.querySelector('#result').textContent]")
    check(L + 'tapping it in History brings the numbers back', st == ['stats', ['7', '10', '20'], '12,333333'], st)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def programmer(browser, url):
    """Programmer: one number in decimal, hex, binary and octal; typed in any field (keypad, keyboard, paste), the others
    follow; keys a base hasn't got are refused; up to 64 bits; the working, Greek, History, AC."""
    L = '[programmer] '
    p = await new_page(browser, url, 'en', 'dark')
    put = """([id,v])=>{switchMode('prog');const e=document.getElementById(id);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}));
      return [progDec.value,progHex.value,progBin.value,progOct.value,document.querySelector('#result').textContent,document.querySelector('#expression').textContent]}"""
    got = await p.evaluate(put, ['progDec', '255'])
    check(L + '255 in every base', got == ['255', 'FF', '1111 1111', '377', 'FF', 'Hexadecimal · 8 bits'], got)
    st = await p.evaluate("howData.steps.map(s=>s.text).join(' | ')")
    check(L + 'the working divides by the base', '255 ÷ 2 = 127, remainder 1' in st and '→ 1111 1111₂' in st, st)
    got = await p.evaluate(put, ['progBin', '1010'])
    check(L + 'typed in binary', got == ['10', 'A', '1010', '12', '10', 'Decimal · 4 bits'], got)
    st = await p.evaluate("howData.steps[0].text")
    check(L + 'the working: each digit times its place', st == '1 × 2³ + 0 × 2² + 1 × 2¹ + 0 × 2⁰', st)
    got = await p.evaluate(put, ['progHex', '0x1f'])
    check(L + 'a pasted 0x1f', got[:2] == ['31', '1F'], got)
    await p.click('.tool-key[data-action="clear-all"]')
    check(L + 'AC empties every field', await p.evaluate("[progDec.value,progHex.value,progBin.value,progOct.value,document.querySelector('#result').textContent]") == ['', '', '', '', '0'])
    await p.click('#progHex')
    for k in ['A', 'B', '1']:
        await p.click(f'#keypad [data-value="{k}"]')
    check(L + 'hex on the keypad', await p.evaluate("[progHex.value,progDec.value]") == ['AB1', '2.737'], await p.evaluate("[progHex.value,progDec.value]"))
    await p.click('#progBin')
    st = await p.evaluate("[...document.querySelectorAll('#keypad .key-off')].map(b=>b.dataset.value).join('')")
    check(L + 'binary: only 0 and 1 are lit', st == '23456789ABCDEF' or sorted(st) == sorted('23456789ABCDEF'), st)
    before = await p.evaluate("progBin.value")
    await p.click('#keypad [data-value="7"]')
    await p.click('#keypad [data-action="backspace"]')
    check(L + 'a digit binary hasn\'t got is refused; ⌫ removes the last bit', await p.evaluate("[progBin.value,progDec.value]") == ['101 0101 1000', '1.368'], [before, await p.evaluate("[progBin.value,progDec.value]")])
    for _ in range(12):
        await p.click('#keypad [data-action="backspace"]')
    st = await p.evaluate("[progDec.value,progHex.value,progBin.value,progOct.value,document.querySelector('#result').textContent]")
    check(L + '⌫ to the last digit empties all four fields', st == ['', '', '', '', '0'], st)
    await p.evaluate(put, ['progDec', '13'])
    await p.focus('#progHex')
    await p.keyboard.press('End')
    await p.keyboard.press('Backspace')
    st = await p.evaluate("[progDec.value,progHex.value,progBin.value,progOct.value]")
    check(L + 'Backspace on a keyboard empties them too', st == ['', '', '', ''], st)
    await p.evaluate(put, ['progHex', 'FFFFFFFFFFFFFFFF'])
    await p.click('#progHex')
    await p.click('#keypad [data-value="F"]')
    st = await p.evaluate("[progHex.value,progDec.value]")
    check(L + '64 bits at most', st == ['FFFF FFFF FFFF FFFF', '18.446.744.073.709.551.615'], st)
    await p.click('.tool-key[data-action="clear-all"]')
    await p.focus('#progHex')
    await p.keyboard.type('c0fg')
    check(L + 'typed on a keyboard: a-f become A-F, g is refused', await p.evaluate("[progHex.value,progDec.value]") == ['C0F', '3.087'], await p.evaluate("[progHex.value,progDec.value]"))
    await p.evaluate("setLanguage('el')")
    await p.wait_for_timeout(300)
    st = await p.evaluate("[document.querySelector('#expression').textContent,document.querySelector('#progBin').closest('.tool-field').querySelector('span').textContent,progHex.value]")
    check(L + 'Greek after a live switch', st == ['Δεκαδικό · 12 bit', 'Δυαδικό', 'C0F'], st)
    await p.evaluate("setLanguage('en');switchMode('calc')")
    await p.evaluate("restoreModeEntry((JSON.parse(localStorage.getItem('uc-history-modes')).prog)[0])")
    st = await p.evaluate("[mode,progHex.value,progDec.value,document.querySelector('#result').textContent]")
    check(L + 'History brings it back', st == ['prog', 'C0F', '3.087', '3.087'], st)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def transfer(browser, url):
    """Transfer: how long a size takes at a speed (200 GB at 1 Gbps: 26 min 40 s), the size that gets through in a time, the
    speed a transfer needs; a unit beside each number (bits or bytes, 1000s or 1024s), kept and saved; overhead; the working;
    a paste with its unit; Greek; History; AC; the menus on a computer; a phone's keypad."""
    L = '[transfer] '
    p = await new_page(browser, url, 'en', 'dark')
    put = """([kind,units,vals])=>{if(mode!=='transfer')switchMode('transfer');if(kind)setToolKind('transfer',kind);
      for(const [id,u] of Object.entries(units||{})){const s=document.querySelector('select[data-xf="'+id+'"]');s.value=u;s.dispatchEvent(new Event('change',{bubbles:true}))}
      for(const [id,v] of Object.entries(vals||{})){const e=document.getElementById(id);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}
      return [document.querySelector('#result').textContent,document.querySelector('#expression').textContent]}"""
    shown = "[...document.querySelectorAll('#toolPanel .xf-unit b')].map(b=>b.textContent)"
    working = "howData.steps.map(s=>s.title+': '+s.text).join(' | ')"
    await p.evaluate("switchMode('transfer')")
    st = await p.evaluate(f"[toolKind.transfer,[...document.querySelectorAll('#toolPanel input[data-tool-input]')].map(i=>i.id),{shown},document.querySelector('#result').textContent,document.querySelector('select[data-xf=xfSpeed]').nextElementSibling.getAttribute('aria-label')]")
    check(L + 'opens on Time: size, speed and overhead, in GB and Mbps', st == ['time', ['xfSize', 'xfSpeed', 'xfLoss'], ['GB', 'Mbps'], '0', 'Speed: unit: Mbps'], st)
    got = await p.evaluate(put, ['time', {'xfSpeed': 'Gbps'}, {'xfSize': '200', 'xfSpeed': '1'}])
    check(L + '200 GB at 1 Gbps takes 26 min 40 s', got == ['26 min 40 s', '1 Gbps = 125 MB/s'], got)
    st = await p.evaluate(f"[howData.formula,{working},howData.result]")
    check(L + 'the working: the size in bits, the time, in minutes, the speed in bytes',
          st == ['200 GB ÷ 1 Gbps', '1 GB = 8 Gbit: 200 GB × 8 = 1.600 Gbit | Time = size ÷ speed: 1.600 Gbit ÷ 1 Gbps = 1.600 s | In minutes and seconds: 1.600 s = 26 min 40 s | 1 MB/s = 8 Mbps: 1.000 Mbps ÷ 8 = 125 MB/s', '26 min 40 s'], st)
    got = await p.evaluate(put, [None, None, {'xfLoss': '10'}])
    check(L + '10% overhead leaves 900 Mbps', got == ['29 min 38 s', '1 Gbps − 10% = 112,5 MB/s'], got)
    st = await p.evaluate("[howData.formula,howData.steps[1].title+': '+howData.steps[1].text,howData.steps[3].text,howData.steps[4].text]")
    check(L + 'the working takes the overhead off the speed and says when the time is rounded',
          st == ['200 GB ÷ (1 Gbps − 10%)', '10% overhead: the speed that is left: 1 Gbps × (1 − 10 ÷ 100) = 0,9 Gbps', '1.777,7777777778 s ≈ 29 min 38 s', '900 Mbps ÷ 8 = 112,5 MB/s'], st)
    got = await p.evaluate(put, [None, {'xfSpeed': 'Mbps'}, {'xfSpeed': '100', 'xfLoss': ''}])
    check(L + 'a speed in Mbps', got == ['4 h 26 min 40 s', '100 Mbps = 12,5 MB/s'], got)
    got = await p.evaluate(put, [None, {'xfSize': 'GiB'}, None])
    check(L + 'another unit works the result out again: GiB counts in 1024s, the speed shows in MiB/s', got == ['4 h 46 min 20 s', '100 Mbps = 11,92 MiB/s'], got)
    got = await p.evaluate(put, [None, {'xfSize': 'GB', 'xfSpeed': 'MB/s'}, {'xfSpeed': '125'}])
    st = await p.evaluate(working)
    check(L + 'a speed in bytes shows in bits', got == ['26 min 40 s', '125 MB/s = 1 Gbps'] and
          st == '1 GB = 1.000 MB: 200 GB × 1.000 = 200.000 MB | Time = size ÷ speed: 200.000 MB ÷ 125 MB/s = 1.600 s | In minutes and seconds: 1.600 s = 26 min 40 s | 1 MB/s = 8 Mbps: 125 MB/s × 8 = 1.000 Mbps = 1 Gbps', [got, st])
    times = []
    for units, vals in [({'xfSize': 'MB', 'xfSpeed': 'Gbps'}, {'xfSize': '1', 'xfSpeed': '1'}), ({'xfSpeed': 'Mbps'}, {'xfSize': '30', 'xfSpeed': '100'}), ({'xfSize': 'GB'}, {'xfSize': '45'}),
                        ({}, {'xfSize': '1080'}), ({'xfSize': 'TB'}, {'xfSize': '2', 'xfSpeed': '10'}), ({}, {'xfSize': '1000', 'xfSpeed': '1'})]:
        times.append((await p.evaluate(put, [None, units, vals]))[0])
    check(L + 'short and long times: milliseconds, seconds, whole hours and days, days, years', times == ['8 ms', '2,4 s', '1 h', '1 day', '18 days 12 h 27 min', '253 years 248 days'], times)
    st = await p.evaluate("[howData.steps.at(-2).title,howData.steps.at(-2).text]")
    check(L + 'the working says a year is 365 days', st == ['In years and days (1 year = 365 days)', '8.000.000.000 s ≈ 253 years 248 days'], st)
    got = await p.evaluate(put, [None, None, {'xfSize': '0'}])
    check(L + 'nothing to show for a size of 0', got == ['0', ''] and await p.evaluate("howData===null"), got)

    # Size: speed × time. Changing kind starts the numbers over; the units stay
    await p.evaluate("setToolKind('transfer','size')")
    st = await p.evaluate(f"[[...document.querySelectorAll('#toolPanel input[data-tool-input]')].map(i=>i.id+'='+i.value),{shown}]")
    check(L + 'Size asks for speed, time and overhead; the speed keeps its unit', st == [['xfSpeed=', 'xfTime=', 'xfLoss='], ['Mbps', 'h']], st)
    got = await p.evaluate(put, [None, {'xfSpeed': 'Gbps'}, {'xfSpeed': '1', 'xfTime': '1'}])
    check(L + 'Size: 1 Gbps for 1 h moves 450 GB', got == ['450 GB', '419,1 GiB · 1 Gbps = 125 MB/s'], got)
    st = await p.evaluate(f"[howData.formula,{working}]")
    check(L + 'its working', st == ['1 Gbps × 1 h', '1 h = 3.600 s: 1 h × 3.600 = 3.600 s | Size = speed × time: 1 Gbps × 3.600 s = 3.600 Gbit | 1 GB = 8 Gbit: 3.600 Gbit ÷ 8 = 450 GB | '
          '1 GiB = 1,073741824 GB: 450 GB ÷ 1,073741824 = 419,095158577 GiB | 1 MB/s = 8 Mbps: 1.000 Mbps ÷ 8 = 125 MB/s'], st)
    got = await p.evaluate(put, [None, {'xfSpeed': 'Mbps', 'xfTime': 'min'}, {'xfSpeed': '100', 'xfTime': '30', 'xfLoss': '10'}])
    check(L + 'Size with minutes and an overhead', got == ['20,25 GB', '18,86 GiB · 100 Mbps − 10% = 11,25 MB/s'] and await p.evaluate("howData.formula") == '(100 Mbps − 10%) × 30 min', got)
    got = await p.evaluate(put, [None, {'xfTime': 'day'}, {'xfTime': '2', 'xfLoss': ''}])
    one = await p.evaluate(put, [None, None, {'xfTime': '1'}])
    check(L + 'days: 2 days, 1 day', got == ['2,16 TB', '1,96 TiB · 100 Mbps = 12,5 MB/s'] and one == ['1,08 TB', '1.005,83 GiB · 100 Mbps = 12,5 MB/s'] and await p.evaluate("howData.formula") == '100 Mbps × 1 day', [got, one])
    got = await p.evaluate(put, [None, {'xfSpeed': 'MiB/s', 'xfTime': 'h'}, {'xfSpeed': '10'}])
    check(L + 'a speed in MiB/s gives GiB first', got == ['35,16 GiB', '37,75 GB · 10 MiB/s = 83,89 Mbps'], got)

    # Speed: size ÷ time, in bits per second
    got = await p.evaluate(put, ['speed', {'xfSize': 'GB', 'xfTime': 'h'}, {'xfSize': '200', 'xfTime': '1'}])
    st = await p.evaluate(f"[howData.formula,{working}]")
    check(L + 'Speed: 200 GB in 1 h needs 444,44 Mbps', got == ['444,44 Mbps', '= 55,56 MB/s'] and st == ['200 GB ÷ 1 h', '1 h = 3.600 s: 1 h × 3.600 = 3.600 s | 1 GB = 8.000 Mbit: 200 GB × 8.000 = 1.600.000 Mbit | '
          'Speed = size ÷ time: 1.600.000 Mbit ÷ 3.600 s = 444,4444444444 Mbps | 1 MB/s = 8 Mbps: 444,4444444444 Mbps ÷ 8 = 55,5555555556 MB/s'], [got, st])
    got = await p.evaluate(put, [None, None, {'xfLoss': '10'}])
    st = await p.evaluate("[howData.formula,howData.steps[3].title+': '+howData.steps[3].text]")
    check(L + 'with an overhead the line has to be faster', got == ['493,83 Mbps', 'net 444,44 Mbps = 55,56 MB/s'] and
          st == ['200 GB ÷ 1 h ÷ (1 − 10%)', '10% overhead: the line has to be faster: 444,4444444444 Mbps ÷ (1 − 10 ÷ 100) = 493,8271604938 Mbps'], [got, st])
    got = await p.evaluate(put, [None, {'xfSize': 'TB', 'xfTime': 'min'}, {'xfSize': '1', 'xfTime': '10', 'xfLoss': ''}])
    check(L + 'a big speed is in Gbps', got == ['13,33 Gbps', '= 1,67 GB/s'], got)

    # the overhead stops at 99%, and no field takes a minus
    await p.evaluate(put, ['time', None, None])
    await p.focus('#xfLoss')
    await p.keyboard.type('100')
    await p.keyboard.press('-')
    st = await p.evaluate("[xfLoss.value,document.querySelector('#xfLoss').closest('.tool-field').querySelector('span').textContent]")
    check(L + 'the overhead stops at 99%; − is refused', st == ['10', 'Up to 99%'], st)

    # pasted with its unit: the unit is picked too
    await p.evaluate(put, [None, None, {'xfLoss': ''}])
    st = await p.evaluate(f"""(()=>{{pasteIntoField(xfSize,'1,5 TB');pasteIntoField(xfSpeed,'1gbps');
      const a=[xfSize.value,xfSpeed.value,{shown}.join(' '),document.querySelector('#result').textContent];
      pasteIntoField(xfSpeed,'12.5 MiB/s');a.push(xfSpeed.value+' '+xfUnit.xfSpeed);pasteIntoField(xfSpeed,'300');a.push(xfSpeed.value+' '+xfUnit.xfSpeed);
      pasteIntoField(xfSpeed,'100 Mbit/s');a.push(xfSpeed.value+' '+xfUnit.xfSpeed);pasteIntoField(xfSize,'700 mb');a.push(xfSize.value+' '+xfUnit.xfSize);return a}})()""")
    check(L + 'a paste with a unit picks the unit: 1,5 TB, 1gbps, 12.5 MiB/s, 100 Mbit/s, 700 mb; a plain number keeps it',
          st == ['1,5', '1', 'TB Gbps', '3 h 20 min', '12,5 MiB/s', '300 MiB/s', '100 Mbps', '700 MB'], st)
    st = await p.evaluate("(()=>{pasteIntoField(xfSize,'1234567890123456 TB');return [xfSize.value,xfUnit.xfSize,document.querySelector('select[data-xf=xfSize]').value]})()")
    check(L + 'a paste the field refuses (16 digits) leaves its unit alone', st == ['700', 'MB', 'MB'], st)
    await p.evaluate("setToolKind('transfer','size')")
    st = await p.evaluate("(()=>{xfTime.value='90 min';xfTime.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertFromPaste'}));return [xfTime.value,xfUnit.xfTime,document.querySelector('select[data-xf=xfTime]').value]})()")
    check(L + 'Ctrl+V into a field on a keyboard does the same: 90 min', st == ['90', 'min', 'min'], st)

    # the kind and the units are kept for the next visit; the numbers are not
    await p.evaluate(put, [None, {'xfSpeed': 'Gbps'}, {'xfSpeed': '1'}])
    await p.reload()
    await p.wait_for_timeout(300)
    st = await p.evaluate(f"(()=>{{switchMode('transfer');return [toolKind.transfer,{shown},[...document.querySelectorAll('#toolPanel select[data-xf]')].map(s=>s.value),xfSpeed.value,xfSpeed.placeholder]}})()")
    check(L + 'the kind and the units are remembered, the numbers are not', st == ['size', ['Gbps', 'min'], ['Gbps', 'min'], '', '1'], st)

    # Greek, switched live
    await p.evaluate(put, ['time', {'xfSize': 'TB', 'xfSpeed': 'Mbps'}, {'xfSize': '2', 'xfSpeed': '10', 'xfLoss': '5'}])
    await p.evaluate("setLanguage('el')")
    await p.wait_for_timeout(300)
    st = await p.evaluate(f"""[document.querySelector('#result').textContent,document.querySelector('#expression').textContent,[...document.querySelectorAll('#toolPanel .tool-field>span')].map(s=>s.textContent),
      [...document.querySelectorAll('#toolPanel .seg-toggle button')].map(b=>b.textContent),xfSize.value,{shown},howData.steps.map(s=>s.title).join(' | '),document.querySelector('.mode-tab.active').textContent.trim()]""")
    check(L + 'Greek after a live switch', st == ['19 ημέρες 11 h 50 min', '10 Mbps − 5% = 1,19 MB/s', ['Μέγεθος', 'Ταχύτητα', 'Απώλειες %'], ['Χρόνος', 'Μέγεθος', 'Ταχύτητα'], '2', ['TB', 'Mbps'],
          '1 TB = 8.000.000 Mbit | Απώλειες 5%: η ταχύτητα που μένει | Χρόνος = μέγεθος ÷ ταχύτητα | Σε ημέρες, ώρες και λεπτά | 1 MB/s = 8 Mbps', 'Μεταφορά'], st)
    got = await p.evaluate(put, ['size', {'xfTime': 'day'}, {'xfSpeed': '10', 'xfTime': '2'}])
    st = await p.evaluate(f"[howData.formula,{shown},document.querySelector('select[data-xf=xfTime] option[value=day]').textContent,document.querySelector('select[data-xf=xfSpeed] optgroup').label,howData.steps[0].title]")
    check(L + 'Greek days and menu titles', got == ['216 GB', '201,17 GiB · 10 Mbps = 1,25 MB/s'] and st == ['10 Mbps × 2 ημέρες', ['Mbps', 'ημέρες'], 'ημέρες', 'Bit το δευτερόλεπτο', '1 ημέρα = 86.400 s'], [got, st])
    await p.evaluate("setLanguage('en')")
    await p.wait_for_timeout(300)

    # History keeps the kind, the numbers and the units, in both languages
    await p.evaluate(put, ['time', {'xfSize': 'GB', 'xfSpeed': 'Gbps'}, {'xfSize': '200', 'xfSpeed': '1'}])
    await p.evaluate("switchMode('calc')")
    st = await p.evaluate("(()=>{const e=JSON.parse(localStorage.getItem('uc-history-modes')).transfer[0];return [e.kind,e.choices,e.inputs,e.text.en,e.text.el]})()")
    check(L + 'leaving the mode keeps the result in its History, with the units', st == ['time', {'xf': {'xfSize': 'GB', 'xfSpeed': 'Gbps'}}, {'xfSize': '200', 'xfSpeed': '1'},
          {'f': '200 GB ÷ 1 Gbps', 'r': '26 min 40 s'}, {'f': '200 GB ÷ 1 Gbps', 'r': '26 min 40 s'}], st)
    await p.evaluate("""(()=>{switchMode('transfer');setToolKind('transfer','speed');xfPickUnit('xfSize','MiB');switchMode('calc');
      restoreModeEntry(JSON.parse(localStorage.getItem('uc-history-modes')).transfer.find(e=>e.kind==='time'&&e.inputs.xfSize==='200'&&!e.inputs.xfLoss))})()""")
    st = await p.evaluate(f"[mode,toolKind.transfer,{shown},xfSize.value,xfSpeed.value,document.querySelector('#result').textContent]")
    check(L + 'History brings it back with its units', st == ['transfer', 'time', ['GB', 'Gbps'], '200', '1', '26 min 40 s'], st)
    await p.click('.tool-key[data-action="clear-all"]')
    st = await p.evaluate(f"[xfSize.value,xfSpeed.value,document.querySelector('#result').textContent,{shown}]")
    check(L + 'AC empties the fields; the units stay', st == ['', '', '0', ['GB', 'Gbps']], st)

    # a computer: a click reaches the button over the unit; after a unit is picked the keyboard types into its field
    await p.click('select[data-xf="xfSpeed"]+.pick')
    st = await p.evaluate("pickFor?.dataset.xf")
    await p.click('.pick-option[data-value="MB/s"]')
    await p.wait_for_timeout(150)
    await p.keyboard.type('125')
    await p.keyboard.press('Tab')
    got = await p.evaluate(f"[xfSpeed.value,{shown},document.activeElement?.className+' '+document.activeElement?.previousElementSibling?.dataset?.xf]")
    check(L + 'the menu opens on a click; a unit picked, the keyboard types into its field; Tab goes on to its menu', st == 'xfSpeed' and got == ['125', ['GB', 'MB/s'], 'pick xfSpeed'], [st, got])
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()

    # a phone: the app's keypad types, no native keyboard; the menus are big enough for a finger
    p = await new_page(browser, url, 'en', 'dark', phone=True)
    await p.evaluate("switchMode('transfer')")
    await p.tap('#xfSize')
    for k in '200':
        await p.tap(f'#keypad [data-value="{k}"]')
    await p.tap('#xfSpeed')
    await p.tap('#keypad [data-value="1"]')
    await p.select_option('select[data-xf="xfSpeed"]', 'Gbps')
    await p.wait_for_timeout(150)
    st = await p.evaluate("[document.querySelector('#result').textContent,xfSize.readOnly,xfSize.getAttribute('inputmode'),xfSpeed.classList.contains('tool-active')]")
    check(L + 'phone: typed on the app keypad, no native keyboard', st == ['26 min 40 s', True, 'none', True], st)
    await p.tap('#xfLoss')
    for k in ['2', ',', '5']:
        await p.tap(f'#keypad [data-value="{k}"]')
    st = await p.evaluate("[xfLoss.value,document.querySelector('#result').textContent,[...document.querySelectorAll('#toolPanel select[data-xf]')].every(s=>{const r=s.getBoundingClientRect();return r.width>=44&&r.height>=30})]")
    check(L + 'phone: 2,5% on the keypad; the unit menus are at least 44×30 px', st == ['2,5', '27 min 21 s', True], st)
    check(L + 'phone: no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def foldables(browser, url):
    """Foldables: an inner screen held sideways (iPhone Duo, Galaxy Fold: wide, not phone-short) gets the sideways layout
    with big keys and nothing scrolls; half open like a book (two screen segments), the fold falls between the display
    and the keypad."""
    tabs = ['calc', 'units', 'currency', 'graph', 'vat', 'pct', 'loan', 'dates', 'fuel', 'energy', 'net', 'transfer', 'prog', 'numbers', 'equation', 'stats', 'hours', 'compare']
    for size in [(924, 693), (832, 620)]:
        L = f'[foldables {size[0]}x{size[1]}] '
        p = await new_page(browser, url, 'el', 'dark', phone=True, size=size)
        bad = []
        for t in tabs:
            await p.evaluate(f"switchMode('{t}')")
            await p.wait_for_timeout(60)
            st = await p.evaluate("[document.documentElement.classList.contains('landscape'),document.documentElement.classList.contains('page-scroll'),document.documentElement.scrollWidth<=innerWidth]")
            if st != [True, False, True]:
                bad.append((t, st))
        check(L + 'every tab sideways, no scrolling', not bad, bad)
        await p.evaluate("switchMode('calc')")
        await p.wait_for_timeout(60)
        k = await p.evaluate("document.querySelector('#keypad [data-value=\"7\"]').getBoundingClientRect().height")
        check(L + 'keys bigger than on a phone held sideways', k > 70, k)
        await p.context.close()
    p = await new_page(browser, url, 'en', 'dark', phone=True, size=(1024, 768))
    check('[foldables] a tablet sideways gets the sideways layout too, as a tablet', await p.evaluate(
        "['landscape','land-tablet'].every(c=>document.documentElement.classList.contains(c))"))
    await p.context.close()
    for name, (w, h, off, mask) in {'iPhone Duo-like': (924, 693, 452, 20), 'Surface Duo': (1114, 720, 540, 34)}.items():
        L = f'[foldables {name}, half open] '
        p = await new_page(browser, url, 'en', 'dark', phone=True, size=(w, h))
        cdp = await p.context.new_cdp_session(p)
        bad = []
        for t in ['calc', 'loan', 'graph', 'units']:
            await p.evaluate(f"switchMode('{t}')")
            await cdp.send('Emulation.setDeviceMetricsOverride', {'width': w, 'height': h, 'deviceScaleFactor': 2, 'mobile': True, 'displayFeature': {'orientation': 'vertical', 'offset': off, 'maskLength': mask}})
            await p.wait_for_function("document.documentElement.classList.contains('hinge-v')", timeout=3000)
            await p.wait_for_timeout(250)
            st = await p.evaluate("""(()=>{const s=window.viewport.segments,r=e=>document.querySelector(e).getBoundingClientRect();
              return [s.length,document.documentElement.classList.contains('hinge-v'),r('#calculatorDisplay').right<=s[0].right,r('#keypad').left>=s[1].left,r('#keypad').right<=s[1].right]})()""")
            if st != [2, True, True, True, True]:
                bad.append((t, st))
        check(L + 'the display on one side of the fold, the keypad on the other', not bad, bad)
        await p.context.close()


async def big_screen_dialogs(browser, url):
    """On a big screen the ? and Tips dialogs show everything without scrolling: Tips put the shortcuts beside the tips,
    and a long list of tips goes into two columns. Phones keep one column."""
    scrolls = "(()=>{const c=document.querySelector('#howModal .modal-card');return c.scrollHeight>c.clientHeight+1})()"
    for lang in ['en', 'el']:
        L = f'[big screen dialogs {lang}] '
        p = await new_page(browser, url, lang, 'dark', size=(1920, 1080))
        bad = []
        for m in ['calc', 'units', 'currency', 'graph', 'vat', 'pct', 'loan', 'dates', 'fuel', 'energy', 'net', 'transfer', 'prog', 'numbers', 'equation', 'stats', 'hours', 'compare']:
            await p.evaluate(f"closeHow();switchMode('{m}');showHelp()")
            if await p.evaluate(scrolls):
                bad.append(m)
        check(L + 'Tips fit without scrolling in every mode', not bad, bad)
        st = await p.evaluate("(()=>{const s=[...document.querySelectorAll('.help-section')].map(e=>e.getBoundingClientRect());return [s.length,s[1].left>s[0].right,Math.abs(s[1].top-s[0].top)<40]})()")
        check(L + 'the keyboard shortcuts sit beside the tips', st == [2, True, True], st)
        await p.evaluate("closeHow();switchMode('vat');showHelp()")
        wide = await p.evaluate("[document.querySelector('#howModal').classList.contains('help-wide'),getComputedStyle(document.querySelector('.help-tips')).display]")
        await p.evaluate("closeHow()")
        await p.set_viewport_size({'width': 1280, 'height': 860})
        await p.evaluate("switchMode('calc');showHelp()")
        wide2 = await p.evaluate("[document.querySelector('#howModal').classList.contains('help-wide'),getComputedStyle(document.querySelector('.help-tips')).display]")
        check(L + "VAT's few tips: one column; the Calculator's long list at 1280×860: two", wide == [False, 'flex'] and wide2 == [True, 'grid'], [wide, wide2])
        await p.evaluate("closeHow();switchMode('net')")
        await p.evaluate("(()=>{for(const [f,v] of [['netIp','192.168.10.77'],['netPrefix','26']]){const e=document.getElementById(f);e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}})();showHow()")
        check(L + "Subnet's ? fits without scrolling at 1280×860", not await p.evaluate(scrolls))
        rows = await p.evaluate("""(()=>{const out={};
          for(const [m,k] of [['vat',''],['fuel',''],['loan','loan'],['pct','of'],['pct','discount'],['net','hosts'],['numbers','gcd'],['dates','add'],['transfer','time'],['prog',''],['stats',''],['hours','shift'],['compare','pieces']]){
            closeHow();switchMode(m);if(k)setToolKind(m,k);showHelp();
            const caps=[...document.querySelectorAll('#howContent .help-keys .help-caps')].map(e=>e.textContent);
            out[m+(k?':'+k:'')]=(caps.includes('−')?'−':'')+(caps.includes(',.')?',':'')}
          closeHow();return out})()""")
        check(L + 'Tips list − and the decimal point only where a field on screen takes them',
              rows == {'vat': '−,', 'fuel': ',', 'loan:loan': ',', 'pct:of': '−,', 'pct:discount': ',', 'net:hosts': '', 'numbers:gcd': '', 'dates:add': '−', 'transfer:time': ',', 'prog': '', 'stats': '−,', 'hours:shift': ',', 'compare:pieces': ','}, rows)
        await p.context.close()
    p = await new_page(browser, url, 'en', 'dark', phone=True)
    await p.evaluate("showHelp()")
    st = await p.evaluate("[document.querySelectorAll('.help-section').length,getComputedStyle(document.querySelector('.help-tips')).display,getComputedStyle(document.querySelector('.help')).display]")
    check('[big screen dialogs phone] Tips stay one column, no shortcuts', st == [1, 'flex', 'flex'], st)
    await p.context.close()


# Popular phones: the part of the screen the browser leaves the page, upright (Safari / Chrome with their bars showing)
# unless named otherwise. Android phones get DejaVu Sans, a wide font like GitHub's (Roboto is narrower), so a label that
# only just fits there fits on the phone too. scroll: the tabs that may scroll there (the page scrolling is the last resort
# of fitLayout; nothing may overlap or be cut even then); '*' every tab.
PHONES = [
    ('small phone', 320, 568, True, {'sci', 'sci complex', 'sci 2nd', 'sci live', 'sci long number', 'graph 3 functions'}),
    ('iPhone SE', 375, 553, False, {'sci', 'sci long number', 'graph 3 functions', 'sci complex', 'sci 2nd', 'sci live'}),  # Scientific's ten rows of keys don't fit
    ('iPhone 13 mini', 375, 629, False, set()),
    ('iPhone 16', 393, 659, False, set()),
    ('iPhone 17 Pro', 402, 681, False, set()),
    ('iPhone Air', 420, 719, False, set()),
    ('iPhone 16 Plus', 430, 739, False, set()),
    ('iPhone 17 Pro Max', 440, 763, False, set()),
    ('iPhone Duo outer, home-screen app', 466, 624, False, set()),
    ('iPhone Duo outer, Safari', 466, 490, False, {'*'}),
    ('iPhone Duo inner', 890, 560, False, set()),
    ('Pixel 9a', 412, 780, True, set()),
    ('Pixel 9', 412, 790, True, set()),
    ('Pixel 9 Pro', 427, 830, True, set()),
    ('Pixel 9 Pro Fold inner', 791, 700, True, set()),
    ('Galaxy S25', 360, 660, True, set()),
    ('Galaxy S25+', 384, 712, True, set()),
    ('Galaxy S25 Ultra', 412, 772, True, set()),
    ('Galaxy A56', 384, 740, True, set()),
    ('Galaxy A06', 360, 690, True, set()),
    ('Galaxy Z Fold outer', 344, 770, True, set()),
    ('Galaxy Z Fold inner', 720, 780, True, set()),
    ('Galaxy Z Flip', 412, 890, True, set()),
    ('Redmi Note', 393, 760, True, set()),
    ('iPhone 16 sideways', 852, 340, False, set()),
    ('iPhone 17 Pro Max sideways', 956, 390, False, set()),
    ('Pixel 9a sideways', 850, 330, True, set()),
    ('Galaxy S25 sideways', 732, 290, True, {'*'}),
    # tablets: upright the whole width, bigger keys (html.tablet); sideways the phones' sideways layout (html.land-tablet)
    ('iPad Pro 11, home-screen app', 834, 1194, False, set()),
    ('iPad Pro 11, Safari', 834, 1112, False, set()),
    ('iPad Pro 11 sideways, home-screen app', 1194, 834, False, set()),
    ('iPad Pro 11 sideways, Safari', 1194, 760, False, set()),
    ('iPad mini, Safari', 744, 1062, False, set()),
    ('iPad mini sideways, Safari', 1133, 690, False, set()),
    ('iPad Pro 13, Safari', 1032, 1300, False, set()),
    ('iPad Pro 13 sideways, Safari', 1376, 950, False, set()),
    ('Galaxy Tab S10', 800, 1180, True, set()),
    ('Android tablet sideways', 1280, 800, True, set()),
]
# Windows of a computer (a mouse, not touch): short laptops, half a screen, a small window, 4K
COMPUTERS = [
    ('laptop', 1366, 625, True, set()),
    ('short laptop', 1280, 593, False, set()),
    ('half a laptop screen', 683, 625, True, {'sci', 'sci complex', 'sci 2nd', 'sci live', 'sci long number'}),
    ('small window', 640, 480, False, {'*'}),
    ('4K', 3840, 2160, False, set()),
]
LAYOUT_PROBE = (ROOT / 'tests/layout_probe.js').read_text()
# waits until the box has stopped moving and no animation runs (a sheet sliding up, a switch sliding), at most 2 s
SETTLED = """async box=>{const e=document.querySelector(box);let last=null;for(let i=0;i<40;i++){await new Promise(r=>setTimeout(r,50));
  const t=e?Math.round(e.getBoundingClientRect().top):0;if(t===last&&!document.getAnimations().some(a=>a.playState==='running'))return;last=t}}"""
_fill = lambda *fv: ';'.join(f"(e=>{{if(e){{e.value='{v}';e.dispatchEvent(new Event('input',{{bubbles:true}}))}}}})(document.getElementById('{f}'))" for f, v in fv)
_sci = "switchMode('calc');if(!sciMode)toggleSci();"
_tool = lambda m, k=None: "if(sciMode)toggleSci();switchMode('%s');" % m + (f"setToolKind('{m}','{k}');" if k else '')
# Every tab, filled with long values, and the Calculator with a long result, Scientific, 2nd and a complex result
PHONE_TABS = [
    ('calc', "if(sciMode)toggleSci();switchMode('calc');expression='';current='1234567,89';render()"),
    ('sci', _sci + "expression='';current='';render()"),
    ('sci complex', _sci + "expression='(9+9×i)×5';current='';equals()"),
    ('sci 2nd', _sci + "sciKey('2nd')"),
    ('calc live', "if(sciMode)toggleSci();switchMode('calc');clearAll();expression='1234567.89×12+';current='987654';render()"),
    ('sci live', _sci + "clearAll();expression='1234567.89×12+';current='987654';render()"),
    ('units', _tool('units')), ('currency', _tool('currency')), ('graph', _tool('graph') + "graph.fns=[''];graph.active=0;graphChanged()"),
    ('graph 3 functions', _tool('graph') + "graph.fns=['x^2-3','sin(x)',''];graph.active=2;graphChanged()"),
    ('sci long number', _sci + "clearAll();current='-123456789012345';render()"),
    ('vat', _tool('vat') + _fill(('amount', '1234567,89'))),
    ('pct:of', _tool('pct', 'of') + _fill(('pctOfRate', '12,5'), ('pctOfNum', '1234567,89'))),
    ('pct:discount', _tool('pct', 'discount') + _fill(('pctPrice', '1250'), ('pctOff', '25'))),
    ('pct:change', _tool('pct', 'change') + _fill(('pctFrom', '1250'), ('pctTo', '1999,99'))),
    ('pct:tip', _tool('pct', 'tip') + _fill(('tipBill', '1234,5'), ('tipRate', '15'), ('tipPeople', '4'))),
    ('loan:loan', _tool('loan', 'loan') + _fill(('loanAmount', '250000'), ('loanRate', '4'), ('loanYears', '30'))),
    ('loan:payoff', _tool('loan', 'payoff') + _fill(('payAmount', '250000'), ('payRate', '4'), ('payMonthly', '1500'))),
    ('loan:savings', _tool('loan', 'savings') + _fill(('saveStart', '10000'), ('saveMonthly', '250'), ('saveRate', '3,5'), ('saveYears', '20'))),
    ('dates:between', _tool('dates', 'between') + _fill(('dateTo', '15/03/2027'))),
    ('dates:add', _tool('dates', 'add') + _fill(('dateDays', '100'))),
    ('fuel', _tool('fuel') + _fill(('fuelD', '1250'), ('fuelC', '6,5'), ('fuelP', '1,85'))),
    ('fuel large', _tool('fuel') + _fill(('fuelD', '120000'), ('fuelC', '32,5'), ('fuelP', '1,85'))),
    ('energy:device', _tool('energy', 'device') + _fill(('energyP', '2000'), ('energyH', '3'), ('energyD', '30'), ('energyR', '0,15'))),
    ('energy:kwh', _tool('energy', 'kwh') + _fill(('energyK', '1234567,89'), ('energyR', '0,15'))),
    ('net:subnet', _tool('net', 'subnet') + _fill(('netIp', '192.168.100.100'), ('netPrefix', '26'))),
    ('net:hosts', _tool('net', 'hosts') + _fill(('netHosts', '500'))),
    ('transfer:time', _tool('transfer', 'time') + _fill(('xfSize', '1250'), ('xfSpeed', '1000'), ('xfLoss', '10'))),
    ('transfer:size', _tool('transfer', 'size') + _fill(('xfSpeed', '1000'), ('xfTime', '90'), ('xfLoss', '10'))),
    ('transfer:speed', _tool('transfer', 'speed') + _fill(('xfSize', '1250'), ('xfTime', '90'), ('xfLoss', '10'))),
    ('prog', _tool('prog') + _fill(('progHex', 'DEADBEEFCAFE'))),
    ('hours:shift', _tool('hours', 'shift') + _fill(('hrFrom', '22:45'), ('hrTo', '07:20'), ('hrBreak', '30'), ('hrPay', '12,75'))),
    ('hours:sum', _tool('hours', 'sum') + _fill(('hrMon', '10:45'), ('hrTue', '12:30'), ('hrWed', '8:00'), ('hrThu', '10:15'), ('hrFri', '11:59'), ('hrSat', '7'), ('hrSun', '6:30'), ('hrPay', '12,75'))),
    ('compare:weight', _tool('compare', 'weight') + _fill(('cmpP1', '12,49'), ('cmpW1', '1500'), ('cmpP2', '13,89'), ('cmpW2', '850'), ('cmpP3', '10'), ('cmpW3', '1250'))),
    ('compare:volume', _tool('compare', 'volume') + _fill(('cmpP1', '12,49'), ('cmpV1', '1500'), ('cmpP2', '13,89'), ('cmpV2', '2250'), ('cmpP3', '10'), ('cmpV3', '750'))),
    ('compare:pieces', _tool('compare', 'pieces') + _fill(('cmpP1', '0,10'), ('cmpN1', '500'), ('cmpP2', '3,89'), ('cmpN2', '12'))),
    ('numbers:gcd', _tool('numbers', 'gcd') + _fill(('numA', '123456789012'), ('numB', '987654321'), ('numC', '360'))),
    ('numbers:factors', _tool('numbers', 'factors') + _fill(('numN', '600851475143'))),
    ('equation:quad', _tool('equation', 'quad') + _fill(('eqA', '1'), ('eqB', '2'), ('eqC', '5'))),
    ('equation:sys2', _tool('equation', 'sys2') + _fill(('sxA1', '2'), ('sxB1', '1'), ('sxC1', '5'), ('sxA2', '1'), ('sxB2', '-1'), ('sxC2', '1'))),
    ('stats', _tool('stats') + "if(!document.querySelector('.stat-chip'))for(const v of ['12','1234,75','-3','15,5','9']){statX.value=v;statX.dispatchEvent(new Event('input',{bubbles:true}));statAdd()}"),
]
# The sheets and popups: how to open one, the box to check, how to close it
PHONE_SHEETS = [
    ('All modes', "openModes()", '#modesModal .modal-card', "closeModes()"),
    ('All modes, Edit', "openModes();setModesEdit(true)", '#modesModal .modal-card', "closeModes()"),
    ('History', "switchMode('calc');if(!historyItems().length)store.set('uc-history',JSON.stringify([0,0,2,9,40].map((a,i)=>({id:Date.now()-a*864e5-i,expression:'12+'+i,shown:'12+'+i,result:String(12+i)}))));openHistory()", '#historyPanel', "closeHistory()"),
    ('History chart', "switchMode('calc');if(!historyItems().length)store.set('uc-history',JSON.stringify([0,0,2,9,40].map((a,i)=>({id:Date.now()-a*864e5-i,expression:'12+'+i,shown:'12+'+i,result:String(12+i)}))));openHistory();if($('#historyChartWrap').classList.contains('hidden'))toggleHistoryChart()", '#historyPanel', "toggleHistoryChart();closeHistory()"),
    ('Functions (⋯)', "switchMode('calc');openFunctions()", '#howModal .modal-card', "closeHow()"),
    ('the working (?) of a complex result', "switchMode('calc');expression='(9+9×i)×5';current='';equals();showHow()", '#howModal .modal-card', "closeHow()"),
    ('the working (?) of VAT', "switchMode('vat');showHow()", '#howModal .modal-card', "closeHow()"),
    ('the working (?) of Transfer', _tool('transfer', 'speed') + _fill(('xfSize', '1250'), ('xfTime', '90'), ('xfLoss', '10')) + ";showHow()", '#howModal .modal-card', "closeHow()"),
    ('Fuel chart', _tool('fuel') + _fill(('fuelD', '120000'), ('fuelC', '32,5'), ('fuelP', '1,85')) + ";showToolChart()", '#howModal .modal-card', "closeHow()"),
    ('Tips', "switchMode('calc');showHelp()", '#howModal .modal-card', "closeHow()"),
    ('theme menu', "openThemeMenu()", '#themeMenu', "closeThemeMenu()"),
    ('own theme editor', "openThemeEditor('dark')", '#themeEditor', "closeThemeEditor()"),
    ('own theme editor, any colour', "openThemeEditor('dark');openThemeMix('bg')", '#themeEditor', "closeThemeEditor()"),
    ('the menu of currencies', "switchMode('currency');openPick($('#unitTo'))", '#pickModal .pick-card', "closePick()"),
    ('the menu of units', "switchMode('units');unitCategory.value='area';unitCategory.dispatchEvent(new Event('change'));openPick($('#unitFrom'))", '#pickModal .pick-card', "closePick()"),
    ('the menu of categories', "switchMode('units');openPick($('#unitCategory'))", '#pickModal .pick-card', "closePick()"),
    ("Transfer's menu of units", _tool('transfer', 'time') + ";openPick($('[data-xf=xfSpeed]'))", '#pickModal .pick-card', "closePick()"),
    ('Copy and Paste menu', "switchMode('calc');openClipMenu(clipTarget($('#result')),innerWidth/2,innerHeight/3)", '#clipMenu', "closeClipMenu()"),
    ('All modes: an answer', "openModes();$('#modesSearch').value='1.234.567,89×12.345';renderModesList()", '#modesModal .modes-card', "closeModes()"),
    ('the menu with the modes to send to', "switchMode('calc');expression='1234567.89×12';current='';equals();openClipMenu(clipTarget($('#result')),innerWidth/2,innerHeight/3)", '#clipMenu', "closeClipMenu()"),
] + [('Undo after AC: ' + n, js, '#calculatorDisplay', close) for n, js, close in [
    ('Calculator', "switchMode('calc');expression='5+5';current='';clearAll()", ""),
    ('Scientific', "switchMode('calc');if(!sciMode)toggleSci();expression='5+5';current='';clearAll()", "if(sciMode)toggleSci()"),
    ('Units', "switchMode('units');for(const k of '5*12')unitKeyInput(k);unitKeyInput('clear')", ""),
    ('VAT', "switchMode('vat');toolKeyInput('5');clearToolFields()", ""),
    ('Statistics', "switchMode('stats');toolKeyInput('5');statAdd();clearToolFields()", ""),
    ('Subnet', "switchMode('net');for(const k of '1921681105')toolKeyInput(k);clearToolFields()", ""),
    ('Graph', "switchMode('graph');graph.fns=['x^2','sin(x)','2*x'];graphChanged();graphKey('clear')", "switchMode('calc')"),
]]


async def tablets(browser, url):
    """Tablets upright use the whole width with big keys at the bottom and the footer on one line; held sideways they get the
    phones' sideways layout (result on the left, keys on the right, Scientific beside the number keys). No card frame."""
    L = '[tablets] '
    state = """(()=>{const c=document.documentElement.classList,k=$('#keypad').getBoundingClientRect(),s=$('#keypad .key[data-value="7"]').getBoundingClientRect(),
      f=$('.app-footer').getBoundingClientRect();
      return {tablet:c.contains('tablet'),land:c.contains('landscape')&&c.contains('land-tablet'),frameless:c.contains('frameless'),side:c.contains('sci-side'),w:Math.round(k.width),keyH:Math.round(s.height),
        gap:Math.round(innerHeight-f.bottom),footH:Math.round(f.height),keyW:Math.round(s.width),rows:new Set([...$$('#keypad button')].map(b=>Math.round(b.getBoundingClientRect().top))).size}})()"""
    for w, h, touch in [(834, 1194, True), (1194, 834, True), (956, 440, True), (1280, 860, False)]:
        D = L + f'{w}x{h} '
        ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=touch, has_touch=touch)
        await ctx.add_init_script(SEED % ('en', 'dark'))
        p = await ctx.new_page()
        await p.goto(url)
        await p.wait_for_timeout(400)
        st = await p.evaluate(state)
        if w == 834:
            check(D + 'a tablet upright: the whole width, no card frame', st['tablet'] and st['frameless'] and st['w'] > w - 100, st)
            check(D + 'big keys at the bottom of the screen, the footer on one line', st['keyH'] >= 110 and st['gap'] < 40 and st['footH'] < 30, st)
        if w == 1194:
            check(D + 'a tablet sideways: the phones\' sideways layout, keys on the right, no card frame', st['land'] and not st['tablet'] and
                  st['frameless'] and st['w'] < w * .6, st)
            check(D + 'big round keys, never taller than wide', st['keyH'] >= 100 and st['keyH'] <= st['keyW'] + 1, st)
        if w in (834, 1194):
            await p.evaluate("if(!sciMode)toggleSci()")
            await p.wait_for_timeout(300)
            st = await p.evaluate(state)
            if w > h:
                check(D + 'sideways, Scientific beside the number keys: five rows', st['side'] and st['rows'] == 5 and st['keyH'] >= 60, st)
            else:
                check(D + 'upright, Scientific above the number keys', not st['side'] and st['rows'] == 10, st)
            check(D + 'Scientific fits without scrolling', await p.evaluate("!document.documentElement.classList.contains('page-scroll')"))
        elif touch:
            check(D + 'a phone sideways: no card frame with round keys, a big result', not st['tablet'] and st['frameless'] and
                  await p.evaluate("parseFloat(getComputedStyle($('#result')).fontSize)") >= 60, st)
        else:
            check(D + 'a computer keeps the column, no card frame (like phones and tablets)', not st['tablet'] and st['frameless'] and st['w'] < 700, st)
        await ctx.close()
    # Graph looks like the other modes: no card frame and the footer on one line, on a phone and a tablet upright, in Greek too
    for w, h in [(430, 932), (834, 1194)]:
        ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=True, has_touch=True)
        await ctx.add_init_script(SEED % ('el', 'dark'))
        p = await ctx.new_page()
        await p.goto(url)
        await p.wait_for_timeout(400)
        await p.evaluate("switchMode('graph')")
        await p.wait_for_timeout(400)
        st = await p.evaluate("""(()=>{const c=$('#calculatorCard'),cs=getComputedStyle(c);return {frameless:document.documentElement.classList.contains('frameless'),
          border:cs.borderTopColor,footH:Math.round($('.app-footer').getBoundingClientRect().height)}})()""")
        check(L + f'{w}x{h} Graph: no card frame, the footer on one line', st['frameless'] and st['border'] == 'rgba(0, 0, 0, 0)' and st['footH'] < 30, st)
        await ctx.close()


async def window_changes(browser, url):
    """What a changed window, a long number or a second press may not break: a fitted number is fitted again when the window
    gets taller, the keypad stays still while a field fills up, Graph's rows have their room, and quick double presses."""
    L = '[window changes] '
    cut = """[...document.querySelectorAll('[data-fit]')].filter(e=>e.offsetParent&&e.scrollWidth>e.clientWidth+2&&!e.matches('.fade-start,.fade-end')).map(e=>e.id+' '+e.className)"""
    for w, h, h2, name, js in [(1366, 625, 768, 'Subnet', _tool('net', 'subnet') + _fill(('netIp', '192.168.100.100'), ('netPrefix', '26'))),
                               (1366, 625, 768, 'Equations', _tool('equation', 'quad') + _fill(('eqA', '1'), ('eqB', '2'), ('eqC', '-7'))),
                               (1280, 640, 1000, 'Calculator', "expression='';current='123456789012345';render()")]:
        p = await new_page(browser, url, 'el', size=(w, h))
        await p.evaluate(js)
        await p.wait_for_timeout(150)
        await p.set_viewport_size({'width': w, 'height': h2})
        await p.wait_for_timeout(300)
        got = await p.evaluate(cut)
        for _ in range(30):  # up to 3 s more: a slow computer (GitHub's) fits the page a moment later
            if not got:
                break
            await p.wait_for_timeout(100)
            got = await p.evaluate(cut)
        check(L + f'{name}: a taller window ({h} to {h2}) cuts no number', not got, got)
        await p.context.close()
    p = await new_page(browser, url, 'en', phone=True)
    for tab, kind, field in [('prog', None, 'progDec'), ('transfer', 'time', 'xfSize'), ('numbers', 'gcd', 'numA'), ('equation', 'quad', 'eqA')]:
        await p.evaluate(_tool(tab, kind))
        await p.tap('#' + field)
        tops = set()
        for _ in range(15):
            await p.evaluate("document.querySelector('#keypad [data-value=\"9\"]').click()")
            await p.wait_for_timeout(30)
            tops.add(await p.evaluate("Math.round(document.querySelector('#keypad').getBoundingClientRect().top)"))
        check(L + f'{tab}: the keypad stays where it is while a long number is typed', len(tops) == 1, tops)
    await p.evaluate("(async()=>{const b=document.querySelector('.language-button');b.click();await new Promise(r=>setTimeout(r,60));b.click()})()")
    # until the change has ended, up to 6 s: a slow computer (GitHub's) needs more than a moment for two of them
    ended = "(async()=>{for(let i=0;i<60;i++){await new Promise(r=>setTimeout(r,100));if(i>5&&!document.documentElement.classList.contains('vt-lang')&&lang==='en')break}return lang})()"
    got = await p.evaluate(ended)
    check(L + 'the language button pressed twice: back in English, no error', got == 'en' and not p.errors, [got, p.errors])
    await p.evaluate("""(async()=>{const real=document.startViewTransition;if(!real)return;
      document.startViewTransition=function(run){return real.call(document,async()=>{await new Promise(r=>setTimeout(r,200));run()})};
      const b=document.querySelector('.language-button');b.click();await new Promise(r=>setTimeout(r,60));b.click();await new Promise(r=>setTimeout(r,900));document.startViewTransition=real})()""")
    got = await p.evaluate(ended)
    check(L + 'pressed twice before the first change has begun (a slow device): back in English', got == 'en' and not p.errors, [got, p.errors])
    await p.context.close()
    p = await new_page(browser, url)
    await p.evaluate("showHelp()")
    await p.keyboard.press('Control+K')
    check(L + 'Ctrl+K opens nothing on top of Tips', not await p.evaluate("modesOpen()"))
    await p.context.close()


async def keys_fill_the_bottom(browser, url):
    """Phones upright, tablets and computers: in every mode the keypad reaches the bottom of the screen (the display takes the
    room left over), and the tools' keys are as tall as the Calculator's when there is room, never taller than wide. On a
    computer the keys are about the same size in every mode, Units' and Currency's values sit just above the keys, and the
    side panels are as tall as the calculator, with no boxes around them or the calculator."""
    L = '[keys fill the bottom] '
    state = """(()=>{const f=$('.app-footer').getBoundingClientRect(),keys=[...$$('#keypad button')].map(b=>b.getBoundingClientRect());
      return {gap:Math.round(innerHeight-f.bottom),keyH:keys.length?Math.round(keys[0].height):0,
        tall:keys.some(r=>r.height<=keys[0].height+1&&r.height>r.width+1),scroll:document.documentElement.classList.contains('page-scroll')}})()"""
    modes = ['calc', 'units', 'currency', 'vat', 'pct', 'loan', 'dates', 'fuel', 'energy', 'net', 'transfer', 'numbers', 'equation', 'stats', 'prog', 'hours', 'compare']
    side = """(()=>{const r=s=>$(s).getBoundingClientRect(),c=r('#calculatorCard'),a=r('#sideHistory'),b=r('#sideWork'),cs=getComputedStyle,
      t=r('.topbar');return {on:document.documentElement.classList.contains('side-panels'),frameless:document.documentElement.classList.contains('frameless'),
        h:[Math.round(a.height-c.height),Math.round(b.height-c.height)],box:[cs($('#sideHistory')).backgroundColor,cs($('#calculatorCard')).borderTopColor],
        bar:[Math.round(t.left-c.left),Math.round(c.right-t.right)]}})()"""
    for w, h, touch in [(440, 956, True), (390, 844, True), (412, 780, True), (834, 1194, True), (1024, 768, False), (1280, 860, False),
                        (1440, 900, False), (1920, 1080, False), (1376, 950, True)]:
        D = L + f'{w}x{h} '
        ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=touch, has_touch=touch)
        await ctx.add_init_script(SEED % ('en', 'dark'))
        p = await ctx.new_page()
        await p.goto(url)
        await p.wait_for_timeout(400)
        calcH = (await p.evaluate(state))['keyH']
        for m in modes:
            await p.evaluate("m=>switchMode(m)", m)
            await p.wait_for_timeout(150)
            st = await p.evaluate(state)
            check(D + m + ': nothing left empty under the keypad', st['gap'] <= 14 and not st['scroll'], st)
            check(D + m + ": no key taller than it is wide (Statistics' Add spans rows)", not st['tall'], st)
            if w == 440 and m in ('vat', 'pct', 'numbers', 'stats'):
                check(D + m + ": keys as tall as the Calculator's", abs(st['keyH'] - calcH) <= 2, (st, calcH))
            if not touch and h >= 900 and m != 'dates':
                check(D + m + ": keys about as tall as the Calculator's (one size for every mode on a computer)",
                      abs(st['keyH'] - calcH) <= calcH * .1, (st, calcH))
            if not touch and m in ('calc', 'vat', 'dates'):
                ft = await p.evaluate("(()=>{const f=document.querySelector('.app-footer');return [Math.round(f.getBoundingClientRect().height),!!document.querySelector('.footer-name').offsetWidth]})()")
                check(D + m + ': the footer on one line, with the app name', ft[0] < 30 and ft[1], ft)
            if not touch and m in ('units', 'currency'):
                gap = await p.evaluate("Math.round($('#keypad').getBoundingClientRect().top-[...document.querySelectorAll('#calculatorDisplay .unit-row')].pop().getBoundingClientRect().bottom)")
                check(D + m + ': the two values just above the keys, where the result is in Calculator', 0 <= gap <= 30, gap)
            if not touch and w >= 1280 and m in ('calc', 'vat', 'dates', 'stats'):
                st = await p.evaluate(side)
                check(D + m + ': History and the working as tall as the calculator, no boxes, the title bar over the calculator',
                      st['on'] and st['frameless'] and max(map(abs, st['h'])) <= 2 and st['box'] == ['rgba(0, 0, 0, 0)'] * 2
                      and max(map(abs, st['bar'])) <= 2, st)
        await ctx.close()


async def keyboard_lights(browser, url):
    """Typing on a keyboard lights the matching key on screen, for as long as it is held, in every mode."""
    ctx = await browser.new_context(viewport={'width': 1280, 'height': 860})
    await ctx.add_init_script(SEED % ('en', 'dark'))
    p = await ctx.new_page()
    p.errors = []
    p.on('pageerror', lambda e: p.errors.append(str(e)))
    await p.goto(url)
    await p.wait_for_timeout(300)
    lit = "[...document.querySelectorAll('#keypad .pressed')].map(b=>b.dataset.action||b.dataset.value||b.dataset.sci||b.dataset.mem||b.dataset.g).join()"
    L = '[keyboard lights] '
    calc = [('5', '5'), ('Backspace', 'backspace'), ('+', '+'), ('-', '-'), ('*', '*'), ('/', '/'), ('%', '%'), ('.', ','), (',', ','),
            ('Enter', 'equals'), ('=', 'equals'), ('Delete', 'clear'), ('Escape', 'clear')]
    cases = [
        ('calc', "switchMode('calc')", calc + [('(', 'paren'), (')', 'paren'), ('q', ''), ('^', ''), ('ArrowLeft', '')]),
        ('scientific', "switchMode('calc');if(!sciMode)toggleSci()", calc + [('(', 'open'), (')', 'close'), ('^', 'pow'), ('!', 'fact'), ('i', 'i'), ('F9', 'negate')]),
        ('units', "switchMode('units')", calc + [('(', 'paren')]),
        ('vat', "switchMode('vat')", [('5', '5'), ('Backspace', 'backspace'), (',', ','), ('Escape', 'clear-all'), ('Enter', ''), ('+', '')]),
        ('vat, in its field', "switchMode('vat');$('#amount').focus()", [('5', '5'), ('Backspace', 'backspace'), (',', ',')]),
        ('hours', "switchMode('hours')", [('8', '8'), (':', ',')]),
        ('prog', "switchMode('prog')", [('a', 'A'), ('F', 'F'), ('7', '7')]),
        ('stats', "switchMode('stats')", [('4', '4'), ('-', '-'), ('Enter', 'stat-add')]),
        ('graph', "switchMode('graph')", [('x', 'x'), ('2', '2'), ('^', '^'), ('(', 'paren'), (',', '.'), ('Backspace', 'back'), ('Escape', 'clear'), ('s', '')]),
        ('Tips open', "switchMode('calc');showHelp()", [('5', ''), ('Escape', '')]),
        ('All modes open', "switchMode('calc');openModes()", [('5', ''), ('Escape', '')]),
    ]
    for name, js, keys in cases:
        await p.evaluate(js)
        await p.wait_for_timeout(120)
        wrong = []
        for key, want in keys:
            await p.keyboard.down(key)
            got = await p.evaluate(lit)
            await p.keyboard.up(key)
            await p.wait_for_function("!document.querySelector('#keypad .pressed')", timeout=3000)
            if got != want:
                wrong.append((key, want, got))
        check(L + name + ': each key lights its own on screen and lets go', not wrong, wrong)
    await p.wait_for_timeout(400)
    await p.evaluate("switchMode('calc');if(!sciMode)toggleSci();clearAll()")
    await p.keyboard.type('5')
    await p.evaluate("window.__m=[];new MutationObserver(l=>l.forEach(x=>{if(x.target.classList.contains('pressed'))__m.push(x.target.dataset.mem)})).observe($('#keypad'),{subtree:true,attributes:true,attributeFilter:['class']})")
    await p.keyboard.press('Control+m')
    await p.wait_for_timeout(50)
    check(L + 'Ctrl+M flashes MS', 'ms' in await p.evaluate('__m'), await p.evaluate('__m'))
    await p.wait_for_timeout(200)
    await p.keyboard.down('1')
    await p.keyboard.down('2')
    check(L + 'two keys held light both', await p.evaluate(lit) == '1,2', await p.evaluate(lit))
    await p.evaluate("window.dispatchEvent(new Event('blur'))")
    await p.wait_for_timeout(150)
    check(L + 'leaving the window lets go of all', await p.evaluate(lit) == '', await p.evaluate(lit))
    await p.keyboard.up('1')
    await p.keyboard.up('2')
    check(L + 'no errors', not p.errors, p.errors)
    await ctx.close()


async def keys_and_clipboard(browser, url):
    """Round keys; no Copy result button; holding (or right-clicking) a number gives Copy and
    Paste; Ctrl+C / Ctrl+V; pasted numbers in any common form."""
    L = '[keys, copy, paste] '
    clip = "navigator.clipboard.readText()"
    put = "t=>navigator.clipboard.writeText(t)"
    for touch, (w, h) in [(True, (402, 874)), (False, (1280, 860))]:
        D = L + ('phone ' if touch else 'computer ')
        ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=touch, has_touch=touch)
        await ctx.add_init_script(SEED % ('en', 'dark'))
        await ctx.grant_permissions(['clipboard-read', 'clipboard-write'])
        p = await ctx.new_page()
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        await p.goto(url)
        await p.wait_for_timeout(300)
        check(D + 'no Copy result button', await p.evaluate("!document.querySelector('#copyButton,.bottom-actions')"))
        check(D + 'the keys are round and the theme menu has no key shape choice', await p.evaluate(
            "[document.documentElement.classList.contains('keys-round'),getComputedStyle($('.key[data-value=\"7\"]')).borderTopLeftRadius,(openThemeMenu(),!document.querySelector('#themeMenu [data-key-shape]'))]")
              == [True, '999px', True])
        await p.evaluate("closeThemeMenu()")
        if touch:
            k = await p.evaluate("(()=>{const b=$('.key[data-value=\"7\"]').getBoundingClientRect();return [b.width,b.height]})()")
            check(D + 'upright, the keys grow into the room as circles', abs(k[0] - k[1]) <= 2 and k[1] > 75, k)
        # holding the result: Copy and Paste
        await p.keyboard.type('125*8')
        await p.keyboard.press('Enter')
        await p.wait_for_timeout(100)
        box = await p.evaluate("(()=>{const b=$('#result').getBoundingClientRect();return [b.right-30,b.top+b.height/2]})()")
        if touch:
            await p.evaluate("([x,y])=>{const t=document.elementFromPoint(x,y);t.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,clientX:x,clientY:y,pointerType:'touch',button:0,isPrimary:true}))}", box)
            await p.wait_for_timeout(650)
            await p.evaluate("([x,y])=>{const t=document.elementFromPoint(x,y);t.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,clientX:x,clientY:y,pointerType:'touch',button:0}));t.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:x,clientY:y}))}", box)
        else:
            await p.mouse.click(box[0], box[1], button='right')
        await p.wait_for_timeout(100)
        check(D + ('holding' if touch else 'right-clicking') + ' the result opens Copy and Paste', await p.evaluate(
            "clipMenuOpen()&&[...$$('#clipMenu .clip-row button')].map(b=>b.textContent).join()") == 'Copy,Paste')
        await p.evaluate(put, 'x')
        await p.click('#clipMenu [data-clip="copy"]')
        await p.wait_for_timeout(600)
        check(D + 'Copy copies the result and closes the menu', [await p.evaluate(clip), await p.evaluate("clipMenuOpen()")] == ['1.000', False])
        await p.evaluate(put, '1,234.56')
        await p.evaluate("openClipMenu(clipTarget($('#result')),200,300)")
        await p.click('#clipMenu [data-clip="paste"]')
        await p.wait_for_timeout(150)
        check(D + 'Paste after a result types the number (1,234.56 -> 1.234,56)', await p.evaluate(R) == '1.234,56', await p.evaluate(R))
        await p.keyboard.type('+')
        await p.evaluate(put, '€ -12,5')
        await p.evaluate("openClipMenu(clipTarget($('#result')),200,300)")
        await p.click('#clipMenu [data-clip="paste"]')
        await p.wait_for_timeout(100)
        await p.keyboard.press('Enter')
        await p.wait_for_timeout(100)
        check(D + 'Paste after + starts the next number, its sign kept (1.234,56 + (−12,5))', await p.evaluate(R) == '1.222,06', await p.evaluate(R))
        await p.evaluate(put, '1234567890123456')
        await p.evaluate("openClipMenu(clipTarget($('#result')),200,300)")
        await p.click('#clipMenu [data-clip="paste"]')
        await p.wait_for_timeout(100)
        check(D + 'a number of more than 15 digits is refused', await p.evaluate(R) == '1.222,06', await p.evaluate(R))
        await p.evaluate(put, 'hello')
        await p.evaluate("openClipMenu(clipTarget($('#result')),200,300)")
        await p.click('#clipMenu [data-clip="paste"]')
        await p.wait_for_timeout(100)
        check(D + 'text that is not a number is refused', await p.evaluate(R) == '1.222,06', await p.evaluate(R))
        await p.evaluate("openClipMenu(clipTarget($('#result')),200,300)")
        await p.mouse.click(5, h - 5)
        await p.wait_for_timeout(100)
        check(D + 'a press outside closes the menu', not await p.evaluate("clipMenuOpen()"))
        if not touch:
            await p.keyboard.press('Escape')
            await p.evaluate(put, '2.5')
            await p.keyboard.press('Control+v')
            await p.wait_for_timeout(100)
            check(D + 'Ctrl+V pastes into the calculation', await p.evaluate(R) == '2,5', await p.evaluate(R))
            await p.keyboard.type('*4')
            await p.keyboard.press('Enter')
            await p.keyboard.press('Control+c')
            await p.wait_for_timeout(100)
            check(D + 'Ctrl+C copies the result', await p.evaluate(clip) == '10', await p.evaluate(clip))
        # Units: a value, VAT: the amount (read-only on a phone) and the result
        await p.evaluate("switchMode('units')")
        await p.wait_for_timeout(150)
        await p.evaluate(put, '1.500')
        await p.evaluate("openClipMenu(clipTarget($('#unitValueFrom')),200,300)")
        await p.click('#clipMenu [data-clip="paste"]')
        await p.wait_for_timeout(150)
        check(D + 'Units: Paste on a value converts it', await p.evaluate("[unitValueFrom.value,unitValueTo.value]") == ['1.500', '150'],
              await p.evaluate("[unitValueFrom.value,unitValueTo.value]"))
        await p.evaluate("switchMode('vat')")
        await p.wait_for_timeout(150)
        await p.evaluate(put, '1.234,50 €')
        tgt = "clipTarget($('#amount'))" if touch else "clipTarget($('#calculatorDisplay'))"
        await p.evaluate("openClipMenu(" + tgt + ",200,300)")
        await p.click('#clipMenu [data-clip="paste"]')
        await p.wait_for_timeout(150)
        check(D + 'VAT: Paste fills the amount', await p.evaluate("amount.value") == '1.234,5', await p.evaluate("amount.value"))
        if not touch:
            check(D + 'a field you can type in keeps the browser\'s own menu', await p.evaluate("clipTarget($('#amount'))") is None)
        await p.evaluate("openClipMenu(clipTarget($('#calculatorDisplay')),200,300)")
        await p.click('#clipMenu [data-clip="copy"]')
        await p.wait_for_timeout(600)
        check(D + 'VAT: Copy copies the result', await p.evaluate(clip) == await p.evaluate("toolResult.main"), await p.evaluate(clip))
        check(D + 'no JavaScript errors', not errors, errors)
        await ctx.close()
    # numbers written in other ways
    ctx = await browser.new_context()
    p = await ctx.new_page()
    await p.goto(url)
    got = await p.evaluate("""['1.234,56','1,234.56','12.5','0.125','1.234','1,234,567','€ 1 234,50','-12','(1.000,00)','24%','abc','1.2e5','.5']
      .map(s=>{const n=readPastedNumber(s);return n?(n.neg?'-':'')+n.int+(n.frac?','+n.frac:''):null})""")
    check(L + 'pasted numbers are read in any common form', got == ['1234,56', '1234,56', '12,5', '0,125', '1234', '1234567', '1234,5', '-12',
                                                                    '-1000', '24', None, None, '0,5'], got)
    await ctx.close()


# The ? dialog's card every frame from a call until it rests: how far it is from its place, how visible, how wide
HOW_FRAMES = """async js=>{(0,eval)(js);const c=document.querySelector('#howModal .modal-card'),out=[],t0=performance.now();
  while(performance.now()-t0<600){await new Promise(requestAnimationFrame);const s=getComputedStyle(c);
    if(getComputedStyle(howModal).display!=='none')out.push([new DOMMatrix(s.transform).m42,+s.opacity,c.offsetWidth])}
  return {n:out.length,partway:out.filter(([y,o])=>y>.5&&y<(innerWidth<600?innerHeight*.9:63)||o>.02&&o<.98).length,moved:out.some(x=>x[0]>.5),
    widths:new Set(out.map(x=>x[2])).size,first:out[0],last:out.at(-1),gone:getComputedStyle(howModal).display==='none'}}"""


async def dialog_moves(browser, url):
    """The ? dialog (Tips, the working, Functions) opens and closes with History's movement on phones and computers, keeps its size
    while it goes, turns back when opened again half-way, and only fades with reduced motion."""
    for name, phone in (('phone', True), ('computer', False)):
        p = await new_page(browser, url, phone=phone)
        L = f'[dialog moves {name}] '
        await p.emulate_media(reduced_motion='no-preference')
        for what in ('showHelp()', 'openFunctions()'):
            a = await p.evaluate(HOW_FRAMES, what)
            check(L + what + ' moves into place', a['partway'] >= 3 and a['moved'] and a['last'][:2] == [0, 1] and not a['gone'], a)
            b = await p.evaluate(HOW_FRAMES, 'closeHow()')
            check(L + what + ' moves away at the same size, then is gone', b['partway'] >= 3 and b['moved'] and b['widths'] == 1
                  and b['last'][2] == a['last'][2] and b['gone'], [a, b])
        a = await p.evaluate(HOW_FRAMES, "showHelp();closeHow();showHelp()")
        st = await p.evaluate("[howModal.className,document.querySelector('.help-tips')!==null]")
        check(L + 'opened again while it closes, it stays open', not a['gone'] and a['last'][:2] == [0, 1] and st[1]
              and 'leaving' not in st[0] and 'help-open' in st[0], [a, st])
        await p.evaluate("closeHow()")
        await p.wait_for_timeout(130)
        a = await p.evaluate(HOW_FRAMES, "window.midY=new DOMMatrix(getComputedStyle(document.querySelector('#howModal .modal-card')).transform).m42;showHelp()")
        check(L + 'opened again half-way out, it turns back from there', a['first'][0] <= await p.evaluate('midY') + 1 and a['last'][:2] == [0, 1], [a, await p.evaluate('midY')])
        await p.evaluate("closeHow()")
        await p.wait_for_timeout(500)
        await p.emulate_media(reduced_motion='reduce')
        a = await p.evaluate(HOW_FRAMES, 'showHelp()')
        b = await p.evaluate(HOW_FRAMES, 'closeHow()')
        check(L + 'with reduced motion it only fades', not a['moved'] and not b['moved'] and a['partway'] >= 2 and b['partway'] >= 2
              and b['gone'], [a, b])
        await p.context.close()


async def sheet_pull(browser, url):
    """A finger on a sheet's list: it scrolls to its top and the same drag goes on into closing the sheet, as in History. A short pull
    goes back up, a pull up scrolls, turning back half-way keeps it open, and a drag that starts on an icon doesn't open its mode."""
    p = await new_page(browser, url, phone=True, size=(360, 560))
    await p.emulate_media(reduced_motion='reduce')
    cdp = await p.context.new_cdp_session(p)
    L = '[sheet pull] '

    async def pull(*ys, x=180, step=12, up=True):
        """a finger from ys[0] through the others, evenly, then let go once it rests"""
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x, 'y': ys[0]}]})
        for a, b in zip(ys, ys[1:]):
            n = max(1, round(abs(b - a) / step))
            for k in range(1, n + 1):
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': a + (b - a) * k / n}]})
                await p.wait_for_timeout(16)
        await p.wait_for_timeout(150)
        st = await p.evaluate("(()=>{const c=[...document.querySelectorAll('.modes-card,#howModal .modal-card,#historyPanel')].find(e=>e.offsetParent||e.id==='historyPanel'&&!e.classList.contains('hidden'));return c?Math.round(new DOMMatrix(getComputedStyle(c).transform).m42):null})()")
        await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
        await p.wait_for_timeout(600)
        return st

    async def shape():
        return await p.evaluate("""(()=>{const c=[...document.querySelectorAll('.modes-card,#howModal .modal-card,#historyPanel')].find(e=>e.offsetHeight),m=c.style.clipPath.match(/-?[\\d.]+(?=px)/g).map(Number),r=c.getBoundingClientRect();
          return [c.classList.contains('expanded')&&Math.round(r.top)===10&&Math.round(r.bottom)===innerHeight?'fills':!c.classList.contains('expanded')&&r.top>50&&Math.round(r.bottom)===innerHeight?'floats':'?',...(m.length<7?[0,0]:[m[1],m[2]])]})()""")

    # a press right after the page loads isn't taken for the end of a drag (the page's clock starts at 0)
    got = await p.evaluate("""(()=>{const real=performance.now;performance.now=()=>50;openModes();setModesEdit(true);const n=pinnedModes.length;
      document.querySelector('#modesPins [data-pins=all]').click();const all=pinnedModes.length;document.querySelector('#modesPins [data-pins=default]').click();
      performance.now=real;closeModes();return [n,all,pinnedModes.length]})()""")
    check(L + 'a press in the first moment after loading counts', got == [4, 18, 4], got)
    await p.wait_for_timeout(500)

    for name, show, lst, box in (('Tips', 'showHelp()', '#howContent', '#howModal'), ('Functions', 'openFunctions();document.activeElement.blur()', '#howContent', '#howModal'),
                                 ('All modes', 'openModes()', '#modesList', '#modesModal')):
        state = f"[document.querySelector('{box}').classList.contains('hidden'),Math.round(document.querySelector('{lst}').scrollTop)]"
        await p.set_viewport_size({'width': 360, 'height': 560 if name != 'All modes' else 460})
        await p.evaluate(show)
        await p.wait_for_timeout(500)
        room = await p.evaluate(f"document.querySelector('{lst}').scrollHeight-document.querySelector('{lst}').clientHeight")
        far = min(60, room)
        part = name != 'All modes'  # so low, a sheet only floats
        if part:
            st = [await shape(), await pull(450, 300) > 0, await shape()]
            check(L + name + ': it floats part of the way up, and a pull up fills the screen', st == [['floats', 8, 8], True, ['fills', 0, 0]], st)
        check(L + name + ': its list scrolls here', room > 20, room)
        at = await pull(450 if part else 390, 300 if part else 240)
        st = await p.evaluate(state)
        check(L + name + ': a pull up scrolls the list, the sheet stays', at == 0 and not st[0] and st[1] >= min(80, room - 1), [at, st])
        await p.evaluate(f"document.querySelector('{lst}').scrollTop={far}")
        at = await pull(250, 250 + far + 70)
        st = await p.evaluate(state)
        check(L + name + ': at the top of the list the same pull moves the sheet; let go early it goes back up', st == [False, 0] and 15 <= at <= 75, [at, st])
        await p.evaluate(f"document.querySelector('{lst}').scrollTop={far}")
        at = await pull(250, 250 + far + 90, 200)
        st = await p.evaluate(state)
        check(L + name + ': turned back half-way it stays open and the list scrolls on', at == 0 and not st[0] and st[1] > 0, [at, st])
        await p.evaluate(f"document.querySelector('{lst}').scrollTop={far}")
        await pull(250, 250 + far + 200)
        st = await p.evaluate(state)
        if part and not st[0]:
            st = [await shape(), await pull(300, 480) is not None, *await p.evaluate(state)]
            check(L + name + ': pulled down from fully open it floats again', st[0] == ['floats', 8, 8], st)
            st = st[2:]
        check(L + name + ': pulled on it closes', st[0] and await p.evaluate("mode") == 'calc', st)
        await p.evaluate(show)
        await p.wait_for_timeout(500)
        await pull(250, 400)
        st = await p.evaluate(state)
        check(L + name + ': already at its top, a pull from the list closes it and nothing under the finger is pressed',
              st[0] and await p.evaluate("[mode,expression+current]") == ['calc', ''], [st, await p.evaluate("[mode,expression+current]")])
    await p.set_viewport_size({'width': 360, 'height': 560})
    await p.evaluate("localStorage.setItem('uc-history',JSON.stringify([...Array(40)].map((_,i)=>({id:Date.now()-i,expression:i+'+1',shown:i+'+1',result:String(i+1)}))));openHistory()")
    await p.wait_for_timeout(600)
    await pull(480, 150)
    full = await p.evaluate("historyPanel.classList.contains('expanded')")
    # its corners show the dimmed page: without a border-radius of its own Chromium painted them black (light theme)
    check(L + 'the sheet has round corners of its own, as its cut shape', await p.evaluate("['#historyPanel','.modes-card','#howModal .modal-card'].map(q=>getComputedStyle(document.querySelector(q)).borderTopLeftRadius===SHEET_TOP+'px')") == [True] * 3)
    await p.evaluate("historyList.scrollTop=60")
    await pull(150, 540)
    st = await p.evaluate("[historyPanel.classList.contains('open'),historyPanel.classList.contains('expanded')]")
    check(L + 'History fully open: a pull scrolls its list to the top and goes on into the sheet', full and not st[1], [full, st])
    check(L + 'no page errors', not p.errors, p.errors)
    await p.context.close()


async def dialog_sheets(browser, url):
    """The ? dialog: on a phone a sheet from the bottom, dragged down to close, the calculation in view above it; a dialog on a
    computer. Every tip has its key drawn, a title and a text, in both languages."""
    p = await new_page(browser, url, phone=True)
    L = '[dialog sheets] '
    await p.evaluate("expression='(48+52)×3/4';current='';equals()")
    await p.click('#howButton')
    await p.wait_for_timeout(450)
    st = await p.evaluate("""(()=>{const c=document.querySelector('#howModal .modal-card').getBoundingClientRect(),r=document.querySelector('#result').getBoundingClientRect();
      return [Math.round(c.bottom)===innerHeight,c.top>r.bottom,[...document.querySelectorAll('.how-hl')].map(e=>e.textContent),[...document.querySelectorAll('.how-why div')].map(e=>e.textContent),document.querySelector('.how-result').textContent]})()""")
    check(L + 'the working comes from the bottom, the result in view above it, the next part lit in every step',
          st == [True, True, ['(48 + 52)', '100 × 3', '300 ÷ 4'], ['48 + 52 = 100', '100 × 3 = 300', '300 ÷ 4 = 75'], '=75'], st)
    async def drag(dy):
        b = await p.evaluate("(()=>{const r=document.querySelector('#howModal .modes-handle').getBoundingClientRect();return [r.left+r.width/2,r.top+15]})()")
        await p.mouse.move(*b)
        await p.mouse.down()
        for i in range(1, 6):
            await p.mouse.move(b[0], b[1] + dy * i / 5)
            await p.wait_for_timeout(40)
        await p.mouse.up()
        await p.wait_for_timeout(550)
    await drag(30)
    a = await p.evaluate("[howModal.classList.contains('hidden'),Math.round(document.querySelector('#howModal .modal-card').getBoundingClientRect().bottom)===innerHeight]")
    await drag(160)
    b = await p.evaluate("[howModal.classList.contains('hidden'),getComputedStyle(howModal).display]")
    check(L + 'dragged a little it goes back, dragged down it closes', a == [False, True] and b == [True, 'none'], [a, b])
    await p.click('#helpButton')
    await p.wait_for_timeout(400)
    st = await p.evaluate("(()=>{const c=document.querySelector('#howModal .modal-card').getBoundingClientRect(),h=document.querySelector('#howContent');return [Math.round(c.bottom)===innerHeight,h.scrollHeight>h.clientHeight,h.scrollWidth<=h.clientWidth,document.querySelector('#closeHow').offsetTop>0]})()")
    check(L + 'Tips open in the same sheet and scroll inside it', st == [True, True, True, True], st)
    bad = await p.evaluate("""(()=>{const out=[];for(const l of ['el','en']){setLanguage(l);for(const m of [...MODE_LABELS]){closeHow();switchMode(m);showHelp();
      document.querySelectorAll('.help-tips li').forEach(li=>{const k=li.querySelector('.help-key'),r=document.createRange();r.selectNodeContents(k);
        if(!(k.textContent.trim()||k.querySelector('svg')))out.push(l+m+' no key');if(r.getBoundingClientRect().width>41)out.push(l+' '+m+' key too wide: '+k.textContent);
        if(!li.querySelector('strong').textContent.trim()||!li.querySelector('p').textContent.trim()||/undefined/.test(li.textContent))out.push(l+' '+m+': '+li.textContent)})}}closeHow();return out})()""")
    check(L + 'every tip has its key, a title and a text in both languages', bad == [], bad)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()
    p = await new_page(browser, url)
    await p.evaluate("expression='2+3';current='';equals();showHow()")
    await p.wait_for_timeout(500)
    st = await p.evaluate("(()=>{const c=document.querySelector('#howModal .modal-card').getBoundingClientRect();return [Math.abs((c.top+c.bottom)/2-innerHeight/2)<2,getComputedStyle(document.querySelector('#howModal .modes-handle')).display]})()")
    check(L + 'on a computer it stays a dialog in the middle', st == [True, 'none'], st)
    await p.context.close()


async def unit_tiles(browser, url):
    """Units and Currency: two tiles with the swap button between them, the categories as pills: nothing over anything."""
    clear = """(()=>{const R=e=>e.getBoundingClientRect(),hit=(a,b)=>a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1,out=[],swap=R(unitSwap);
      const ctx=document.createElement('canvas').getContext('2d');
      for(const row of document.querySelectorAll('.unit-row')){const v=row.querySelector('.unit-value'),b=row.querySelector('.unit-unit b'),cs=getComputedStyle(v),r=R(v),fs=parseFloat(cs.fontSize);
        ctx.font=cs.fontWeight+' '+fs+'px '+cs.fontFamily;const w=Math.min(v.scrollWidth,ctx.measureText(v.value).width);
        const pt=parseFloat(cs.paddingTop),pb=parseFloat(cs.paddingBottom),mid=(r.top+pt+r.bottom-pb)/2,ink={left:r.right-parseFloat(cs.paddingRight)-w,right:r.right-parseFloat(cs.paddingRight),top:mid-fs*.36,bottom:mid+fs*.36};
        if(fs<20)out.push('value '+fs+'px');if(hit(ink,swap))out.push('value under the swap button');if(hit(R(b),swap))out.push('name under the swap button');
        if(b.scrollWidth>b.clientWidth)out.push('name cut');const n=R(b);if(hit(ink,{left:n.left,right:n.right,top:n.top+4,bottom:n.bottom-4}))out.push('value over the name')}
      const c=document.querySelector('.unit-cats');if(c&&c.scrollWidth>c.clientWidth)out.push('pills cut');return out})()"""
    for lang in ('el', 'en'):
        for w, h in ((320, 568), (375, 553), (402, 780), (850, 330)):
            p = await new_page(browser, url, lang=lang, phone=True, size=(w, h))
            L = f'[unit tiles {lang} {w}×{h}] '
            await p.evaluate("switchMode('units');'123456,789123'.split('').forEach(k=>unitKeyInput(k))")
            await p.wait_for_timeout(150)
            got = await p.evaluate(clear)
            check(L + 'a long value stays clear of its name and the swap button', got == [], got)
            await p.evaluate("unitCategory.value='speed';unitCategory.dispatchEvent(new Event('change'));unitSwap.click()")
            st = await p.evaluate("[document.querySelector('.unit-cats .active')?.dataset.cat,document.querySelector('.unit-cats .active')?.offsetWidth>0]")
            got = await p.evaluate(clear)
            check(L + 'a category picked under All shows as the lit pill', st == ['speed', True] and got == [], [st, got])
            await p.click('.unit-cats [data-cat=length]:visible, .unit-cats .active:visible')
            await p.evaluate("switchMode('currency');['1','2','5','0'].forEach(k=>unitKeyInput(k));unitTo.value='GBP';unitTo.dispatchEvent(new Event('change'))")
            st = await p.evaluate("[unitTo.previousElementSibling.textContent.slice(0,3),!!document.querySelector('.unit-cats')]")
            got = await p.evaluate(clear)
            check(L + 'Currency: the tiles hold a long currency name', st == ['GBP', False] and got == [], [st, got])
            await p.context.close()
    p = await new_page(browser, url)
    await p.evaluate("switchMode('units')")
    await p.click('.unit-cats [data-cat=mass]')
    st = await p.evaluate("[unitCategory.value,[...unitFrom.options].some(o=>o.value==='kg'),document.querySelector('.unit-cats .active').dataset.cat,document.querySelector('[data-cat=length]').getAttribute('aria-pressed')]")
    check('[unit tiles] a pill picks its category', st == ['mass', True, 'mass', 'false'], st)
    await p.context.close()


async def pick_menus(browser, url):
    """The menus of units, currencies and categories (pick.js): the app's own, a window at the unit or a sheet on phones."""
    p = await new_page(browser, url, lang='el')
    L = '[menus] '
    menu = "(()=>{const c=document.querySelector('.pick-card').getBoundingClientRect(),u=pickFor.parentElement.getBoundingClientRect();return [pickOpen(),Math.round(c.left-u.left),c.top>=u.bottom,c.bottom<=innerHeight,document.activeElement.dataset.value]})()"
    await p.evaluate("switchMode('currency')")
    await p.click('[data-unit-row=from] .pick')
    await p.wait_for_timeout(250)
    st = await p.evaluate(menu)
    check(L + 'a press on the currency opens the menu under it, at the one picked', st == [True, 0, True, True, 'EUR'], st)
    st = await p.evaluate("[...document.querySelectorAll('.pick-option')].slice(0,2).map(o=>[...o.querySelectorAll('span')].map(x=>x.textContent))")
    check(L + 'a currency shows its sign, name and code', st == [['€', 'Ευρώ', 'EUR'], ['$', 'Δολάριο ΗΠΑ', 'USD']], st)
    # letters jump to a name (Greek, no accents needed) or a code; keys stay in the menu
    key = "k=>[...k].forEach(c=>document.activeElement.dispatchEvent(new KeyboardEvent('keydown',{key:c,bubbles:true,cancelable:true})))"
    await p.evaluate(key, 'γιεν')
    st = [await p.evaluate("document.activeElement.dataset.value")]
    await p.wait_for_timeout(950)
    await p.keyboard.type('gb')
    check(L + 'no key lights up behind the menu', await p.evaluate("(()=>{document.activeElement.dispatchEvent(new KeyboardEvent('keydown',{key:'5',code:'Digit5',bubbles:true,cancelable:true}));return !document.querySelector('#keypad .pressed')})()"))
    await p.keyboard.type('gb')
    st += [await p.evaluate("document.activeElement.dataset.value"), await p.evaluate("unitValueFrom.value")]
    check(L + 'typing jumps to a name or a code', st == ['JPY', 'GBP', '0,00'], st)
    await p.keyboard.press('ArrowUp')
    await p.keyboard.press('Enter')
    await p.keyboard.type('12')
    st = await p.evaluate("[unitFrom.value,pickOpen(),unitValueFrom.value,document.querySelector('[data-unit-row=from] .pick').getAttribute('aria-label')]")
    check(L + '↑ and Enter pick the one before, and the keys type numbers again', st == ['USD', False, '12', 'Από: USD · Δολάριο ΗΠΑ'], st)
    await p.focus('[data-unit-row=to] .pick')
    await p.keyboard.press('ArrowDown')
    await p.keyboard.press('Escape')
    st = await p.evaluate("[pickOpen(),unitTo.value,unitValueFrom.value,document.activeElement.className]")
    check(L + '↓ on the button opens it, Esc closes it and clears nothing', st[0] is False and st[2:] == ['12', 'pick'], st)
    await p.wait_for_timeout(250)
    await p.click('[data-unit-row=to] .pick')
    await p.mouse.click(1000, 700)
    check(L + 'a press outside only closes it', await p.evaluate("[pickOpen(),unitValueFrom.value]") == [False, '12'])
    await p.wait_for_timeout(250)
    await p.evaluate("switchMode('transfer')")
    await p.click('.xf-unit:has([data-xf=xfSize]) .pick')
    await p.click('.pick-option[data-value=TiB]')
    st = await p.evaluate("[xfUnit.xfSize,document.querySelector('[data-xf=xfSize]').previousElementSibling.textContent,document.querySelectorAll('.pick-group').length]")
    check(L + 'Transfer: groups of units, and the one pressed is used', st == ['TiB', 'TiB', 2], st)
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()
    # phones: a sheet with a title, and no menu of the device's own
    p = await new_page(browser, url, lang='en', phone=True)
    await p.evaluate("switchMode('currency')")
    await p.tap('[data-unit-row=to] .pick')
    await p.wait_for_timeout(600)
    st = await p.evaluate("(()=>{const c=document.querySelector('.pick-card').getBoundingClientRect();return [Math.round(innerHeight-c.bottom),c.width>=innerWidth-1,document.querySelector('.pick-title').textContent]})()")
    check(L + 'phone: a sheet from the bottom with a title', st == [0, True, 'To'], st)
    await p.tap('.pick-option[data-value=TRY]')
    await p.wait_for_timeout(500)
    st = await p.evaluate("[unitTo.value,pickOpen(),document.querySelector('#pickModal').classList.contains('hidden'),document.querySelectorAll('select:not(.pick-select)').length]")
    check(L + 'phone: a tap picks and the sheet goes', st == ['TRY', False, True, 0], st)
    check(L + 'phone: no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def hours_and_compare(browser, url):
    """Hours: typing and pasting times, the next day; Compare: units, the cheapest marked, History."""
    L = '[hours] '
    p = await new_page(browser, url, 'en')
    await p.evaluate("switchMode('hours');setToolKind('hours','shift')")
    typed = """keys=>{hrFrom.value='';hrFrom.dispatchEvent(new Event('input',{bubbles:true}));setActiveToolInput(hrFrom);
      let refused=0;for(const k of keys){if(!toolKeyInput(k==='<'?'backspace':k))refused++}return hrFrom.value+(refused?' x'+refused:'')}"""
    for keys, want in [('845', '8:45'), ('0845', '08:45'), ('8', '8:'), ('1720', '17:20'), ('17', '17:'), ('2', '2'), ('23', '23:'), ('25', '2:5'), ('2,30', '2:30'), ('0,45', '0:45'),
                       (',30', '0:30'), ('8,,30', '8:30'), ('87', '8: x1'), ('28', '2 x1'), ('8456', '8:45 x1'), ('8<9', '9:'), ('1745<<', '17:'), ('17<<', ''), ('8-', '8: x1')]:
        got = await p.evaluate(typed, keys)
        check(L + f'keys {keys}', got == want, got)
    paste = "x=>{hrFrom.value='';hrFrom.dispatchEvent(new Event('input',{bubbles:true}));pasteIntoField(hrFrom,x);return hrFrom.value}"
    for text, want in [('8:45', '8:45'), ('08.45', '8:45'), ('5:20 pm', '17:20'), ('12:05 AM', '0:05'), ('8h45', '8:45'), (' 17:20:00 ', '17:20'), ('9 μ.μ.', '21:00'), ('9', '9:00'), ('25:00', ''), ('8:75', ''), ('abc', '')]:
        got = await p.evaluate(paste, text)
        check(L + f'paste {text}', got == want, got)
    await p.click('#hrFrom')
    await p.keyboard.press('Control+a')
    await p.keyboard.type('2230')
    await p.keyboard.press('Tab')
    await p.keyboard.type('6:15')
    await p.wait_for_timeout(50)
    check(L + 'typed on a keyboard, over midnight', await p.evaluate("[hrFrom.value,hrTo.value,$('#result').textContent,hrTo.closest('.tool-field').querySelector('span').textContent]") == ['22:30', '6:15', '7 h 45 min', 'To (next day)'],
          await p.evaluate("[hrFrom.value,hrTo.value,$('#result').textContent,hrTo.closest('.tool-field').querySelector('span').textContent]"))
    await p.click('#hrFrom')
    await p.keyboard.press('Home')
    await p.keyboard.press('Delete')
    await p.keyboard.type('1')
    check(L + 'and changed in the middle', await p.evaluate("hrFrom.value") == '12:30', await p.evaluate("hrFrom.value"))
    st = await p.evaluate("(()=>{setActiveToolInput(hrFrom);const k=$('#keypad .tool-key[data-value=\",\"]'),a=k.textContent,off=k.classList.contains('key-off');setActiveToolInput(hrBreak);const b=k.classList.contains('key-off');setActiveToolInput(hrPay);return [a,off,b,k.textContent]})()")
    check(L + 'the , key is : in a time, dimmed for minutes, , for money', st == [':', False, True, ','], st)
    await p.evaluate("clearToolFields();setLanguage('el')")
    await p.wait_for_timeout(500)
    await p.evaluate("pasteIntoField(hrFrom,'8:00');pasteIntoField(hrTo,'16:30');pasteIntoField(hrPay,'10')")
    st = await p.evaluate("[$('#result').textContent,$('#expression').textContent]")
    check(L + 'Greek', st == ['8 h 30 min', '8,5 ώρες · Αμοιβή: 85,00 €'], st)
    L = '[compare] '
    await p.evaluate("setLanguage('en')")
    await p.wait_for_timeout(500)
    await p.evaluate("switchMode('compare');setToolKind('compare','weight');pasteIntoField(cmpP1,'€ 2,49');pasteIntoField(cmpW1,'500 g');pasteIntoField(cmpP2,'4.20 €');pasteIntoField(cmpW2,'1 kg')")
    det = "[$('#result').textContent,[...$$('#cmpDetails div')].map(d=>d.textContent+(d.classList.contains('best')?'*':'')).join(' ')]"
    st = await p.evaluate(det)
    check(L + 'grams against a kilo (its unit pasted too), the cheapest marked', st == ['4,20 €/kg', '4,98 €/kg 4,20 €/kg* –'], st)
    await p.evaluate("(()=>{const s=$('select[data-xf=cmpW1]');s.value='kg';s.dispatchEvent(new Event('change',{bubbles:true}))})()")
    st = await p.evaluate("[xfUnit.cmpW1,xfUnit.cmpW2,xfUnit.cmpW3,$('#result').textContent]")
    check(L + 'a unit picked goes to the empty amounts too; a small price gets more decimals', st == ['kg', 'kg', 'kg', '0,005 €/kg'], st)
    await p.evaluate("(()=>{const s=$('select[data-xf=cmpW1]');s.value='g';s.dispatchEvent(new Event('change',{bubbles:true}))})();clearToolFields();switchMode('calc')")
    await p.evaluate("restoreModeEntry(modeHistory('compare')[0])")
    st = await p.evaluate(det)
    check(L + 'History brings it back with its units', st == ['4,20 €/kg', '4,98 €/kg 4,20 €/kg* –'], st)
    await p.evaluate("setToolKind('compare','volume')")
    check(L + 'another kind starts empty', await p.evaluate("[cmpP1.value,cmpV1.value,$('#cmpDetails').textContent]") == ['', '', '–––'])
    check(L + 'no JavaScript errors', not p.errors, p.errors)
    await p.context.close()


async def search_answers(browser, url):
    """The search in All modes answers questions and calculations (answers.js), and opens the mode with those values."""
    ask = "q=>{const a=modeAnswer(q);return a?a.m+' '+a.r:''}"
    for lang, cases in [('en', [
            ('100 dollars in euros', 'currency 89,24 EUR'), ('$100 to eur', 'currency 89,24 EUR'), ('100 usd', 'currency 89,24 EUR'), ('how many km in 5 miles?', 'units 8,04672 km'), ('5 in in cm', 'units 12,7 cm'),
            ('5 pounds to kg', 'units 2,267962 kg'), ('72 f to c', 'units 22,222222 °C'), ('-5 c in f', 'units 23 °F'), ('60 miles per hour', 'units 96,56064 km/h'), ('100 sq ft to m2', 'units 9,290304 m²'), ('500 GB to GiB', 'units 465,661287 GiB'),
            ('15% of 80', 'pct 12'), ('20% off 80', 'pct 64,00 €'), ('10% tip on 60', 'pct 66,00 €'), ('100 with VAT', 'vat 124,00 €'), ('124 without vat', 'vat 100,00 €'), ('100 plus 13% vat', 'vat 113,00 €'),
            ('200 GB at 1 Gbps', 'transfer 26 min 40 s'), ('50 MB at 10 MB/s', 'transfer 5 s'), ('8:45 - 17:20', 'hours 8 h 35 min'), ('from 22:00 to 6:00', 'hours 8 h'),
            ('5 x 3', 'calc 15'), ('(2+3)^2', 'calc 25'), ('1.250,50 + 10%', 'calc 1.375,55'), ('sqrt(16)', 'calc 4'), ('what is 7-10?', 'calc −3'), ('2^3!', 'calc 64'),
            ('100', ''), ('5+', ''), ('2/0', ''), ('192.168.1.1', ''), ('5 zzz', ''), ('5 km to kg', ''), ('60% vat 100', ''), ('vat', ''), ('tip', ''), ('-5 km', ''), ('25:00 - 8:00', '')]),
            ('el', [
            ('100 δολάρια σε ευρώ', 'currency 89,24 EUR'), ('100 ΔΟΛΑΡΙΑ ΣΕ ΕΥΡΩ', 'currency 89,24 EUR'), ('πόσα ευρώ είναι 100 δολάρια;', 'currency 89,24 EUR'), ('50€', 'currency 56,03 USD'), ('5 μίλια σε χλμ', 'units 8,04672 km'),
            ('10 κιλά σε λίβρες', 'units 22,046226 lb'), ('2 στρέμματα σε τετραγωνικά μέτρα', 'units 2.000 m²'), ('100 χιλιόμετρα την ώρα σε μίλια', 'units 62,137119 mph'), ('90 λεπτά', 'units 1,5 h'), ('10 ναυτικά μίλια σε km', 'units 18,52 km'),
            ('15% του 80', 'pct 12'), ('80 με έκπτωση 20%', 'pct 64,00 €'), ('100 με ΦΠΑ', 'vat 124,00 €'), ('124 χωρίς φπα', 'vat 100,00 €'), ('200 GB στα 100 Mbps', 'transfer 4 h 26 min 40 s'), ('από 9:00 μέχρι 17:00', 'hours 8 h'),
            ('πόσο κάνει 5χ3', 'calc 15'), ('ρίζα του 16', 'calc 4'), ('ΦΠΑ', ''), ('5 κιλά πατάτες', '')])]:
        L = f'[search answers {lang}] '
        p = await new_page(browser, url, lang)
        await p.evaluate("refreshRates(true)")
        for q, want in cases:
            got = await p.evaluate(ask, q)
            check(L + q, got == want, got)
        await p.keyboard.type('12+3')
        before = await p.evaluate('[expression,current]')
        await p.click('#modesButton')
        await p.keyboard.type('100 usd')
        check(L + 'typing shows the answer and changes nothing yet', await p.evaluate("document.querySelector('.mode-answer strong').textContent") == '89,24 EUR' and await p.evaluate('[expression,current]') == before)
        await p.keyboard.press('ArrowDown')
        check(L + '↓ goes to the answer', await p.evaluate("document.activeElement.className") == 'mode-answer')
        await p.keyboard.press('ArrowUp')
        await p.keyboard.press('Enter')
        await p.wait_for_timeout(60)
        st = await p.evaluate("[modesOpen(),currentTab(),unitValueFrom.value,unitValueTo.value,unitFrom.value,unitTo.value]")
        check(L + 'Enter opens Currency with it', st == [False, 'currency', '100,00', '89,24', 'USD', 'EUR'], st)
        for q, js, want in [('100 with vat 13%', "[mode,amount.value,vatRate.value,$('#result').textContent]", ['vat', '100', '13', '113,00 €']),
                            ('1.234,5 - 20% discount', "[mode,toolKind.pct,pctPrice.value,pctOff.value]", ['pct', 'discount', '1.234,5', '20']),
                            ('200 GiB at 50 MB/s', "[mode,xfSize.value,xfUnit.xfSize,xfUnit.xfSpeed,$('#result').textContent]", ['transfer', '200', 'GiB', 'MB/s', '1 h 11 min 35 s']),
                            ('8:45 - 17:20', "[mode,hrFrom.value,hrTo.value,$('#result').textContent]", ['hours', '8:45', '17:20', '8 h 35 min']),
                            ('5 miles in km', "[currentTab(),unitValueFrom.value,unitValueTo.value]", ['units', '5', '8,04672']),
                            ('(2+3)*4', "[mode,$('#result').textContent,$('#expression').textContent]", ['calc', '20', '(2+3)×4'])]:
            await p.click('#modesButton')
            await p.fill('#modesSearch', q)
            await p.click('.mode-answer')
            await p.wait_for_timeout(60)
            st = await p.evaluate(js)
            check(L + f'pressing the answer to "{q}" opens it', st == want, st)
        await p.click('#modesButton')
        await p.fill('#modesSearch', 'zzz')
        check(L + 'nothing found: it says what can be typed', await p.evaluate("!!document.querySelector('.modes-none')&&document.querySelector('.modes-ask').textContent.includes('200 GB')"))
        await p.fill('#modesSearch', '')
        check(L + 'empty: just the modes', await p.evaluate("!document.querySelector('.mode-answer,.modes-ask')&&document.querySelectorAll('.mode-pick').length===MODE_ORDER.length"))
        check(L + 'no JavaScript errors', not p.errors, p.errors)
        await p.context.close()
    p = await new_page(browser, url, 'el', phone=True)
    await p.evaluate("openModes();$('#modesSearch').value='100 δολάρια σε ευρώ';renderModesList();syncModesKeyboard({height:innerHeight-320,scale:1,offsetTop:0})")
    await p.wait_for_timeout(400)
    st = await p.evaluate("[Math.round(innerHeight-document.querySelector('.modes-card').getBoundingClientRect().bottom),document.querySelector('.modes-card').getBoundingClientRect().top>=0]")
    check('[search answers phone] the sheet stands on top of the phone\'s keyboard', st == [320, True], st)
    await p.context.close()


async def undo_and_send(browser, url):
    """Undo after AC in every mode (undo.js) and sending a held number to another mode (send.js)."""
    for lang in ['en', 'el']:
        L = f'[undo and send {lang}] '
        p = await new_page(browser, url, lang)
        U = "!!document.querySelector('#undoButton')"
        await p.keyboard.type('5+5*2')
        await p.keyboard.press('Escape')
        check(L + 'AC offers Undo', await p.evaluate(U) and await p.evaluate("$('#undoButton').textContent") == t('Undo', 'Αναίρεση', lang))
        await p.click('#undoButton')
        check(L + 'Undo brings the calculation back', [await p.evaluate(R), await p.evaluate(U)] == ['5+5×2', False], await p.evaluate(R))
        await p.keyboard.press('Enter')
        await p.wait_for_timeout(60)
        await p.keyboard.press('Escape')
        await p.keyboard.press('Control+z')
        await p.wait_for_timeout(60)
        check(L + 'Ctrl+Z brings a result back with its calculation and its working',
              [await p.evaluate(R), await p.evaluate(X), await p.evaluate("justCalculated&&!!howData?.steps?.length")] == ['15', '5+5×2', True])
        await p.keyboard.type('+1')
        await p.keyboard.press('Enter')
        check(L + 'and it can be carried on', await p.evaluate(R) == '16', await p.evaluate(R))
        await p.keyboard.press('Escape')
        await p.keyboard.type('7')
        check(L + 'a new number takes the offer away', not await p.evaluate(U))
        await p.keyboard.press('Escape')
        check(L + 'a lone number is not worth an Undo', not await p.evaluate(U))
        await p.keyboard.type('8/0')
        await p.keyboard.press('Enter')
        await p.keyboard.press('Escape')
        await p.click('#undoButton')
        check(L + 'an error comes back too, with its calculation', await p.evaluate("calcError") == 'DIV0' and await p.evaluate(X) == '8÷0')
        await p.keyboard.press('Escape')
        await p.evaluate("setLanguage(lang==='el'?'en':'el')")
        await p.wait_for_timeout(500)
        check(L + 'the button changes language in place', await p.evaluate("$('#undoButton').textContent") == t('Αναίρεση', 'Undo', lang))
        await p.evaluate("setLanguage(lang==='el'?'en':'el')")
        await p.wait_for_timeout(500)
        await p.evaluate("switchMode('vat')")
        check(L + 'another mode has no Undo', not await p.evaluate(U))
        await p.evaluate("switchMode('calc')")
        check(L + 'nor the Calculator after coming back', not await p.evaluate(U))
        # every other mode: what was there comes back
        for name, fill, clear, state in [
            ('Units', "switchMode('units');for(const k of '5*12')unitKeyInput(k)", "unitKeyInput('clear')", "[unitValueFrom.value,unitValueTo.value]"),
            ('Currency', "switchMode('currency');for(const k of '20+5')unitKeyInput(k)", "clearEverything()", "[unitValueFrom.value,unitValueTo.value]"),
            ('VAT', "switchMode('vat');toolKeyInput('5');toolKeyInput('0')", "clearToolFields()", "[amount.value,vatRate.value,$('#result').textContent]"),
            ('Interest', "switchMode('loan');setToolKind('loan','loan');for(const [i,v] of [['loanAmount','1000'],['loanRate','4'],['loanYears','5']]){$('#'+i).value=v;$('#'+i).dispatchEvent(new Event('input',{bubbles:true}))}",
             "clearEverything()", "[loanAmount.value,loanRate.value,loanYears.value,$('#result').textContent]"),
            ('Statistics', "switchMode('stats');for(const v of ['4','8']){toolKeyInput(v);statAdd()}", "clearToolFields()", "[$$('.stat-chip').length,$('#result').textContent]"),
            ('Subnet', "switchMode('net');for(const k of '1921681105')toolKeyInput(k)", "clearToolFields()", "[netIp.value,netPrefix.value,$('#result').textContent]"),
            ('Programmer', "switchMode('prog');toolKeyInput('9');toolKeyInput('9')", "clearToolFields()", "[progDec.value,progHex.value,$('#result').textContent]"),
            ('Transfer', "switchMode('transfer');setToolKind('transfer','time');for(const [i,v] of [['xfSize','20'],['xfSpeed','100']]){$('#'+i).value=v;$('#'+i).dispatchEvent(new Event('input',{bubbles:true}))}",
             "clearToolFields()", "[xfSize.value,xfSpeed.value,$('#result').textContent]"),
            ('Hours', "switchMode('hours');setToolKind('hours','shift');for(const k of '845')toolKeyInput(k);setActiveToolInput(hrTo);for(const k of '1720')toolKeyInput(k)", "clearToolFields()", "[hrFrom.value,hrTo.value,$('#result').textContent]"),
            ('Compare', "switchMode('compare');setToolKind('compare','weight');pasteIntoField(cmpP1,'2,49');pasteIntoField(cmpW1,'500 g')", "clearToolFields()", "[cmpP1.value,cmpW1.value,$('#result').textContent]"),
            ('Graph', "switchMode('graph');graph.fns=['x^2','sin(x)'];graph.active=0;graphChanged()", "clearEverything()", "[graph.fns.join('|')]"),
        ]:
            await p.evaluate(fill)
            before = await p.evaluate(state)
            await p.evaluate(clear)
            offered, empty = await p.evaluate(U), await p.evaluate(state)
            await p.evaluate("runUndo()")
            check(L + f'{name}: Undo after AC', offered and empty != before and await p.evaluate(state) == before and not await p.evaluate(U),
                  [before, empty, await p.evaluate(state)])
        await p.evaluate("switchMode('pct');setToolKind('pct','discount');pasteIntoField(pctPrice,'80');pasteIntoField(pctOff,'25');clearToolFields();setToolKind('pct','tip')")
        check(L + 'another kind of the same tool has no Undo', not await p.evaluate(U))
        await p.evaluate("setToolKind('pct','of')")

        # sending a number
        rows = "[...$$('#clipMenu [data-send]')].map(b=>b.dataset.send+':'+b.querySelector('span').textContent+':'+b.querySelector('em').textContent)"
        await p.evaluate("switchMode('calc');for(const c of '1250')digit(c);openClipMenu(clipTarget($('#result')),300,300)")
        got = await p.evaluate(rows)
        want = ['vat:' + t('With VAT 24%', 'Με ΦΠΑ 24%', lang) + ':1.550,00 €', 'currency:' + t('EUR to USD', 'EUR σε USD', lang) + ':1.400,75 USD',
                'pct:' + t('Percent', 'Ποσοστά', lang) + ':' + t('% of', '% του', lang), 'units:' + t('Units', 'Μονάδες', lang) + ':']
        check(L + 'the menu lists the modes with what the number becomes there', got == want, got)
        await p.click('#clipMenu [data-send="vat"]')
        check(L + 'sent to VAT, the result is the one shown', await p.evaluate("[mode,amount.value,$('#result').textContent,clipMenuOpen()]") == ['vat', '1.250', '1.550,00 €', False])
        await p.evaluate("openClipMenu(clipTarget($('#result')),300,300)")
        await p.click('#clipMenu [data-send="currency"]')
        check(L + 'a VAT result to Currency', await p.evaluate("[currentTab(),unitValueFrom.value,unitValueTo.value]") == ['currency', '1.550,00', '1.736,93'],
              await p.evaluate("[currentTab(),unitValueFrom.value,unitValueTo.value]"))
        await p.evaluate("unitKeyInput('7')")
        check(L + 'and a digit then starts a new number', await p.evaluate("unitValueFrom.value") == '7')
        await p.evaluate("unitKeyInput('0');openClipMenu(clipTarget($('#unitValueTo')),300,300)")
        await p.click('#clipMenu [data-send="calc"]')
        check(L + 'a converted value to the Calculator, as shown', await p.evaluate(R) == '78,44', await p.evaluate(R))
        await p.keyboard.type('+1')
        await p.keyboard.press('Enter')
        await p.evaluate("openClipMenu(clipTarget($('#result')),300,300)")
        await p.click('#clipMenu [data-send="pct"]')
        check(L + 'to Percent: the number is filled in and the percentage is next',
              await p.evaluate("[mode,pctOfNum.value,toolActiveInput.id]") == ['pct', '79,44', 'pctOfRate'])
        await p.evaluate("vatAction='remove';switchMode('calc');for(const c of '124')digit(c);negate();openClipMenu(clipTarget($('#result')),300,300)")
        got = await p.evaluate(rows)
        check(L + 'with Remove VAT the number loses it, and a negative one works', got[0] == 'vat:' + t('Without VAT 24%', 'Χωρίς ΦΠΑ 24%', lang) + ':-100,00 €', got)
        await p.evaluate("closeClipMenu();setToolKind('pct','discount');openClipMenu(clipTarget($('#result')),300,300)")
        check(L + 'a negative number is not offered where it makes no sense', not any(r.startswith('pct:') for r in await p.evaluate(rows)))
        await p.click('#clipMenu [data-send="vat"]')
        check(L + 'and goes in with its sign', await p.evaluate("[amount.value,$('#result').textContent]") == ['-124', '-100,00 €'],
              await p.evaluate("[amount.value,$('#result').textContent]"))
        # full precision to Units, 15 digits in a field, and nothing to send where there is no plain number
        await p.evaluate("vatAction='add';setToolKind('pct','of');switchMode('calc');expression='1÷3';current='';equals();sendTo('units',sendValue(copyValue(),true))")
        check(L + 'a result goes to Units with all its decimals', (await p.evaluate("unitExpressions.from")).startswith('0.33333333333333333333'))
        await p.evaluate("switchMode('calc');expression='10÷3';current='';equals();sendTo('vat',sendValue(copyValue(),true))")
        check(L + 'and to a field with up to ten', await p.evaluate("amount.value") == '3,3333333333', await p.evaluate("amount.value"))
        none = "(clipSend===null&&!$$('#clipMenu [data-send]').length)"
        for name, js in [('nothing typed', "switchMode('calc')"), ('a complex result', "switchMode('calc');expression='2×i';current='';equals()"),
                         ('an error', "switchMode('calc');expression='8÷0';current='';equals()"),
                         ('an address', "switchMode('net');for(const k of '1921681105')toolKeyInput(k)"),
                         ('a percentage', "switchMode('pct');setToolKind('pct','change');pasteIntoField(pctFrom,'80');pasteIntoField(pctTo,'100')"),
                         ('a time', "switchMode('loan');setToolKind('loan','payoff');for(const [i,v] of [['payAmount','1000'],['payRate','4'],['payMonthly','100']])pasteIntoField($('#'+i),v)")]:
            await p.evaluate(js + ";openClipMenu(clipTarget($('#result')),300,300)")
            check(L + f'{name}: only Copy and Paste', await p.evaluate(none), await p.evaluate(rows))
            await p.evaluate("closeClipMenu()")
        await p.evaluate("switchMode('calc');expression='10^20';current='';equals();openClipMenu(clipTarget($('#result')),300,300)")
        check(L + 'a number too long for a field goes only to Currency and Units', [r.split(':')[0] for r in await p.evaluate(rows)] == ['currency', 'units'], await p.evaluate(rows))
        check(L + 'no JavaScript errors', not p.errors, p.errors)
        await p.context.close()


async def phone_size(browser, url, name, w, h, wide, scroll, lang, touch=True):
    """One phone (or a computer's window, touch=False) in one language: every tab (PHONE_TABS) and every sheet (PHONE_SHEETS) through LAYOUT_PROBE."""
    L = f'[phones {name} {w}×{h} {lang}] '
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, is_mobile=touch, has_touch=touch)
    await ctx.add_init_script(SEED % (lang, 'dark'))
    if wide:
        await ctx.add_init_script("new MutationObserver((m,o)=>{if(document.head){const s=document.createElement('style');"
                                  "s.textContent='*{font-family:\"DejaVu Sans\",sans-serif!important}';document.head.prepend(s);o.disconnect()}})"
                                  ".observe(document,{childList:true,subtree:true})")
    await ctx.route('https://api.frankfurter.dev/**', lambda r: r.fulfill(status=200, content_type='application/json', body=RATES_JSON,
                                                                          headers={'Access-Control-Allow-Origin': '*'}))
    p = await ctx.new_page()
    errors = []
    p.on('pageerror', lambda e: errors.append(str(e)))
    await p.goto(url)
    await p.wait_for_timeout(300)
    side = w > h  # sideways: smaller keys and switches are allowed (screen.md)
    tap = 20 if not touch else 24 if side else 30  # a mouse hits smaller buttons
    bad = {}
    for tab, js in PHONE_TABS:
        await p.evaluate(js)
        await p.evaluate(SETTLED, '.app-shell')
        found = await p.evaluate(LAYOUT_PROBE, {'scope': '.app-shell', 'minKey': 24 if side else 30, 'minTap': tap, 'sheet': False})
        if await p.evaluate("document.documentElement.classList.contains('page-scroll')") and not ({tab, '*'} & scroll):
            found = ['the page scrolls'] + found
        if found:
            bad[tab] = found
    await p.evaluate("if(sciMode)toggleSci();switchMode('calc');expression='';current='';render()")
    for sheet, js, box, close in PHONE_SHEETS:
        await p.evaluate(js)
        await p.wait_for_timeout(100)  # until it starts to move
        await p.evaluate(SETTLED, box)
        found = await p.evaluate(LAYOUT_PROBE, {'scope': box, 'minKey': 0, 'minTap': tap, 'sheet': True})
        if found:
            bad[sheet] = found
        await p.evaluate(close)
        await p.wait_for_timeout(250)
    check(L + 'every tab, sheet and popup: no text over text, nothing cut or off the screen, keys and buttons big enough', not bad, bad)
    check(L + 'no JavaScript errors', not errors, errors)
    await ctx.close()


async def phone_sizes(browser, url):
    """Popular phone sizes (PHONES) and a computer's windows (COMPUTERS), both languages, six at a time: every
    tab and sheet, see phone_size and tests/layout_probe.js. `python3 tests/test_app.py --phones` runs only this."""
    limit = asyncio.Semaphore(6)

    async def one(*a):
        async with limit:
            await phone_size(browser, url, *a)
    await asyncio.gather(*[one(name, w, h, wide, scroll, lang) for name, w, h, wide, scroll in PHONES for lang in ['en', 'el']],
                         *[one(name, w, h, wide, scroll, lang, False) for name, w, h, wide, scroll in COMPUTERS for lang in ['en', 'el']])


def built_site():
    """With --site: the folder tools/build.mjs made is public/ with the scripts joined into one js/app.js and the CSS
    minified, and nothing else changed or missing."""
    L = '[build] '
    src, html = re.findall(r'<script src="(js/[^"?]+)\?v=', (PUBLIC / 'index.html').read_text()), (SITE / 'index.html').read_text()
    check(L + 'the page loads one script, js/app.js, of this version', re.findall(r'<script src="([^"]+)"', html) == [f'js/app.js?v={VERSION}'],
          re.findall(r'<script src="([^"]+)"', html))
    plain = lambda h: re.sub(r'<!--[^>]*Plain scripts[^>]*-->\n|<script src="js/[^"]+"></script>\n', '', h)
    check(L + 'the page is otherwise the same as public/index.html', plain(html) == plain((PUBLIC / 'index.html').read_text()))
    files = lambda d: {f.relative_to(d).as_posix() for f in d.rglob('*') if f.is_file()}
    want = (files(PUBLIC) - set(src)) | {'js/app.js'}
    check(L + 'every other file is there, none of the joined scripts', files(SITE) == want, files(SITE) ^ want)
    same = [f for f in want - {'index.html', 'styles.css', 'js/app.js'} if (SITE / f).read_bytes() != (PUBLIC / f).read_bytes()]
    check(L + 'other files are copied unchanged', not same, same)
    size = lambda *fs: sum(f.stat().st_size for f in fs)
    check(L + 'the joined scripts and the styles are smaller', size(SITE / 'js/app.js') < size(*(PUBLIC / f for f in src)) and
          size(SITE / 'styles.css') < size(PUBLIC / 'styles.css'))
    js = (SITE / 'js/app.js').read_text()
    check(L + 'every script is in it: all their top-level functions, with their names',
          all(re.search(r'\bfunction ' + name + r'\(', js) for f in src for name in re.findall(r'^function (\w+)\(', (PUBLIC / f).read_text(), re.M)))


async def main():
    if SITE != PUBLIC:
        built_site()
    url = serve()
    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        # Every test function, by name; --only name,name runs just those, --phones only the phone sizes. Each opens its own
        # pages, so PARALLEL of them run at once; those that measure moments (holding, dragging, animations) run alone after.
        jobs, alone = {}, {}

        def job(fn, *a, name='', single=False):
            (alone if single else jobs).setdefault(name or fn.__name__, []).append((fn, a))
        for lang, theme in [('en', 'dark'), ('el', 'light')]:
            job(desktop, browser, url, lang, theme)
            job(scientific, browser, url, lang, theme)
            job(limits, browser, url, lang, theme)
        job(limits, browser, url, 'en', 'dark', True)
        for lang, theme, size in [('en', 'dark', (390, 844)), ('el', 'light', (360, 740)), ('en', 'light', (820, 1180)),
                                  ('el', 'dark', (844, 390)), ('en', 'light', (740, 360))]:  # the last two: phones held sideways
            job(phone, browser, url, lang, theme, size)
        for fn in [tool_charts, field_limits]:
            job(fn, browser, url, False)
            job(fn, browser, url, True)
        for fn in [odd_keys, reads_right, random_keys, tool_answers, window_changes, own_themes, icons, update_keeps_themes, no_fuel_log, screen_reader, sideways_every_tab, upright_small_phones,
                   touch_areas, more_decimals, tablets, keys_fill_the_bottom, how_buttons_in_place, all_modes, esc_everywhere,
                   history_per_mode, history_groups, shortcuts, ios_app, offline_status_and_turning, sideways_and_chips,
                   big_screen_dialogs, explanations, side_panels, foldables, memory_keys, no_magnifier, more_functions,
                   live_result, undo_and_send, unit_tiles, pick_menus, dialog_sheets, dialog_moves, sheet_pull, hours_and_compare, search_answers, complex_numbers, numbers_equations, statistics, programmer, transfer, currency_offline, result_bar]:
            job(fn, browser, url)
        for fn in [offline, cloudflare_check, preview_site]:
            job(fn, browser)
        for fn in [keyboard_lights, keys_and_clipboard, tab_bar, pill_drag, history_drag, history_swipe, press_feedback]:
            job(fn, browser, url, single=True)
        job(phone_sizes, browser, url, single=True)  # runs its own pages side by side
        if '--phones' in sys.argv or '--only' in sys.argv:
            only = ['phone_sizes'] if '--phones' in sys.argv else sys.argv[sys.argv.index('--only') + 1].split(',')
            unknown = [n for n in only if n not in jobs and n not in alone]
            if unknown:
                sys.exit('no such test: ' + ', '.join(unknown))
            jobs, alone = [{n: v for n, v in d.items() if n in only} for d in (jobs, alone)]
        limit = asyncio.Semaphore(PARALLEL)

        async def run(fn, a):
            async with limit:
                start = time.time()
                try:
                    await fn(*a)
                except Exception as e:  # one broken test doesn't stop the others
                    check(f'{fn.__name__} ran to its end', False, f'{type(e).__name__}: {e}')
                if '--times' in sys.argv:
                    print(f'{time.time() - start:6.1f} s  {fn.__name__}')
        await asyncio.gather(*[run(fn, a) for calls in jobs.values() for fn, a in calls])
        for calls in alone.values():
            for fn, a in calls:
                await run(fn, a)
        await browser.close()
    print(f'{sum(results)}/{len(results)} checks passed')
    sys.exit(0 if all(results) else 1)


if __name__ == '__main__':
    asyncio.run(main())
