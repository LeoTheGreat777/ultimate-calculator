# Tools, Units and Currency

Part of the notes in CLAUDE.md (read that first). Covers tools.js, units.js, currency.js, dates.js, numtools.js, stats.js, prog.js, net.js, transfer.js, hours.js, compare.js, history.js, the tool charts in charts.js.

- **Tool modes** are `TOOL_MODES` (core.js): use it rather than listing them. Defaults (VAT rate 24, Subnet /24, Dates today)
  are `TOOL_DEFAULTS`, filled in on entering the mode and after AC. Percent (`of`: % of a number, the first kind since 0.29.0, a plain exact number with X ± % under it and "X is % of what?" in the working; discount, change, tip), Interest (`loan`:
  loan, payoff, savings) Dates (between, add), Subnet (`net`: subnet, hosts) and Energy (`device`: W × hours × days × price; `kwh`: kWh already known × price, exact with `ratField`, no chart; both share the `energyR` id, still cleared on a kind change) have kinds on a switch above their fields: `KIND_FIELDS`, `KIND_LABELS`, `toolKind[mode]`, `setToolKind`,
  `kindPanelHtml`; switching kinds re-renders only the fields, AC (and changing kind) clears the kind on screen. In
  landscape a kind's fields share one row (`.kind-grid`, `--f`, one-line labels); the tip always does (`ONE_ROW_KINDS`). `FIELD_TYPE` marks fields that aren't plain numbers:
  'count' (People: digits only; the , key is dimmed), 'int' (Dates' days: may be negative; the , key becomes ±),
  'date' (the device's own date picker, `<input type="date">`, value YYYY-MM-DD, not on the keypad), 'ip'/'mask'
  (`dottedField`: digits and dots, each part ≤ 255, via `dottedKey`, which adds the dot itself after a third digit or
  before a digit that can't fit, and ignores a dot typed right after one; the , key types a dot;
  / in the address jumps to the prefix, a pasted 10.0.0.5/16 fills both). The tip has nothing filled in: People left empty means one person, and its
  grey hint says 1. A tip split between people is rounded
  up to the cent (`ratCentsUp`) so the shares cover the bill. Interest (`loanNumbers`, floats like Fuel/Energy): yearly
  rate, interest monthly, months = round(years × 12) up to 1200; a loan's payment is rounded to cents; savings deposits
  come at the end of each month, an empty starting amount or deposit counts as 0. Payoff (`payoffNumbers`): months to
  pay a loan with a given payment (the last one smaller), or `never` when the payment doesn't cover a month's interest. Dates (dates.js) count days in UTC
  (`dayNumber`), years 1000–9999; From and Date start at today (`TOOL_DEFAULTS`). The "Working days" chip on the
  display (`renderDateBar`, `dateCount`, saved as a choice) counts Monday–Friday without Greek public holidays
  (`greekHolidays`, `orthodoxEaster`): "between" counts both dates, "add" skips non-working days from the day after.
  "Between" has no number to type, so `#keypad.date-details` shows a details list instead of keys; filling it in fits the
  screen again (`fitLayoutSoon`), and on a short screen the list scrolls in its own space (`fit-list`, screen.md).
  With a mouse (`ownCalendar`), a date is a button (`datePickHtml`, its `value` is YYYY-MM-DD) opening the app's
  calendar (`openCalendar`, `#calPop`: days/months/years views, holidays dotted); touch devices keep `<input type="date">`.
  Subnet (net.js): /31 = 2 addresses, /32 = 1, else 2^(32−p) − 2. Its details grid (`#netDetails`, `renderNetDetails`)
  always shows its cells (– until a result) so the layout doesn't jump; a long value (255.255.255.192) gets a smaller font,
  never "…". Sideways the left side is wider (Subnet's keypad has three columns) and the details are two columns of
  "label  value" lines, readable on a big iPhone; on shorter screens `fitLandscape` hides them (`fit-no-details`)
  and the working under ? still has it. "Between" in Dates says "Pick two dates." until both are picked, also sideways.
  Numbers (numtools.js; kinds `gcd`: a, b, c optional; `factors`: n) works on whole numbers with BigInt ('count' fields, up to
  15 digits): GCD and LCM through the prime factorisations, the factors by trial division to 100000 and then Pollard's rho
  with a Miller–Rabin test, the divisors' count and sum. Equations (kinds `quad`: a, b, c, an empty one counts as 0, a = 0
  is the linear case; `sys2`: a₁ b₁ c₁ / a₂ b₂ c₂) are exact fractions: Δ exact, √Δ simplified in the working (x = −1 ± √2),
  complex roots as a + bi (complex.js); a system with D = 0 has no or infinitely many solutions. The form line above the
  fields (`eqForm`) goes on a very short sideways screen (`fit-no-form`); sideways the system's six fields share one row.
  Their keypad has ± beside 0.
- **Statistics** (stats.js, mode `stats`, no kinds): one field (`statX`) whose box also holds the list as chips
  (`#statList`; the chips scroll, the typing part stays in view). The list is text in the tool's inputs, `statList`
  ("12;15,5;-3": decimal comma, no dots), so History saves and restores it like a field. Add (the keypad's tall key,
  `data-action="stat-add"`, or Enter) puts the number in; a tap on a chip takes it out; ⌫ on an empty field brings the
  last one back to edit; several numbers pasted at once (a spreadsheet column, "1 2 3", "1;2,5") all go in; up to 1000.
  Its keypad has four columns (`.stat-keypad`: ± top right, Add spanning four rows). Results are exact fractions up
  to the roots: average (the result), median, s (÷ n − 1, '–' for one number) and σ (÷ n), min, max, sum in
  `#statDetails` (Subnet's `.net-details` look; `fit-no-details` hides it on a very short sideways screen); the working
  adds variance, range and mode.
- **Programmer** (prog.js, mode `prog`, Greek name "Δυαδικό": "Προγραμματιστής" didn't fit the tiles and tabs):
  four fields, `progDec` `progHex` `progBin` `progOct` (FIELD_TYPE 'base'), one whole number 0 … 2⁶⁴ − 1. Typing in one
  (keypad, keyboard, paste; `progInput` runs from the input handler: digits of its base only, a pasted 0x/0b/0o dropped,
  grouped again with the cursor kept: decimal 1.234, hex/binary in fours, octal in threes) makes it `progSource` and
  `progCalculate` fills the others. Past 64 bits is refused with "Up to 64 bits". The display shows hex while decimal is
  typed, decimal otherwise, and the bits. Its keypad (`progKeypadHtml`, `.prog-keypad`, 5 × 4): A–F on the left, the
  digits on the right, ⌫ AC under the letters, no C (it would read as the hex digit); keys a base hasn't got are dimmed
  (`progDimKeys`). Having 4 rows, its keys are taller sideways than other tabs' (the sideways test leaves it out, like Graph);
  on a very short sideways screen (`fit-tight`) the four fields share one row with their short labels DEC HEX BIN OCT. The working: place values to decimal; repeated division for the other bases (rows joined with \n:
  explain.js gives such text `.how-rows`, white-space: pre-line). ⌫ to the last digit of a field empties all four (`progInput`), it doesn't fill back from another field.
- **Hours** (hours.js, mode `hours`, "Ώρες"; kinds `shift`: from, to, break in minutes; `sum`: a field a weekday; both take € per hour).
  Whole minutes, the pay exact and rounded to cents. A shift ending at or before its start ends the next day (the To label says so,
  the same time is 24 h). Times are `FIELD_TYPE` 'time' (`timeField`): `timeKey` puts the colon in (845 is 8:45, 1720 is 17:20;
  the , key types one), `timeTyped` checks typed text, `pastedTime` reads 08.45, 8h45, 5:20 pm. Half typed (8:4) gives no result.
- **Compare** (compare.js, mode `compare`, "Σύγκριση"; kinds `weight`, `volume`, `pieces`): two or three products, a column each
  (`.cmp-grid`: price over amount), the lowest price per kg, L or piece as the result, and each one's own under its column
  (`#cmpDetails`, the cheapest lit; hidden with `fit-no-details`). Amounts are Transfer's fields with a unit (`XF_KIND`,
  `xfUnit`: 'weight' and 'volume'); a unit picked also goes to the amounts still empty (`cmpSameUnit`). Prices show 2 decimals,
  more when two different ones would look the same or as 0,00. The percentage is against the next cheapest.
- **Transfer** (transfer.js, mode `transfer`, Greek name "Μεταφορά"; kinds `time`: size ÷ speed, `size`: speed × time,
  `speed`: size ÷ time). Size, Speed and Time (`xfSize`, `xfSpeed`, `xfTime`, the keys of `XF_KIND`) are a number with its unit
  in one box (`xfFieldHtml`: the input that `field()` makes, then the unit). Overhead % (`xfLoss`, a plain field, 0–99, empty
  = none) is the share of the speed that carries no data: time = size ÷ (speed × (1 − %)), size = speed × (1 − %) × time,
  speed = size ÷ time ÷ (1 − %) (the line's speed; the line under it gives the net one). Units (`XF_UNITS`: whole BigInt
  factors in bits, bits per second and seconds): kB MB GB TB (×1000) and KiB MiB GiB TiB (×1024); kbps Mbps Gbps, kB/s MB/s
  GB/s, KiB/s MiB/s GiB/s; s min h day. The units picked are `xfUnit` (GB, Mbps, h at first): saved in `uc-tools` (`xf`),
  kept when the kind changes or AC clears the numbers, stored with a History entry (`choices.xf`: the units of that kind's
  fields, `xfChoices`) and brought back with it (`xfSetUnits`, which checks them). Picking a unit (`xfPickUnit`) keeps the
  number, works the result out again and changes the field's grey example (`xfExample`: 1 for Gbps, 100 for Mbps).
  The unit on screen is text (`.xf-unit b`, not a span: `fitShortLabels` and the label styles take every span in a field)
  with a drawn arrow, as wide as its text; the menu is a `<select>` with clear text lying over it, since a select by itself is
  as wide as its longest choice and three fields then don't fit one row sideways. The select stays `opacity:1`, so the tests'
  tap-size checks see it. Its choices are grouped with titles (`XF_GROUPS`, optgroup). After a pick the select is blurred
  (as in Units), so digits typed go to that field. The maths is exact (`rat`); only what is shown is rounded: a time reads
  `26 min 40 s` (`xfDuration`: milliseconds under a second, seconds with two decimals under a minute, whole seconds under a
  day, whole minutes under a year of 365 days, then years and days; h, min, s are symbols in both languages, days and years
  are words), a size or speed is in the unit it reaches with two decimals (`xfScaled`; 999,996 MB shows as 1 GB). Size's
  result is in GB with GiB beside it (the other way round when the speed is in KiB/s, MiB/s or GiB/s); Speed's is in bits per
  second with bytes under it (MiB/s when the size is binary). The working converts in steps titled like Units' ("1 GB = 8
  Gbit", `xfStep`, `xfOtherSpeed`), marks a rounded time with ≈ and has 10 decimals like every working. A paste with a unit
  ("200 GB", "1gbps", "12.5 MiB/s", "90 min") picks the unit too (`xfPastedUnit`; b is bits, B bytes): the fields' input
  handler (tools.js) calls it once the number has been taken, with the text as it was pasted (`pasteIntoField` hands it over
  as `pastedText` on its input event; a paste typed into the field is read from the field), so a paste that is refused
  leaves the unit alone. No chart, no details grid.
- **Fields are tiles** (`.tool-field`, styles.css): the name is at the top of the tile, the input fills it whole, so a tap anywhere picks the
  field. The one being typed in is tinted (`--field-on`), not framed. Two to a row; with an odd number the first has the whole row (not
  sideways or in `fit-row`). Sizes come from the variables on `.tool-panel` (`--th` height, `--tt` `--tb` `--tf` `--tx`), changed for small
  screens in one place. A new kind of field (dates, Statistics' list, Transfer's units) keeps the same tile.
- **The bar of parts** (`SPLITS`, `renderSplit`, `.split`): under the result of the kinds where it is made of two parts (VAT, discount,
  tip, loan, payoff, savings), what each is and how much. `setToolResult`'s fourth argument gives them: `{title, parts: [[name, number], [name, number]]}`;
  the line above the result is then the title. It is there, grey, before there is a result, so nothing moves while typing. Long amounts go
  under their names (`fitSplit`, `.two`). It takes `SPLIT_H` (44px): `fitLayout` leaves it out (`.fit-no-split`) where the keys would get
  under `SPLIT_KEYS` (50px), or smaller at all on a computer or sideways; the line above the result then says it in words (`detail`), so always give both.
- **Switches** (VAT add/remove, the kinds of Percent, Interest and Dates) are one generic segmented control: `TOGGLES`, `toggleHtml`
  (a button that doesn't fit even at 9,5px uses its `SWITCH_SHORT` text: Greek «Φιλοδ.», «Μεταβ.», «Έκπτ.» on a 320px phone; GitHub's wider font needs both),
  `renderToggles`, `setupToggleSlide` (tap, drag, swipe, ← →), `.seg-toggle` in styles.css (`--n` options, `--i` chosen).
- **Changing mode clears the mode you leave** (`resetModeInput`, called by `switchMode`): numbers typed and results
  go, in every mode (Percent, Interest, Dates: also changing kind; Graph goes back to `graphDefault`). Only Calculator -> Units carries
  the number. Kept: choices (units picked, VAT add/remove, the kinds, Deg/Rad, f(x)), History. Typed values are
  not saved across visits; `saveTools`/`loadTools` keep only those choices. AC clears a tool.
- **History per mode** (history.js): the Calculator keeps its calculations in `uc-history` (its chart too); every other mode
  keeps its own in `uc-history-modes` ({tab: entries}, 50 each): a tool's kind, choices and fields with its line in both
  languages (`modeSnapshot` runs the tool once per language), Units'/Currency's category, units and values, Graph's
  functions. Tools have no =, so `recordModeHistory` saves what is finished when you leave the mode, press AC/Esc, change
  kind, copy the result, or the app goes to the background (also = in Units, AC in Graph); the same one twice is kept
  once. The sheet shows the mode on screen (`History · VAT`); tapping an entry brings its numbers back
  (`restoreModeEntry`), Delete all empties that mode only. Clear all asks first without moving anything: the button
  itself turns into a red "Delete all?" (`confirmShort`, `.armed`; the chart button hides meanwhile, so the header never gets
  wider); a second press deletes, a press elsewhere or 4 s put it back (`clearHistoryConfirm`, `clearHistoryPress`); a press
  outside the sheet and Esc also only take it back, History stays open (`historyBackdropClick`); screen
  readers hear the full `confirm` question. It is dimmed when there is nothing to clear (`syncHistoryButtons`). A new mode: make `modeSnapshot`/`restoreModeEntry` know it.
- **History groups** (`historyRowsHtml`): entries come in `<section class="history-group">` with a sticky `<h3 class="history-group-title">`,
  by when they were made (`historyGroupKey`: an entry's `t`, or its id, which is `Date.now()` plus a fraction): Today, Yesterday,
  Previous 7 days (2–7 days ago), Previous 30 days (8–30), then each calendar month (`MONTHS` from dates.js; another year's
  gets the year, `historyGroupTitle`). Texts `histToday`, `histYesterday`, `hist7`, `hist30`. The sheet and the PC panel both use it.
- **An entry is one line** (`.history-main`, a wrapping flex row): the calculation on the left, the result at the right edge, or under it when they don't
  fit side by side. With a mouse a small × deletes it; on a touch screen a swipe to the left does (`setupHistorySwipe`, for the sheet's list and
  the PC panel's): it uncovers Delete (`--sx`, 88px), past 60% of the width it deletes on letting go. One entry is open at a time and a
  press elsewhere in the list only closes it. `historySwiping` keeps the sheet's own drag out of it. The button's text is its `data-label` (× with a mouse).
- **The sheet** (styles.css, after the History sheet rules): the sheet's own background is transparent; `#historyPanel::before`
  (z-index -1) is solid (`--card`), so nothing behind it shows through. A colour or blur on the sheet itself would make it the bar's backdrop root, and
  the bar and titles would then show as lighter stripes. `.history-bar` (handle, title, buttons) lies over the list
  (`position:absolute`), with only a blur, so at rest it looks like the rest of the sheet; once the list scrolls,
  `markHistoryStuck` sets `.scrolled` on the sheet and `.stuck` on the title under the bar, which get `--glass-edge` colour.
  The list starts under the bar (`padding-top:var(--hbar)`, the bar's height kept by a ResizeObserver in `setupHistorySheet`),
  so rows scroll under it. Group titles in the sheet are full width, blurred the same way; a sticky title's `top` counts from inside the list's padding, so `top:0` keeps it just under the bar.
  With the chart open the list starts below the chart instead.
- **Dragging the sheet** (`setupHistoryGestures`, touch events on the whole sheet): like the iPhone's, it follows the finger from
  anywhere, entries too. The first move decides (iPhone decides then whether the page may scroll): from the bar always the sheet;
  from the list the sheet when dragging down at the list's top or up while not fully open, else the list scrolls natively.
  Under 6 px is a tap; after a drag the next click is swallowed (the entry isn't used). Past fully open the list scrolls on.
  On letting go: `speed` (last 100 ms) projects where it would go: half, full (`snap`) or closed. The mouse drags the bar
  (pointer events). Touch moves on the sheet and backdrop are `preventDefault`ed, and a page that fits is scrolled back to the
  top (layout.js): iPhone otherwise moved the page up under the status bar blur. Animation: .42s `cubic-bezier(.22,1,.36,1)`.
  Only `transform` animates, never the height (a height change lays the page out every frame, which held it at 60 Hz): while
  dragged or snapping the sheet has `.moving` (fully open's height, pushed down by `translate`, `startMoving`/`place`), and on
  `transitionend` (`settle`) it gets its resting height back (half or `.expanded`) with no visible jump. `currentHeight` is the
  height less the transform's y, so a drag can catch it mid-animation. The scroll handler measures titles once a frame (rAF).
- **Number fields** (every tool field but dates and IP/mask, `groupedField`) show thousands as they are typed: 10000 ->
  10.000 (`groupDigits` in the `input` handler, the cursor kept in place). In them a dot is always a thousands dot and the
  comma the decimal, so read a field with `fieldValue(id)` (the text without dots), never `.value`; `liveToolNumber` and
  `ratField` already do. A paste may use dots either way (`pastedNumber`: 12.5 is a decimal, 1.234 and 1.234,5 thousands).
  Backspace/Delete next to a dot removes the digit beyond it. **Limits:** `FIELD_MAX` gives some fields a top (rates
  50%, discount and tip 100%, hours 24, years 100, L/100 km 100, days 36500): a key past it is refused and the label
  says "Up to 50%" for a moment (`refuseLimit`). `POSITIVE_FIELDS` refuse − (prices, rates, distances…; VAT's amount
  and % change's values may be negative).
- **Tool fields on a computer** edit like text boxes: a focused field keeps the browser's own Backspace, Delete and
  cursor (selection respected); the global handler only takes over when no field has the focus (keys go to the
  highlighted field, at the end). Comma and − are still the app's (one comma; − changes the sign).
- **Units' screen** (`renderUnitsDisplay`, units.js; Currency too): `.unit-bar` (?, the categories as pills, All), then two tiles
  (`.unit-row`: the unit's name, the value; the one typed in is tinted) with `#unitSwap` between them. `fitUnitPills` keeps as many
  pills as fit, in `UNIT_PILLS` order, the one on screen always among them; All (`#unitCategory`, a see-through select) has every category.
  `fitUnitNames` writes the names, the symbol or code where a name would reach the swap button. Everything in a tile is sized from its height
  (`--urow`, `unitRowH`, 44–84px), so a long value stays clear of the name and the button.
- **Currency** is the Units mode with `unitView==='currency'` (core.js): tab id `currency`, `mode` stays `'units'`;
  `currentTab()` gives the tab on screen (tabs, Tips use it), `switchMode('currency')` sets the view. The category menu
  is hidden (Units' own menu leaves `currency` out) and `#rateInfo` shows the pair's rate and the rates' date; tap
  to update. Rates (currency.js): ECB reference rates per euro from `https://api.frankfurter.dev/v1/latest` (CORS),
  fetched at most hourly in the background (on start, and with `checkForUpdate` whenever the app comes back to the
  screen: `backOnScreen` in main.js) and on entering the tab; saved in `uc-rates`; `RATES_SNAPSHOT` before
  the first fetch (update it now and then). The rate line says "offline" by itself when the last fetch failed or the
  device has no connection (`ratesOffline`, `online`/`offline` events; back online it fetches again). Strings, converted with fractions (`currencyRate`). Values show as money
  (`formatMoneyValue`: 2 decimals, more under 1); where a name doesn't fit its tile only the code shows. Tests stub the URL.
- **Tool charts** (the bars button, `showToolChart`/`drawToolChart` in charts.js) answer a question rather than redraw
  the result, mostly as HTML so numbers stay sharp: Fuel a 3×3 grid of the cost at ±0,10 €/L and ±0,5 L/100 km (the
  middle is the result) plus return trip and per 100 km; VAT the same amount at 24, 13 and 6% (and the rate typed);
  Energy cost and kWh per hour, day, month, year (the days typed highlighted); a loan or payoff year by year
  (`loanYears`: interest per year, rounded so the years add up to the result's interest, and what's left). Bar rows
  are `chRows` (`.chart-body` grid, `.crow`). Savings keeps its canvas line chart (`chLineChart`).
- **Money from a product** (Fuel, Energy, their charts): `centsOf(...factors)` multiplies exactly and rounds half up, so 20,475 is
  20,48 (floats gave 20,47).
- **A reason instead of a blank or "—":** what has no answer says why in the line under it: too many hosts or a prefix over 32
  (Subnet), a payoff over 100 years, a date past the years 1000–9999 or over 50.000 working days (Dates), 0 in GCD and factors,
  an impossible system (Equations: No solution).
- **Pasting with Ctrl+V** into a tool field: plain digits go in as typed; anything else ("€ 1.234,50", a cell with its line
  break) goes through `pasteIntoField` (the `paste` listener in tools.js), so it is read or refused with a shake. Statistics'
  field takes several numbers and has its own listener.
- **Graph's keys** (`graphKey`): one operator takes the place of another (a minus may follow × ÷ ^), × ÷ + need something before
  them, a number has one comma, and the x² key ends a power (x² then 3 is x²×3, x² twice (x²)²).
- **Graph's key points** (`graphKeyPoints`): `zeros` and `turns` look for sign changes and for touching points (x² − 2x + 1), at the
  edge of where a function exists too (√(x − 2)); a function that is 0 over a stretch, or two equal ones, gives none.
- **No fuel log:** Fuel has no save/saved-entries buttons; don't add them.
