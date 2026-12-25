# Calculator: the maths and the keys

Part of the notes in CLAUDE.md (read that first). Covers numbers.js, calculator.js, complex.js, explain.js, memory.js, funcs.js, clip.js, undo.js, send.js.

- **Exact math:** the calculator uses fractions (`rat`, `ratAdd`, ... with BigInt), never floats.
  `evalExpr` parses with operator precedence; `50+10%` = 55, `50×10%` = 5. Results show rounded to
  6 decimals and at most 16 significant digits (`formatRat`); from 10¹⁶ up, and for values that would round to 0,
  `1,234567 × 10²⁰` (`ratScientific`, superscript exponent). The same in Units, tools (`money`) and charts (`chNum`).
  The Calculator's finished result shows up to 10 decimals when they fit at 70% of the display's font size or more
  (`#result` data-long / data-short, picked by `fitDisplayText`, again when the width changes), like the iPhone: 1 ÷ 7 =
  0,1428571429; copying copies what is shown, and carrying on shows it the same way (`shownResult`, `carry.plain` for ⌫).
  History keeps 6. The working (?) shows real numbers with up to 10 decimals (`HOW_DECIMALS`, `ratShown`, `howResult`;
  e + 5 = 7,7182818285 as on the display), complex parts keep 6 like the display; Units' working shows
  numbers like the converted value (`formatUnitResult`). A Result over 18 characters gets `.longer` (smaller) to fit a phone.
  Numbers the 6-decimal form writes with a power of ten keep it (`formatRatLong`, display and working: 3,33715 × 10⁻¹⁰,
  not 0,0000000003). The working's first step says what each symbol is worth (`symbolsStep`: e, π, φ with their
  names, i = √(−1), physical constants with unit and name), each once, in the order typed. Tests read the result after its frame, or accept either form.
- **Limits** (numbers.js, as on Windows' calculator): typed numbers have at most 15 digits (`MAX_DIGITS`, `digitCount`)
  in every mode, a calculation at most 150 characters (`MAX_INPUT`; Graph functions 120), and every step of a
  calculation must stay below 10¹⁰⁰⁰⁰ and (unless 0) above 10⁻¹⁰⁰⁰⁰ (`ratLimit`), else "Too large"/"Too small".
  That also keeps everything fast: exact powers only up to 40000 bits, beyond that logarithms (`ratPowApprox`).
  A key that can't do anything (a second comma, % after a bracket, = after an operator) calls `refuseKey()` (a small shake, a short vibration) and changes nothing.
- **Errors:** `calcError` ('DIV0', 'BIG', 'SMALL', 'MATH'; texts `errDiv0`… via `ERROR_TEXT`) shows the reason in place
  of the result with the calculation above it, until the next key, which goes on from the calculation (AC clears).
  Units shows the reason on the other value (`unitError`). Never put "Error" into `current`.
- **Carry:** continuing after a result uses its full-precision value (`carryText`, `carry`), but the
  screen shows it rounded via `formatExpressionDisplay`. Use that function to display expressions. `carryShown` puts it in
  brackets where it would read wrongly: (2,43 × 10¹⁹)², 5×(−3). % on a result makes it a percent (50 → 50%). A digit or bracket
  that starts a new calculation drops `carry`.
- **The live result** (`livePreviewText`, like Pixel's calculator): while a real calculation is typed, its value as it
  stands shows in `#resultAlt` *above* the calculation, grey (`--muted`), about half its size, no = sign; `.has-live` on the
  display. Worked out from `liveText` (operators and open functions at the end left out, open brackets closed, `tidyParens`)
  on the whole calculation (`typedText`, also after the cursor). None for a number alone (`PLAIN_NUMBER`, also (5) and a
  carried result with an operator), an error or a value too large/small (5 ÷ 0 shows nothing until =), and never in other
  modes. Formatted with `fmt` (6 decimals). It saves nothing; = works as before (calculation above, ?, History) and the
  result shows at once, with no animation (a calculator answers instantly). The calculation's size is capped by
  the room left under the f(x) chip and the live line (`container-type:size`, `--live-h`; compact displays have their own
  sizes). A calculation with i or ∠ keeps the complex line under it instead.
- **= with no calculation** (`equals`): a number alone (`PLAIN_NUMBER`, also `(455)` once its brackets go) saves
  nothing to History and changes nothing. = again after a result repeats the last operation (2 + 3 = 5, = 8,
  `repeatEquals`; not the minus of 10⁻³); with none to repeat (2 × (3 + 4), 5 %, a result after ±) it does nothing. A held Enter or = key
  (`e.repeat`) runs once, in the Calculator, Units and Statistics.
- **Brackets:** useless ones are dropped (`tidyParens`, `closeParen`): `((5))` -> `5`, open ones at the end
  are dropped on =. A number or `(` after `)`, and a number after `%` or a finished power (7²), adds `×` first, also after brackets
  that were dropped, (5)6 -> 5×6 (`numberClosed`). `)` does nothing (and shakes) unless it closes a bracket or goes around a calculation. Same in Units.
  With no bracket open, `)` (Scientific, keyboard) and the basic pad's ( ) after a calculation put brackets around
  everything before the cursor: 5+5 -> (5+5) (`wrapAll`; only when an operator stands outside brackets, `topOperator`, so after
  a single value ( ) still opens one, 5 -> 5×(). Same in Units.
  Each bracket still open in the text as shown (`openParens`, numbers.js, counted on `formatExpressionDisplay`, so the
  display's own 25−(− counts too) shows a faded ) at the end (`#result` data-ghost, drawn by `.result[data-ghost]::after`,
  so it is in no `textContent`: copy, tests and `caretFromPoint` never see it); none after = or an error, none in other
  modes (`renderTool` removes it). Graph does the same in the function's line (`.graph-fn-ghost`, the cursor before it)
  and writes the function with its brackets closed in Key points. Units' values are text boxes and have none.
- **C / AC:** the key shows C while anything is typed (5, 5+, 5+5), AC with nothing typed, after a result or an error.
  C clears the number being typed (with the cursor in a number, the whole number); with none (5+), everything. Same in
  Units (`unitTyped` for the label, `unitEntry` for what C clears). Delete = C, Esc = AC on a keyboard.
- **Undo** (undo.js), in every mode: whatever clears everything takes `undoState()` first (a function that puts the screen
  back, exact values, the working and errors included) and calls `offerUndo(it)` after. `syncUndo`, called by each mode's
  display drawing, shows `#undoButton` at the display's bottom left (Graph: top right of the graph) and drops the offer once
  something new is typed or the mode or kind changes. A lone number, or a single field, gets no offer. Ctrl+Z does the same.
  A new way to clear a mode must do these two calls.
- **The cursor** (`caretTail`, `caretOn`): a tap on the calculation being typed (`caretFromPoint`, the nearest of
  `caretStops`) or ← → Home End (`moveCaret`) puts a cursor in it (`.caret`, kept in view by `fitDisplayText`). What is before
  it stays `expression` + `current`, so every key works there as at the end; what is after it is `caretTail`, and
  `typedText()` is the whole calculation (use it, not expression+current, for anything that reads what is typed). Where the
  two meet, a × goes between two values (2 before (5+5) -> 2×(5+5)) and an operator typed before another replaces it;
  `caretTo` makes that real when the cursor moves. It never stands inside a function's name, a constant, a power's digits or
  a carried result; a digit right after a carried result edits it as shown (`carry.plain`). = works out everything and drops
  the cursor, as do AC and a result; it also hides when it goes back to the end (`caretTo` sets `caretOn` only before
  the end). A tap at the end, End or → to the end shows it there for a moment first (`flashCaret`, `CARET_FLASH_MS`
  1,5 s, `.caret.flash` fades out), so the tap is seen to have worked; any change to the calculation hides it at once. The display marks the cursor with `CARET` (U+0007), which `formatInputDisplay` keeps in
  place (grouping stays right: 1.2|34.567).
- **Editing a finished calculation** (`editCalculation`, a tap on `#expression`): after = the calculation above the result
  comes back down to edit, like the iPhone (`expression` = `lastExpression`, the result and `lastOperation` go, the cursor
  flashes at the end, the live result shows); = saves it again as a new entry. Above an error it clears the error and
  leaves the calculation to fix. Refused (`refuseKey`) when what is shown is not `formatExpressionDisplay(lastExpression)`
  (a result loaded from History that went on from an older one keeps its long carried digits).
- **Scientific:** a view of the Calculator, not a mode: the f(x) switch on the display (`sciMode`, `uc-sci`; the only chip
  there, the angle unit is the keypad's Deg/Rad key; at the display's top-left in line with the bar of tabs, as tall as ?; it looks like a tab of the bar above: the key colour, no border, filled with the accent while on (`.sci-chip`, also the M chip and Dates' Working days chip), and
  Dates' Working days chip sits in the same place) adds the
  five memory keys and 24 more in six columns above the basic ones (`sciKeysHtml`, `.keypad.sci`, the memory keys in `.mem-row`; labels size with
  the pad's width, `cqw`, and labels over 4 characters get `.long`, so sinh⁻¹ fits a 320px phone). Sideways they stand beside the basic keys
  in five rows: memory the first column, the rest placed by `SCI_LAND` (`--lr`/`--lc`; ⋯ two columns wide).
  Rows: 2nd Deg sin cos tan hyp · x² xʸ √x ln log log₂ · ( ) 1/x x! π e · EE nCr mod i ∠ ⋯. In Scientific the basic pad's
  ( ) key is ± (`negate`), as ( and ) are keys there; ) with nothing open is refused. Rand (2nd on ∠) types a number from 0 to 1 with up to
  10 decimals like MR (it replaces a number being typed; after a value it adds ×). log₂ is a function (`log₂(`), exact for powers of 2. Functions apply to the value
  just typed / the result / the bracket just closed (`sciKey`, `lastValueStart`), else open `sin(`. x², xʸ, ʸ√x and x! take the whole value, so a negative one or a power gets brackets: (−3)², (9²)². 2nd swaps keys
  for inverses (x³ ʸ√x ∛x eˣ 10ˣ 2ˣ); Deg/Rad is `angleUnit` (`uc-angle`). The engine (numbers.js: `evalExpr`, `ratPow`, `sciFunction`)
  stays exact where the answer is exact and rounds floats to 15 digits otherwise. Shown with superscripts and sin⁻¹
  (`sciPretty`). Keyboard: ^ and !.
  A fourth row: **hyp** (`sciHyp`: sin cos tan become sinh cosh tanh, 2nd their inverses), **nCr** (2nd nPr), **mod** (2nd |x|), **i**, **∠** (2nd Rand; it needs a size before it, else `refuseKey`, like x², xʸ, x!)
  and **⋯** (φ is there, with π and e) (funcs.js: every function, cot sec csc and the hyperbolic ones with inverses, abs, and the constants, with a search).
  Key labels are the same in Greek and English, as on calculators (hyp, 2nd, Deg/Rad, EE and sin cos tan, no ημ συν εφ);
  `sciAria` says in words what each key does, in the language (trig names from `FN_TITLE`, explain.js).
  Functions are `FN_NAMES` (numbers.js, longest first; `FN_ALT`, `FN_END`, `FN_OPEN_END` build the regexes, so a new one is added
  in one place). nCr, nPr and mod are one-letter operators in the calculation: `C`, `P` (above × ÷, like Casio) and `m` (at × ÷;
  shown " mod "); `OP_END`/`OP_OPEN_END` know them, `VALUE_END` knows φ and constants. Constants (`CONSTS`, CODATA 2018, the
  exact ones in `CONST_EXACT`) are `⟨id⟩` in the calculation and their symbol on screen (`constPretty`); ⌫ removes one whole.
- **EE:** 2 EE 3 is one number. It is kept as `2⋅10^3` (`EE_MUL`, a × of its own) and `expandEE` (numbers.js) writes it out for the
  maths, the working and the display: `2×10^3`, in brackets after ÷, a sign or nCr, `1÷(2×10³)`. 2 × 10 xʸ 3 typed by hand stays
  a multiplication. The exponent is a whole number (`,` and % are refused), an operator right after EE takes its place, C clears the whole number, ± in an exponent changes the exponent's sign, ⌫ removes `×10` whole, the cursor doesn't go inside it.
- **Edits in the middle:** a `)` never stands without its `(`: ⌫ on a `(` or function also takes the `)` after the cursor
  that closed it (`looseCloses`), and `tidyParens` drops any other. = waits (`HALF_DONE`) while a bracket holds nothing or ends with an operator. A bracket or function isn't opened right before an operator or between a value and its `)` (`opensHere`);
  brackets around a number whose sign is taken off go too (`dropPair`); = first puts right what a deletion left (`tidyTyped`:
  (+15) → 15, 02 → 2, `5,+3` → 5+3) and refuses a calculation that starts with × ÷.
- **± and holding keys:** holding ⌫, C or AC clears everything while still held (`HOLD_KEYS`, `clearEverything`; C turns into AC
  while still held and big, like the iPhone's calculator; in the tools C stays C, AC is its own key; in Graph every function), holding − flips the sign (`negate`, Units: `unitKeyInput('negate')`), holding + takes a minus off
  (`makePositive`, Units `'positive'`; only where `valueIsNegative`/`unitIsNegative`, otherwise + is a plus however long it is held);
  On a keyboard holding − does the same (`keyMinusDown` in ui.js, + too when there is a minus to take off: a − waits for its key-up, or the next key, before
  typing a minus), as do F9 and Shift + − (`_`). A tap on − is always minus. ± (`negate`) changes the sign of the last value and ± again always takes it off:
  - a number just typed gets real brackets, 15 → `(−15)` in `expression`, so a digit after them is multiplied ((−15)×6), ⌫ takes
    them apart like typed ones (after ⌫ the number left at the end is `current` again, `caretTo`) and a calculation can then go
    inside; C clears it as the number being typed, % goes inside it, (−15%), and is still a percent (`signedPercent`: 100+(−10%) = 90);
  - a bracket, function, constant or power just closed: (5+3) → `(−(5+3))`, sin(30) → `(−sin(30))` (`lastValueStart`);
  - with nothing typed yet (at the start, after an operator, or a lone 0) the minus waits in `current` for its number
    (`LONE_MINUS`), as − after × ÷ does, so 5 × ± 3 + 2, 5 × − 3 + 2 and 5 × 3 ± + 2 are all 5×(−3)+2. − again adds nothing, + × ÷
    take its place, ⌫ and ± remove it, = waits. In a bracket just opened it only adds the sign;
  - a result: −(5+3), and back to the calculation as it was (`beforeNegate`).
  Units does the same (`typeUnitKey`; there a finished value just changes sign). A minus made with ± is stored as `−` (U+2212), one typed with
  the − key as `-`; the maths reads both the same (`tokenize`, `normalizeUnitExpression`). Display (`formatInputDisplay`):
  after an operator any value with a sign of its own is in brackets, `5×(−25)`, `7+(−ln(3))`, `5×(−(2+3))` (`bracketSigns`,
  `valueEnd`, numbers.js; display only), so two signs never stand side by side; at the start only a ± number is, `(−5)`, a typed
  one stays `-5`; none there before a power (−3² is −9, (−3)² is 9). A result turned negative with ± carries on as `(−84)+2` (`resultNegated`). Finished results stay plain.
  Every minus the Calculator shows (display, result, History, the working) is the long `−` (`minusSign`, numbers.js;
  `formatExpressionDisplay` also shows a − typed after an operator as `25−(−`); copying a result gives a plain `-`.
  Units has the same keypad as the calculator, including ( ).
- **The working (?)** (explain.js): a tool's `how` is `{formula, steps:[{title, text, before?, bits?}], result, legend?}`, drawn by
  `howHtml`. A Calculator step has `before`: the calculation as it stands with the part worked out in this step marked (`n.now` in
  `exprText`), shown large with the reason and the sum under it; such a working has no formula on top. The Calculator's comes from `explanationForExpression`, which recomputes every step with the same exact maths and
  returns null (no ?) rather than working that doesn't end in the result on screen, and with no steps (25 − 25i alone) ? is hidden; a rounded number in it ends in …
  (`ratShown`). Every minus in it is the long − (`minusSign`). A step in brackets with work outside is titled "Brackets
  first: …" the first time, "Inside the brackets: …" for the next steps in the same brackets or the brackets around them,
  and "Next brackets: …" for another pair (`bracketsTitle`); powers are superscripts (`supText`); trig steps say
  degrees or radians. Units/Currency compute theirs when ? is pressed (`unitsHow`, the `#unitHow` button in their toolbar).
  Arrows shown in text get U+FE0E (→\uFE0E), or iOS may draw them as emoji. On phones it is a sheet from the bottom (screen.md).
- **Complex numbers** (complex.js): a value is a fraction when real, `{re, im}` (im ≠ 0) when not; `cx()` turns one with im 0
  back into a fraction, so real calculations never see the difference. `evalExpr` uses `vAdd`, `vMul`, `vPow`,
  `sciFunctionV`… (exact + − × ÷ and whole powers; floats rounded to 15 digits for the rest, a part under 1e−13 of the size
  is 0). √, even roots and ln/log of a negative number are complex (√−4 = 2i); other real domain errors stay errors. `i` is a
  number in the calculation (`2×i` shows as 2i), `∠` an operator as tight as ^ (r∠θ, θ in the angle unit). In degrees sin and cos of a non-quarter angle come from one
  quarter turn (`degSinCos`: sin x = cos(90° − x) is the same number), so sin 45° − cos 45° = 0 and (5 + 5i) × 1∠45 = 7,071068i exactly
  on screen, not 5 × 10⁻¹⁵ + 7,071068i. A complex result
  carried on is `⟪⟫` (`carryCx`; shown without spaces like a typed one, `(5+5i)×2`; History stores it written out, `expandCarry`); History and memory keep `re|im` strings
  (`vToStore`/`vFromStore`). `fmt` shows complex values as a+bi; the Calculator shows r∠θ under it at the same time, no button
  (`renderResultAlt`, `#resultAlt`, `.has-alt` makes the result a little smaller): under a complex result, and while a
  calculation with i, ∠ or a carried complex is typed its value as it stands (`liveValue`; "= 5 − i  ·  5,09902 ∠ …", the
  a+bi part left out when it is what was typed). A real calculation gets the live result above it instead (below); other modes remove the line (`renderTool`).
  Room for it on short phones (Pixel 9a in Scientific): Scientific's display never goes below 116px (94px on the smallest
  phones, `FIT.sci`/`FIT.tight.sci`; `compact` there turns on the compact sizes too), and in a compact display a finished
  complex result gets a lower calculation row (28px) and its size is capped by the display's height (`container-type:size`,
  `100cqh`), so the result and the line never overlap.
  The working ends a complex result with its polar form (r = √(a² + b²), θ = atan2(b; a)). Mod, nCr, nPr and ! of a complex number are errors. The working folds 2 × i and 3 + 2i into written numbers.
- **Memory** (memory.js): one exact number (`memory`, saved in `uc-memory`). The number
  on screen (`memScreenValue`) is the result, else the number being typed, else what is typed so far. MR types the memory as a
  number of up to 15 significant digits (very large/small ones as `(1.2×10^20)`); after any memory key the next digit starts
  a new number (`memFresh`). The keys are the first row of the scientific keys (`memKeysHtml`, `.mem-key`, `data-mem`;
  Scientific only, like the iPhone): the basic keypad has none, sideways they are the first column. The M chip
  sits in `#sciBar` beside f(x) whenever something is kept, and the keyboard works either way: Ctrl+M MS, Ctrl+P M+,
  Ctrl+Q M−, Ctrl+R MR, Ctrl+L MC (`memKeydown`).
- **Copy and Paste** (clip.js; there is no copy button): pressing and holding a number (480 ms, `CLIP_HOLD`) or
  right-clicking it opens a small menu with Copy and Paste (`openClipMenu`, `#clipMenu`, above the finger; a press
  outside or Esc closes it, and the click that ends the hold does nothing else, so it never moves the cursor). Where:
  the Calculator's display, Units' two values, a tool's result, and tool fields that are read-only (touch screens; on a
  computer a field is a text box and keeps the browser's own menu) (`clipTarget`). Copy takes what the screen shows
  (`copyValue`: the result, the calculation being typed, Units' converted value, a tool's result); a tap on a finished
  result still copies it. Paste (`navigator.clipboard.readText`; hidden where the browser has none) reads one number
  written in any common way (`readPastedNumber` in numbers.js: 1.234,56, 1,234.56, € 12, −3,5, (1.000) negative; one
  comma is a decimal comma, one dot a thousands dot only in 1.234) and types it through the keys, so every limit holds
  (15 digits, a field's top): in the Calculator it replaces the number being typed or starts the next one, a minus waiting stays, and
  10%, 2i and 2,43 × 10¹⁹ go back in as copied (`pasteCalc`), in Units it becomes the value converted from (`pasteUnits`), in a field it replaces the value as a
  keyboard paste would (`pasteIntoField`; Programmer and IP fields take the text as it is, Statistics several numbers).
  Text that isn't a number is refused (`refuseKey`). Ctrl+C / Ctrl+V do the same when no text box is in use (the
  `copy`/`paste` events). Without the Clipboard API (http) Copy uses a hidden text box.
- **Sending a number to another mode** (send.js): under Copy and Paste the menu lists the modes of `SEND_TO` other than the one
  on screen, each with what the number becomes there (`sendRows`: with VAT 24% or without it, the pair and converted amount,
  Percent's kind). `clipTarget`'s `value()` gives the number (`sendValue`): plain numbers only, so no rows for complex results,
  errors, percentages, times or addresses; a mode is in it only if listed in `SEND_FROM`. Modes that can't take it are left out (over 15 digits for a
  field, a negative price). `sendTo` opens the mode and fills it: Units gets every decimal, fields up to ten; the next digit
  starts a new number. The menu stands under the number so it stays in view, in two columns when the screen is low, and a
  number that doesn't fit beside its mode's name goes under it (`.stacked`).
