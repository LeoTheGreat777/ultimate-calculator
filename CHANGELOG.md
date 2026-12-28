# Changelog

What changed in each version of Ultimate Calculator, newest first.

Versions are `MAJOR.MINOR.PATCH`: a new feature raises the middle number (0.5.0 → 0.6.0), a fix or small
tweak the last one (0.5.0 → 0.5.1). The first number stays 0 until the app is ready for everyone (1.0.0).
Each version lists what was **Added**, **Changed** and **Fixed**, written for the people using the app.

## 0.54.0 – 2026-12-28

### Changed
- **New menus for units and currencies:** the menus in Units, Currency, Transfer and Compare have the app's own look in every theme, on every phone and computer. On phones they open as a sheet from the bottom. Currencies show their sign (€, $, £) and code, units their symbol. On a computer, typing a name or a code jumps to it.
- **Own themes, any colour:** three sliders (colour, intensity, lightness) and the colour's code, the same on every device, in place of the device's own colour window.

## 0.53.0 – 2026-12-28

### Added
- **Keys light up as you type:** on a computer, pressing a key on the keyboard lights the same key on screen, in every mode.

## 0.52.1 – 2026-12-26

### Fixed
- A press in a window in the first moment after the app opens is no longer ignored.

## 0.52.0 – 2026-12-26

### Added
- **Floating windows on phones:** History, All modes, Tips, the working, functions and charts float over the page with round corners. Drag a long one up and it fills the screen, drag it down and it floats again, then closes.
- Pull a window's list down: at its top the same pull goes on and closes the window.

### Changed
- **Tabs:** the name of the mode travels inside the coloured pill, so it is never cut or dark on the bar while you switch or drag.
- Dragged against the end of the bar, the pill stays against it and shrinks only from its free side.

## 0.51.1 – 2026-12-26

### Changed
- **Tips**, the working, functions and charts open and close smoothly, with the same movement as History. All modes too on phones.

### Fixed
- On phones these sheets vanished at once instead of sliding down when closed.

## 0.51.0 – 2026-12-25

### Changed
- **Units and Currency:** two tiles, each with its unit's name and value, and the swap button between them. The categories are one tap away above them; All has every one.
- **How was this calculated?** is shorter: every step shows the calculation with the part to work out lit, and under it why and what it gives.
- **Tips** are a list: the key on the left, a title and a short text beside it.
- On phones the working, Tips, functions and charts come up from the bottom, so the calculation stays in view. Drag them down to close.

## 0.50.0 – 2026-12-25

### Added
- **All modes answers questions:** type "100 dollars in euros", "15% of 80", "5 miles in km", "100 with VAT", "200 GB at 100 Mbps" or a calculation in its search and the answer shows right there. Press it to open it in its mode.

## 0.49.0 – 2026-12-25

### Added
- **Hours:** when you start and finish a shift, less the break, past midnight too; or the hours of each day of the week added up. With € per hour it shows the pay as well.
- **Compare:** which of two or three products is cheaper by the kilo, litre or piece, and by how much. Each can have its own unit.

### Changed
- All modes: Compare and Hours start the third row, beside Dates and Graph.

## 0.48.0 – 2026-12-25

### Added
- VAT, discount, tip and Interest show what the result is made of with a bar under it, such as the net amount and the VAT,
  or the loan and the interest, where the screen has room.
- History: swipe an entry to the left to delete it on a touch screen.

### Changed
- New look for the keys: + − × ÷ are softly tinted, ⌫ AC C % ( ) ± are grey, and only = has the full colour, in every mode.
- The buttons at the top sit in one round bar, and the tabs are round too.
- The tools' fields are bigger tiles; a tap anywhere on one picks it, and the one you are typing in is tinted.
- History shows each calculation and its result on one line, and nothing shows through it.

### Fixed
- Very long numbers in the tools' narrow fields shrink enough to fit.

## 0.47.0 – 2026-12-25

### Added
- Send a number to another mode: press and hold it (or right-click it) and pick VAT, Currency, Percent, Units or the
  Calculator. Each one shows what the number becomes there, such as With VAT 24%: 1.550,00 €.
- Undo after AC: a button at the bottom left of the display brings back what was cleared, in every mode. Ctrl+Z on a computer.

## 0.46.2 – 2026-12-25

### Fixed
- The language button pressed twice quickly on a slow device goes back to the language you had.

## 0.46.1 – 2026-12-25

### Fixed
- Deleting a ( with the cursor also deletes the ) that closed it, for √( and sin( too. Before, (−36−65) could end up as
  −36−65), which gave an Error.
- = on a calculation with something missing inside its brackets, such as √() or (5+), waits for the rest instead of giving an Error.
- The brackets of a negative number edited with the cursor: turning −12 or −0,5 positive again always removes them, and a
  number already in brackets doesn't get a second pair.

## 0.46.0 – 2026-12-25

### Added
- Hold + to make a negative number, or a negative result, positive again. On a positive number + stays a plus.

### Changed
- EE makes one number, as on scientific calculators: 1 ÷ 2 EE 3 shows 1÷(2×10³) and gives 0,0005 (it gave 500).
- Two signs or operators never stand side by side: 7+(−ln(3)), 5×(−(2+3)).
- Graph: an operator takes the place of the one before it, x×(−3) has its brackets, and x² then 3 is x²×3.
- Units and Currency show the same long minus as the Calculator.

### Fixed
- With the cursor in the middle, a bracket no longer lands before an operator, 5×(+, or empty, (−5×().
- After deleting the first number of (5+15), = reads (+15) as 15. 5, then + is 5+.
- A power of a power reads right: 10^(2⁴), not 10²⁴.

## 0.45.7 – 2026-12-24

### Changed
- Holding − (±) is simpler. Held twice it takes the sign off again, and pressing − after it no longer piles up signs and
  brackets, (−(−. 5 × (hold −) 3 + 2 is now 5×(−3)+2, however you make the −3.
- ± also works on a bracket, a function or π: (5+3) becomes (−(5+3)). On a result, ± twice gives back the calculation as it was.
- % works on a result (50 becomes 50%) and on a number made negative.
- Units and Currency follow the same rules as the Calculator, and the other value follows every key (5+ shows 5).
- A key that can't do anything there gives a small shake.

### Fixed
- sin and cos of many negative angles in degrees had the wrong sign: sin(−200) is 0,342.
- 2^π, 1,05^0,0833333333 and other powers with a long exponent gave an error.
- A digit after x² was added to the power: 7² then 3 is 7²×3. After (5), a 6 is 5×6, not 56.
- = pressed again after 5 × 10⁻³ subtracted 3 each time.
- Memory keeps very small and very large numbers, and MR replaces the whole number the cursor is in.
- A number with two decimal commas can no longer be made by deleting the operator between two numbers.
- A pasted number keeps the minus typed before it; 10%, 2i and 2,43 × 10¹⁹ paste as they were copied.
- Units: AC with a temperature shows 32 °F for 0 °C, long results no longer spill 24 digits when you go on from them, very small
  results keep their digits, and holding C keeps the result in History.
- Keys no longer type behind an open Tips, History or working window, and 2nd, hyp or Deg no longer hide the working of a result.
- Graph: roots where a curve only touches the axis are found, and flat or equal functions no longer fill the graph with points.
  With two or three functions the rows no longer slip under the keys on small screens.
- Dates: AC clears the picked date, a holiday that falls on another one is counted once, and 31/01 to 01/03 is 1 month, 1 day.
- Interest works at 0%. Fuel and Energy round to the right cent (20,48 €, not 20,47 €).
- Equations: small roots next to very large numbers are right, and a system with no answer says so.
- Ctrl+V in a field takes "€ 1.234,50" or a number copied with a line break, Programmer reads 0B1F as hexadecimal, and Statistics takes ,5.
- Subnet, Dates, Numbers and Interest say why there is no answer instead of showing nothing.
- Making the window taller no longer cuts long results, and the keypad no longer moves while you type a long number.
- Short laptop windows: Scientific fits without scrolling. An iPad Pro 13" or a large Android tablet held sideways fills the screen to the bottom.
- Fuel's price table no longer overlaps with large amounts, and the History chart leaves room for the list on phones.

## 0.45.6 – 2026-12-19

### Fixed
- Graph on phones and tablets looks like the other modes: no frame around it, and the footer on one line.

## 0.45.5 – 2026-11-21

### Fixed
- Dragging the mode highlight past the first or last tab no longer cuts off its round corners or slides it off the bar.
  It stays on the tab and just gets a little smaller, then springs back when you let go.

## 0.45.4 – 2026-11-21

### Fixed
- On iPhone, tapping a mode sometimes left the highlight covering only its icon and first letter. It now always ends
  on the whole tab, and checks itself once the tabs stop moving.

## 0.45.3 – 2026-11-20

### Changed
- Dragging in the mode bar opens each mode as the highlight reaches it: the old name folds to its icon and the new one unfolds while your finger is still moving. Let go and the highlight springs onto the mode.

### Fixed
- After switching modes, the highlight sometimes covered only part of the mode's tab.

## 0.45.2 – 2026-11-16

### Changed
- Dragging in the mode bar: the highlight follows your finger or mouse exactly, even for a tiny move. Let go and it springs back to its mode, or, if it is nearer the next mode, opens that one.
- When you switch modes, the mode's name fades in as a whole word instead of appearing letter by letter from the left.

## 0.45.1 – 2026-11-16

### Changed
- Dragging in the mode bar now switches mode as you go: every mode your finger reaches opens at once with its full name, as fast as your finger moves, and letting go always leaves a whole mode. Before, the highlight could be left between two modes.

## 0.45.0 – 2026-11-16

### Added
- Drag the highlight in the mode bar, with a finger or the mouse, from the mode on screen to another one: it follows, and letting go opens that mode. A tap works as before.

## 0.44.3 – 2026-11-16

### Changed
- The History button is at the top, before the All modes button, so the bar of tabs has the whole row. It lights up while History is open.
- Switching modes on a phone is smoother: the names of the tabs fold and unfold as the highlight slides, instead of jumping, at the same speed as before.

## 0.44.2 – 2026-11-16

### Changed
- The f(x) button matches the bar of tabs: the key colour without a border, filled with the accent while scientific keys are on. The M and Working days buttons beside it look the same.

## 0.44.1 – 2026-11-14

### Changed
- The tabs at the top are now one bar: the modes sit in it side by side and a highlight slides to the one you pick.

## 0.44.0 – 2026-11-14

### Changed
- All modes (⊞) is now a launcher: every mode is a round icon like the keys, four a row, with the search above them.
  On phones it slides up from the bottom, and a press on its handle or a drag down closes it; on tablets and
  computers it opens as a small window under the button.
- The pins moved behind an Edit button: press it, then press the modes you want in the bar at the top
  (All | Default | None is there too), and Done.

## 0.43.0 – 2026-11-12

### Added
- Calculator: a tap on the calculation above a result brings it back down to edit, like the iPhone's calculator; = then
  works it out again. The same above an error's message (Can't divide by 0), to fix the calculation.

## 0.42.1 – 2026-11-12

### Fixed
- A long calculation no longer jumps to a bigger size for a moment at every tap (or key) before shrinking back.

## 0.42.0 – 2026-11-12

### Added
- Calculator and Graph: each bracket still open shows a faded ) at the end, like the iPhone's calculator, so it is
  clear it still needs closing (= closes it). Typing ) fills it in.

### Changed
- Calculator: a tap at the end of the calculation (or End / → on a keyboard) shows the cursor there for a moment,
  so the tap is seen to have worked, then it hides again. Any key hides it at once.

## 0.41.1 – 2026-11-12

### Changed
- Calculator: pressing = shows the result at once; the result no longer grows into place from the live result.

## 0.41.0 – 2026-11-11

### Added
- Calculator: the result shows while you type, without pressing =, in grey above the calculation (125 × 8 + 36 shows
  1.036 as you type it). Nothing is saved until =, which works as before; the result then grows into place. Not shown
  for a number alone or a calculation that can't be worked out (5 ÷ 0 shows its message on =).

## 0.40.1 – 2026-11-11

### Fixed
- The working no longer says "Brackets first" for a second pair of brackets, as in (165 + 25) × (−45 + 36): the
  second pair says "Next brackets" (in Greek «Επόμενη παρένθεση»).

## 0.40.0 – 2026-11-10

### Added
- Transfer mode (under ⊞, More; in Greek «Μεταφορά»): how long a download, an upload or a copy takes, e.g. 200 GB at
  1 Gbps: 26 min 40 s. Its switch also gives the size that gets through in a time, or the speed a transfer needs.
- Transfer: each number has its unit beside it; tap the unit to change it: GB or GiB (and kB to TB), Mbps, Gbps or MB/s,
  seconds to days. The result also shows the speed in bytes (1 Gbps = 125 MB/s). Overhead % takes off the part of the
  speed that carries no data. ? shows the working step by step.
- Transfer: pasting a number with its unit (200 GB, 1 Gbps, 90 min) picks the unit too.

### Fixed
- Tips: the keyboard list no longer shows − (change the sign) or the decimal point where no field on screen takes them
  (− in Fuel, Energy, Interest and Subnet; both in Numbers).

## 0.39.5 – 2026-11-10

### Changed
- Calculator: ± makes real brackets you can edit: 15 ± 6 gives (−15)×6, ⌫ takes them apart, and you can type a calculation inside them. ± again takes them off.
- Calculator: every minus sign has the same size (the display, results, History and the working).
- The working says "Brackets first" once, then "Inside the brackets" for the next steps in the same brackets.

### Fixed
- A − typed after an operator shows as 25−(− instead of 25--.
- No button keeps a highlighted ring after you press it with the mouse and then type on the keyboard.

## 0.39.4 – 2026-11-10

### Fixed
- Pressing = on a number alone (no calculation) no longer adds it to History.
- Pressing = again after a result with nothing to repeat (like 2 × (3 + 4) or 5 %) no longer saves it again.
- Holding Enter or = on a keyboard no longer fills History; it calculates once.

## 0.39.3 – 2026-11-10

### Changed
- Holding − on a keyboard changes the sign (±), like holding the − key on screen.

### Fixed
- A key pressed with the mouse no longer keeps a highlighted ring when you type on the keyboard afterwards.

## 0.39.2 – 2026-11-10

### Changed
- Calculator: the editing cursor hides once you go back to the end (a tap at the end, End or →), so it no longer stays on screen.

### Added
- Shift + − on a keyboard changes the sign (±), like F9.

## 0.39.1 – 2026-11-10

### Changed
- Computers: the footer is on one line in every mode, as on phones and tablets.

### Fixed
- The app's name no longer drops out of a one-line footer that still had room for it.

## 0.39.0 – 2026-11-08

### Changed
- Tablets held sideways (iPad and others) look like a phone held sideways: the result and tabs on the left, big round keys on the right.
- Tablets held upright: the footer is on one line, as on phones, so the keys are bigger.

## 0.38.3 – 2026-11-08

### Fixed
- The ⌫ key's icon sits in the middle of the key (it looked a little to the right).

## 0.38.2 – 2026-11-08

### Changed
- The ⌫ key is drawn by the app, so it looks the same on computers as on phones (Windows showed a different symbol).

## 0.38.1 – 2026-11-07

### Changed
- Computers: the keys are about the same size in every mode, and bigger and rounder when the window is tall enough; the calculator column narrows a little to keep them round.
- Computers: in Units and Currency the two values sit just above the keys, where the result is in Calculator; the unit or rate bar stays at the top.
- Computers: the title and the top buttons are over the calculator again.

## 0.38.0 – 2026-11-07

### Changed
- On computers the app now looks like it does on phones and tablets: no box around the calculator, and the keypad reaches the bottom of the window in every mode (bigger keys, extra room above the result).
- With History and "How was this calculated?" beside the calculator, all three are as tall as the calculator, without boxes, split by thin lines, and the title bar runs across all three.

## 0.37.0 – 2026-11-07

### Changed
- On phones and tablets the keypad now sits at the bottom of the screen in every mode, as in Calculator; any extra room goes above the result.
- The tools' keys (VAT, Percent, Programmer, Statistics and the others) grow as big as the Calculator's when there is room, with bigger digits.
- Dates: its list reaches the bottom of the screen.

## 0.36.3 – 2026-11-07

### Changed
- History slides smoother: opening it fully, shrinking it back and following your finger now only move it, without redrawing the list each frame, so phones with fast screens (120 Hz) can show every frame.

## 0.36.2 – 2026-11-07

### Fixed
- Android: the key tick is now the shortest the phone allows, so it should feel lighter and as one tap instead of two.

## 0.36.1 – 2026-11-07

### Changed
- The keys are always round. The Square option in the theme menu is gone.

## 0.36.0 – 2026-11-07

### Added
- Tablets (iPad and others): the app uses the whole screen like the iPad's calculator, with bigger keys at the bottom and a bigger result. Held sideways, Scientific's keys sit beside the number keys.

### Changed
- Round keys have no frame around them on tablets and on phones held sideways too, as on a phone held upright.
- Phones held sideways: a bigger result and bigger digits on the keys, closer to the upright look.

## 0.35.1 – 2026-11-07

### Fixed
- Tips in Greek fit a big screen without scrolling again.

## 0.35.0 – 2026-11-07

### Added
- Round keys: pick Square or Round under Keys at the bottom of the theme menu. On a phone held upright, round keys are circles like the iPhone's.
- Copy and Paste: press and hold a number (or right-click it on a computer) for a small menu. Paste takes a number copied from a web page or another app, written in any common way (1.234,56, 1,234.56, € 12). Ctrl+C and Ctrl+V work too.

### Changed
- On phones held upright the keys are bigger and fill the screen.
- The Copy result button is gone in every mode. Use the new menu, or tap a result to copy it.

## 0.34.1 – 2026-11-06

### Fixed
- Android: a key now gives one light tick as you touch it (no more double, strong buzz) and is pressed when you let go, also after holding it a while, like on the iPhone.

## 0.34.0 – 2026-11-06

### Added
- Calculator: tap the calculation to put a cursor there, then type, delete with ⌫ or add brackets at that place; = works out
  the whole calculation. On a keyboard ← → Home End move it.
- Forgot a bracket? ( ) after a calculation with none open (and ) in Scientific) puts it in brackets: 5 + 5 becomes (5 + 5).
  Also in Units.

### Fixed
- The C key no longer turns back into AC after an operator (5 + showed AC): it stays C while anything is typed. C clears the
  number being typed, a second C everything. Also in Units.

## 0.33.1 – 2026-11-06

### Changed
- History: more of the app shows through the sheet, like on the iPhone; the app above the sheet is no longer blurred and only
  slightly darker.

### Fixed
- A complex result carried into the next calculation is written like a typed one, without spaces: (5+5i)×1.

## 0.33.0 – 2026-11-06

### Added
- Scientific has its own ∠ key for polar form, next to i: (5 + 5i) × 1∠45 = 7,071068i, with the angle in Deg or Rad. Rand moved to 2nd on that key.

### Fixed
- Angles in degrees no longer leave a tiny leftover: sin 45° − cos 45° = 0, and (5 + 5i) × 1∠45 shows 7,071068i instead of 5 × 10⁻¹⁵ + 7,071068i.
- Scientific keys that need a number before them (x², xʸ, x!, ∠ …) now give a small shake when there is none, like other keys that can't be used.

## 0.32.2 – 2026-11-06

### Changed
- History sheet is see-through glass like the iPhone's: the app shows through it, blurred. Once the list is scrolled, the top
  bar and the group title under it get a little more colour, so what passes under them is only a soft blur.

## 0.32.1 – 2026-11-06

### Fixed
- History sheet follows the finger again, from anywhere on it, entries included (like the iPhone's): drag up from the list to
  open it fully, down from the top of the list to shrink or close it. A tap still brings an entry back; a long list scrolls.
- On letting go it moves to half open, fully open or closed with the finger's speed, and slows down softly.
- iPhone: the app no longer stays moved up under the status bar after swiping in History.

## 0.32.0 – 2026-11-06

### Added
- History is grouped like the iPhone's: Today, Yesterday, Previous 7 days, Previous 30 days, then each month (with its
  year for older years), in every mode and in the History panel on big screens.

### Changed
- History sheet: the list scrolls under a frosted, see-through top bar, and the title of the group on screen stays just under it.

## 0.31.1 – 2026-11-04

### Fixed
- Checked on about 25 popular phones (iPhone SE to Pro Max, iPhone Duo, Pixel 9a/9/Pro, Galaxy S and A, Fold, Flip), upright
  and sideways, in both languages, and fixed what didn't fit:
- Greek on an iPhone SE: the tools fit the screen again instead of scrolling (the footer stays on one line).
- Dates: the details list no longer runs off the bottom of the screen after picking a date; on small phones it scrolls in its own space.
- Numbers just 1–2 px too wide for their field or box (a GCD field, a subnet mask) are no longer cut at the last digit.
- On the narrowest phones (Galaxy Z Fold's outer screen) the title is no longer cut to "Ultimate Calcul…": the logo makes room.
- All modes: long mode names (Αριθμομηχανή) fit their tiles on 360px phones, and the All | Default | None switch is easier to tap.
- Statistics: the number chips are big enough to tap.
- The details line above a tool's result ends with "…" when it is longer than two lines.

## 0.31.0 – 2026-11-04

### Added
- More scientific keys, in a sixth column so the keypad is no taller: ( and ) as their own keys, log₂ (2nd: 2ˣ), Rand (a random
  number from 0 to 1) and ± where ( ) was. hyp now sits beside sin, cos and tan. The working explains log₂ too (log₂(8) = 3: 2³ = 8).

## 0.30.2 – 2026-11-04

### Fixed
- The scientific keys (sin, cos, MC… and the rest) now light up under the mouse like the other keys, and the f(x) and M chips on the display light up under the mouse and when pressed.

## 0.30.1 – 2026-11-04

### Fixed
- calc.kampaxis.com no longer opens an older saved copy of the app after a while away (when Cloudflare's human check
  comes up again); the check shows, and the newest version opens after it, without Ctrl+Shift+R.

## 0.30.0 – 2026-11-04

### Added
- "How was this calculated?" first says what each symbol is worth: e = 2,7182818285… (Euler’s number), π, φ, i = √(−1), and physical constants with their unit and name (c = 299.792.458 m/s · Speed of light).

### Fixed
- Very small results keep their power-of-ten form on the display and in the working (3,33715 × 10⁻¹⁰ instead of 0,0000000003).

## 0.29.6 – 2026-11-04

### Changed
- "How was this calculated?" now shows the same full number as the display, up to 10 decimals: e + 5 = 7,7182818285 (it was rounded to 7,718282). Units' working shows small factors in full too (1 in = 0,0000254 km).

## 0.29.5 – 2026-11-04

### Fixed
- Greek text checked across the app: unit names that were still in English are Greek (Βατώρα, Κιλοβατώρα, Κέλβιν, Χιλιοστό δευτ., Κουόρτ, Πίντα), Tip shows «Ανά άτομο», Fuel «Καύσιμο που χρειάζεται», Dates «Σάββατα, Κυριακές», and smoother wording in Tips and the working.
- Screen readers name the scientific keys in the app's language (sin is «Ημίτονο» in Greek, π «Πι»); the keys themselves keep their usual labels.
- English unit names use British spelling like the rest of the app (metre, litre); calorie and kilocalorie are written out.
- Tips: ⊞ is described where it is (at the top right), and nPr is with 2nd, not by holding it.

## 0.29.4 – 2026-11-04

### Fixed
- Scientific on phones with less height (like the Pixel 9a): a complex result such as 45 + 45i no longer overlaps the polar line under it.

## 0.29.3 – 2026-11-04

### Fixed
- Programmer: pressing ⌫ until the number is gone now empties all four fields (they used to fill back in with the number).

## 0.29.2 – 2026-11-02

### Fixed
- A new version now shows as soon as the app opens, without Ctrl+Shift+R: when a slow connection made it open the saved older copy, it checks for the newer one straight away and reloads once.

## 0.29.1 – 2026-10-27

### Fixed
- Percent's four kinds fit the switch in Greek on small phones: a name that doesn't fit is shortened («Μεταβ.», «Φιλοδ.»).

## 0.29.0 – 2026-10-27

### Added
- Percent has a new first kind, “% of”: type 12 and 540 to see that 12% of 540 is 64,8. Below it are 540 plus and minus 12%, and ? also shows what 540 is 12% of (4.500).

## 0.28.0 – 2026-10-27

### Added
- Energy: a Device | From kWh switch. From kWh takes the kWh you already know (from your bill or meter) and the price per kWh, and shows the cost.

## 0.27.0 – 2026-10-17

### Added
- All modes: an All | Default | None switch at the top pins every mode, the starting four, or none in one tap.

### Changed
- All modes: the mode you're in is marked with a soft fill instead of an outline that looked like keyboard focus.

## 0.26.7 – 2026-10-17

### Fixed
- The theme button (and All modes) stays blue under the mouse while its menu is open; it used to turn dark with
  the icon almost gone.
- The Equations tab's x= sits on the same line as its name on every device (it looked high on Windows): it is now
  written in the same font as the name instead of drawn.

## 0.26.6 – 2026-10-17

### Changed
- The All modes button (⊞) moved to the top, beside the language button, so a quick tap at the start of the tab row
  no longer opens it by mistake. On phones the app's name shrinks a little to fit beside it.
- The buttons at the top now show when they are pressed, and the theme and All modes buttons stay lit while their
  menu or window is open.

## 0.26.5 – 2026-10-17

### Fixed
- While History asks “Delete all?”, a press outside History (or Esc) only takes the question back; History stays open.

## 0.26.4 – 2026-10-17

### Fixed
- On phones the ? and chart buttons of the tools sat on top of the mode tabs (since 0.26.1); they are back beside
  the result.

## 0.26.3 – 2026-10-17

### Changed
- Calculator results show up to 10 decimals when the screen has room, like the iPhone's calculator: 1 ÷ 7 = 0,1428571429.
  On a narrow screen a long number keeps 6. Copying the result copies what you see.

## 0.26.2 – 2026-10-17

### Fixed
- On narrow phones, labels of fields and switches (like Greek “Αποταμίευση”, “Φιλοδώρημα”) get a little smaller
  instead of being cut off when the phone's font is wider.

## 0.26.1 – 2026-10-17

### Fixed
- Small buttons are easier to hit on phones: Tips, the ? and chart buttons, Graph's buttons and the unit names in Units
  and Currency react to a press around them too. They look the same.
- On small phones, Units and Currency showed their numbers very small since 0.25.1; they are a readable size again.

## 0.26.0 – 2026-10-17

### Added
- Programmer mode (under ⊞, More; in Greek «Δυαδικό»): a whole number in decimal, hexadecimal, binary and octal at once.
  Type in any of the four and the others follow; the keypad has A–F, and keys the base hasn't got are dimmed. Up to 64 bits.
  ? shows the conversion step by step (dividing by the base, or each digit times its place).

## 0.25.1 – 2026-10-17

### Fixed
- Small phones held upright (like an iPhone SE, or a 360×640 Android) no longer need scrolling in the tools, Units and
  Currency: the tools get tighter, their fields can share one row, and the bottom line fits on one row. On the smallest
  screens the details of Subnet and Statistics and the Equations form line move under ?.
- Kind switch labels (like Greek “Αποταμίευση”) and field labels are no longer cut off on narrow phones.

## 0.25.0 – 2026-10-17

### Added
- Statistics mode (under ⊞, More): type numbers one at a time and press Add (or Enter), or paste a whole column.
  It shows the average, median, standard deviation (s for a sample, σ for a whole population), smallest, largest and
  sum; ? shows the working, with the variance, range and mode too. Tap a number in the list to take it out.

## 0.24.7 – 2026-10-17

### Changed
- The app opens faster the first time: its scripts now arrive as one smaller file instead of about 25, and the
  self-hosted (Docker) version sends its files compressed, about a quarter of the size.

## 0.24.6 – 2026-10-17

### Changed
- History's Clear all asks in a smoother way: the button itself turns into a red “Delete all?”, and a second press
  deletes. Nothing moves any more (the long question used to push the list down). A press elsewhere, or 4 seconds, takes it back.

## 0.24.5 – 2026-10-17

### Fixed
- History's Clear all is dimmed when there is nothing to clear, and the chart button when there are fewer than 2
  calculations to draw (in the History sheet and the panel on big screens).

## 0.24.4 – 2026-10-17

### Changed
- On big screens, where History and the working are shown beside the app, the History, ? and chart buttons are gone:
  they only opened the same things again. History's chart and Clear all are now at the top of the History panel.
  Phones and smaller windows keep the buttons.

## 0.24.3 – 2026-10-17

### Changed
- The working panel on big screens and the ? dialog now have the same title, “How was this calculated?” (it said “How it was worked out” in the panel); Tips say “calculated” too.

### Fixed
- The Equations tab's x= icon sat higher than the text; it is now centred like the other tab icons.

## 0.24.2 – 2026-10-17

### Changed
- Complex numbers show in both forms at once, with nothing to press: the result as a + bi and under it the size and
  angle (98 + 25i, and 101,138519 ∠ 14,311041°). It already shows while you type: pressing i shows the polar form
  straight away, and a longer calculation shows its value as it stands (= 5 − i · 5,09902 ∠ −11,31°). The a+bi button
  is gone. The working under ? ends with how the size and angle are found.

### Fixed
- MC and MR sat a little lower than the other memory keys while memory was empty.

## 0.24.1 – 2026-10-17

### Changed
- The memory keys moved into Scientific (f(x)), as their own row of keys above sin, cos and tan (sideways, the first
  column), like on the iPhone. The basic calculator stays clean; the M chip and the Ctrl shortcuts work in both.
- Sideways, the scientific keys' labels now fit on small phones.

### Fixed
- iPhone: a long press or a quick double tap on a key no longer shows the magnifying glass, in any mode.
- ? no longer shows when there is nothing to work out, like a complex number typed on its own (25 − 25i).

## 0.24.0 – 2026-10-16

### Added
- Numbers: the GCD and LCM of two or three numbers, with their prime factors, and the prime factors of one number with
  its divisors and their sum (up to 15 digits: 999.999.794.345.459 = 3.162.277 × 316.227.767).
- Equations: ax² + bx + c = 0 with two real, one double or two complex roots (x² + 2x + 5 = 0 gives −1 ± 2i), the exact
  roots in the working (x = −1 ± √2), and a system of two equations with two unknowns. ± beside 0 for negative numbers.
- Both are under ⊞ (pin them to have them as tabs), with Tips and History like the other modes.

## 0.23.0 – 2026-10-16

### Added
- Complex numbers. The i key (and i on a keyboard) types the imaginary unit: (3 + 2i) × (1 − i) = 5 − i, exactly. With
  2nd it becomes ∠ for polar form: 2∠30 is size 2 at 30°. Every function works on them, √ and ln of negative numbers
  give their complex value (√−4 = 2i, e^(iπ) = −1), and a complex result goes on into the next calculation, into History
  and into memory.
- After a complex result, a+bi beside f(x) switches it to r∠θ (size and angle) and back.
- The working explains them: i² = −1 when multiplying, the conjugate when dividing, and the polar form.

### Changed
- φ moved from its key to ⋯ (with π and e), to make room for i.

## 0.22.0 – 2026-10-16

### Added
- Scientific has a new row: hyp (sinh, cosh, tanh and their inverses), nCr and nPr (combinations, permutations), mod
  (the remainder) and |x|, φ (the golden ratio), and ⋯.
- ⋯ opens every function and constant, with a search: cot, sec, csc and their inverses, the six hyperbolic functions and
  their inverses, and 41 physical constants (speed of light, Planck, Avogadro, Boltzmann, electron mass …, CODATA 2018).
- The working under ? explains them too: 5 C 2 = 5! ÷ (2! × 3!) = 10, 17 mod 5 = 2 (17 = 3 × 5 + 2).

## 0.21.0 – 2026-10-16

### Added
- Memory keys in the Calculator: MS keeps the number on screen, M+ and M− add it or take it away, MR brings it back,
  MC clears it. While something is in memory it shows beside f(x) (tap it to bring it back), and it stays there after
  you close the app. On a computer: Ctrl+M, Ctrl+P, Ctrl+Q, Ctrl+R and Ctrl+L, as in Windows' calculator.

## 0.20.0 – 2026-10-16

### Added
- On a computer screen with room beside the app, History sits on the left and the working on the right, both updating
  as you go: no need to open them. In VAT, Fuel, Energy and Interest the chart is under the working; in Graph, the key
  points.

### Changed
- Foldables: the inner screen of a foldable held sideways (iPhone Duo, Galaxy Fold, Pixel Fold) gets the sideways layout
  with big keys, so no tab needs scrolling. Half open like a book, the fold falls between the display and the keypad.

## 0.19.0 – 2026-10-16

### Changed
- ? explains calculations step by step, the way it's taught: brackets first, then powers, then × ÷, then + −. Each step
  says why ("Multiply first") and shows the calculation again, shorter, with the new number marked.
- Scientific calculations are explained too: sin(30°) = 0,5, 2³ = 2 × 2 × 2, √9 = 3 because 3 × 3 = 9, 5! written out.
- Rounded numbers in the working end in … (1 ÷ 3 = 0,333333…), so the next step doesn't look wrong.
- Subnet: ? shows the bits lined up, the network part and the host part in two colours, and fits on a phone without
  scrolling.
- Interest says what "i" is (the monthly rate); Dates says which weekend days and holidays were skipped.

### Added
- Units and Currency have a ? too: the factor or the rate used (through euros between two other currencies), and how
  temperatures are converted.

## 0.18.1 – 2026-10-16

### Changed
- On a computer screen, ? and Tips show everything without scrolling: Tips put the keyboard shortcuts beside the tips,
  and a long list goes into two columns.
- Holding AC clears everything as soon as it's held, like holding C or ⌫ (the VAT rate goes back to 24%). In Graph,
  holding AC clears every function.

## 0.18.0 – 2026-10-14

### Added
- Every mode has its own History: VAT shows past VAT results, Fuel past trips, Units and Currency past conversions,
  Graph past functions. A result is kept when you leave the mode, press AC or Esc, or copy it; tap one to bring its
  numbers back. The Calculator's History is as before.
- Shortcuts: long-press the app's icon on Android (or on a computer, once installed) to open Currency, VAT, Units or
  Fuel straight away.

### Changed
- The currency rates the app carries for when it can't go online are from 13 October.

## 0.17.2 – 2026-10-14

### Changed
- Esc clears everything in every mode, like the AC key (it already did in Calculator, Units and Graph).

## 0.17.1 – 2026-10-13

### Fixed
- All modes: with a mouse, the whole tile lights up under the pointer, pin included.
- All modes on a computer: long Greek names (Αριθμομηχανή, Ημερομηνίες) are no longer cut.

## 0.17.0 – 2026-10-13

### Added
- All modes: the new button next to History opens every mode, grouped, with a search ("tip", "loan", "καυσ"…).
  On a computer, Ctrl+K opens it.
- Pin the modes you use: the bar at the top shows only your pinned ones (Calculator, Units, Currency and VAT to
  start with), plus the one you're in. When they don't all fit, the others show as icons.

## 0.16.5 – 2026-10-13

### Fixed
- Phone held sideways, in Greek: Energy's "hours a day" label fits on small phones. (0.16.3 and 0.16.4 didn't go
  live because of this; they do now, with this version.)

## 0.16.4 – 2026-10-13

### Changed
- Behind the scenes: test versions can be tried at uc.kampaxis.com/preview/ before they reach the app (marked
  "Preview"). Nothing changes in the app itself.

## 0.16.3 – 2026-10-12

### Fixed
- Phone held sideways:
  - Dates: the details list no longer runs off the right edge, and the public holidays wrap instead of being cut.
  - Fuel and Energy put their fields in one row like the other tools; a label too long for its space gets a shorter one.
  - On small phones (iPhone SE size) every tab fits without scrolling, with keys as big as in the Calculator.

## 0.16.2 – 2026-10-11

### Changed
- The Tips link has a lightbulb instead of a ?.

### Fixed
- Screen readers: keys like + − × ÷ = % and the Graph keys are read by name in Greek and English, the language button
  says which language is on, chart bars are skipped, and "Up to 50%" is read out when a field's limit is reached.

## 0.16.1 – 2026-10-11

### Changed
- Number fields show thousands as you type: 10000 becomes 10.000. Pasted numbers work with dots either way.
- Fields have sensible limits: VAT and interest rates up to 50%, discount and tip up to 100%, up to 24 hours a day,
  100 years and 100 L/100 km. Going past one shakes the field and its label says how far it goes.
- Prices, rates, distances and years can't be made negative.

## 0.16.0 – 2026-10-11

### Changed
- The charts answer more useful questions:
  - Fuel: what the trip costs at a slightly different price or consumption, and the return trip.
  - VAT: the same amount at 24%, 13% and 6%.
  - Energy: cost and kWh per hour, day, month and year.
  - Interest: for a loan, the interest you pay each year and what's left to pay.

## 0.15.5 – 2026-10-11

### Changed
- Fuel no longer has the save and saved-entries buttons; anything saved there is cleared. The chart and ? stay.

## 0.15.4 – 2026-10-11

### Fixed
- The tab icons look the same on every device: on iPhone some (Units, Dates, Interest) were tiny and sat too low.
  Dates now has a calendar icon.
- Colours you were picking for your own theme are no longer lost when the app updates itself or the page reloads.

## 0.15.3 – 2026-10-11

### Added
- Holding C clears everything, like the iPhone's calculator: while you hold it, it turns into AC. (Holding ⌫ still
  does the same.)

### Changed
- A held key now grows smoothly instead of jumping to its bigger size.

## 0.15.2 – 2026-10-11

### Changed
- Holding a key makes it grow sooner, faster and a bit bigger; a quick tap still only lights it up.

## 0.15.1 – 2026-10-11

### Changed
- Keys feel the same on phones and computers, like the iPhone's calculator: they light up when pressed and grow a
  little if you hold them a moment. (Computers no longer shrink the key.)

### Fixed
- iPhone: the small haptic tick on key presses works again on iOS 26.5 and later.

## 0.15.0 – 2026-10-11

### Added
- Keys respond when you press them: they light up the moment you touch them and fade as you let go, on phones and
  computers. Phones also give a small tick (vibration on Android, the system's haptic tick on iPhones with iOS 18 or
  later).

### Fixed
- iPhone: pressing a key twice quickly no longer brings up the magnifier bubble.

## 0.14.8 – 2026-10-11

### Fixed
- Going from Dates to the Calculator left the Working days button on the display, behind f(x).

## 0.14.7 – 2026-10-11

### Changed
- Subnet, phone sideways: the details are two easy-to-read columns, and the keys are as big as in the other tabs.
- Tip has nothing filled in any more: type the bill and the tip %. With no number of people it's for one.
- f(x) is a quieter button in line with the History button, matching the ? on the other side; Dates' Working days
  sits in the same place.

### Fixed
- The bar under the tabs ran across the keys after turning the phone.

## 0.14.6 – 2026-10-11

### Changed
- Scientific: only f(x) sits on the display now; the Deg/Rad key on the keypad already shows and changes the unit.
- Currency says "offline" by itself as soon as there's no connection, without tapping the date, and updates the rates
  when the connection comes back.
- Phones held sideways: the app fills the screen to the bottom in every tab, and Subnet shows its details too
  (on very short screens they stay under ?).

### Fixed
- Subnet: a long mask like 255.255.255.192 was cut off with "…"; it now gets a smaller font.
- Turning the phone could leave a result too big for the space and cut off (192.168.1.0/2…); numbers now re-fit.
- Dates, sideways: the right half was empty before both dates were picked; it now says "Pick two dates."

## 0.14.5 – 2026-10-11

### Fixed
- iPhone, app on the home screen: the title looked blurred, because iOS blurs a strip under the status bar. The app
  now starts just below it.
- The theme button's sun and moon look the same on every device; on iPhone the sun was a yellow emoji and the moon
  in a different style. The arrows on the Units and Interest tabs can't turn into emoji either.

## 0.14.4 – 2026-10-11

### Changed
- **New app icon:** a screen with a graph over the + − = keys, no letters. The small logo next to the title takes
  your theme's colours, your own themes too.
- The browser tab icon is bolder and follows your browser: dark in light mode, light in dark mode.
- On Android phones that colour their icons to match the wallpaper, the app's icon now joins in.
- If you added the app to your home screen before, remove it and add it again to get the new icon there.

## 0.14.3 – 2026-10-11

### Fixed
- The theme menu closed when you pressed its Match device switch, or picked the theme for the other half of the day.
  It now stays open until you tap outside it. The same check is now used for the Dates calendar and History's
  "Delete all?", so they can't close by mistake either.

## 0.14.2 – 2026-10-11

### Changed
- Fewer ready-made themes: Light, Paper, Dark and Black. Rose, Sky, Ocean, Violet, Ember and Forest are gone, since
  your own theme can make any of them. If you used one, it becomes your own theme with the same colours, so nothing
  changes on your screen; you can tweak it with ✎.
- The theme menu is shorter and fits on phones without scrolling.

## 0.14.1 – 2026-10-11

### Changed
- Your own theme: the panel has no Save or Cancel any more. Every change shows at once and is kept; close the panel
  with ×, Esc or a tap anywhere outside it.
- New **Recent** row in the panel with the colour pairs you used last (and the look you started from), to go back
  to one with a tap.
- "Custom…" has a new palette icon; in Greek it reads "Προσαρμοσμένο", and the accent is "Χρώμα έμφασης".
- With a keyboard, ← and → move through a row of colours.

### Fixed
- Picking your own colour closed the colour picker straight away; now you can drag in it and watch the app recolour.

## 0.14.0 – 2026-10-11

### Added
- **Your own themes:** "Custom…" at the end of the light and the dark themes. Pick a background and an accent colour
  (from the swatches or any colour you like) and the whole app recolours as you pick; the app works out the rest and
  keeps everything easy to read. Save it, or change it later with the ✎ next to it.

### Changed
- **Match device** is now a switch at the top of the theme menu. With it on, you choose one light and one dark theme
  (your own ones too) and the app follows your device between them, instead of always Light and Dark. With it off,
  you pick a single theme as before.

## 0.13.1 – 2026-10-11

### Changed
- The currency rates now update in the background whenever the app opens or comes back to the screen while online,
  on any tab (at most once an hour), so the rates kept for offline use are always from your last time in the app.

## 0.13.0 – 2026-10-11

### Added
- **Currency** tab, next to Units: euro, dollar, pound, franc and about 30 more, with the European Central Bank's
  official daily rates. It works like Units: two values, the ⇄ swap, and calculations inside a value. The rate and
  its date show at the top (tap to update). Without internet it uses the last rates it downloaded. Going from the
  Calculator to Currency brings the number along.

### Changed
- Subnet has a new icon (three linked computers). Alt+3 now opens Currency, so Alt+1–9 reaches up to Fuel.

## 0.12.1 – 2026-10-11

### Changed
- Subnet: the dots in an address or mask appear by themselves after three digits, or when the next digit can't fit
  (19216811 becomes 192.168.1.1), instead of the key being refused. Typing the dots yourself still works.

### Fixed
- Greek: "Milliliter" in Units is now "Χιλιοστόλιτρο", and Subnet's first and last host read "Πρώτη IP" / "Τελευταία IP".
- English: a Graph function that can't be read had an empty tooltip.

## 0.12.0 – 2026-10-11

### Added
- **Subnet** tab (IPv4), with two kinds:
  - **Subnet:** an IP address with a prefix (24) or a mask (255.255.255.0) gives the network, the broadcast, the first
    and last host, the mask, the wildcard and the number of hosts, and says whether the address is private or public.
    ? shows the working in binary.
  - **Hosts:** how many hosts you need gives the smallest subnet that fits them, with its mask.
  The keypad's . key types the dots; on a keyboard, / after the address goes to the prefix, and pasting 10.0.0.5/16
  fills both fields.

## 0.11.3 – 2026-10-11

### Changed
- On a computer the bar under the tabs is hidden again until the mouse is over the tabs or the bar's own strip; it
  fades out a moment after the mouse leaves.

## 0.11.2 – 2026-10-11

### Changed
- The bar under the tabs now spans the whole tab strip and is thicker. On a computer it always shows, easy to grab, and
  the tabs themselves can also be dragged sideways with the mouse.
- On phones the tabs bounce past their ends again; while they do, the bar shrinks against that end instead of moving
  out of the card, and grows back when you let go.

## 0.11.1 – 2026-10-10

### Changed
- The bar under the tabs can be grabbed: drag it with the mouse or a finger, or press it to jump there. It gets thicker
  under the mouse, and pulled past an end it shrinks instead of sliding off; the tabs no longer bounce past their ends.
- On computers, Dates opens the app's own calendar instead of the browser's: months with the public holidays dotted
  and today ringed, a tap on the title for months and years, a Today button, the mouse wheel and the keyboard.
  Phones keep their own date picker.

## 0.11.0 – 2026-10-10

### Changed
- **Dates** redesigned. Dates are picked with your device's own calendar (the scroll wheels on iPhone, a calendar
  on Android and on computers) instead of being typed, and the start is today.
  - **Between:** the days between two dates, with a list of the details where the keypad was: weeks, months,
    working days, weekend days and the public holidays inside.
  - **Add days:** the date so many days later; the ± key goes back.
  - A **Working days** switch on the display counts only Monday to Friday without public holidays, in both:
    "10 working days from Friday" skips the weekend and 28 October.
- Age was removed from Dates.

## 0.10.0 – 2026-10-10

### Added
- Interest: a new **Payoff time** kind. Enter a loan, its interest rate and the monthly payment you can afford to see
  how long you'll pay (10.000 € at 4% with 300 € a month: 3 years) and the total interest. If the payment doesn't
  even cover the interest, it says so.
- When the tabs don't all fit, a slim bar under them shows there are more: it appears while they move and for a
  moment when the app opens. With a mouse, ‹ › buttons appear at the edges.

### Changed
- Interest's kinds are now Payment, Payoff time and Savings.

## 0.9.0 – 2026-10-10

### Added
- **Dates** tab, with three kinds on a switch. Dates are typed as digits (25122026 → 25/12/2026), and a field
  showing "Today" can stay empty.
  - **Between:** the days between two dates and how many are working days: Monday to Friday, without Greek
    public holidays, including Clean Monday, Good Friday, Easter Monday and Whit Monday each year.
  - **Add days:** the date so many days later, or earlier with −, and its weekday.
  - **Age:** years since a birth date and the days to the next birthday.
- Alt+1–9 switches tabs on a keyboard.

### Changed
- The , key is dimmed when the field can't take a decimal (People, dates, days).

## 0.8.0 – 2026-10-10

### Added
- **Interest** tab, with two kinds on a switch:
  - **Loan:** the monthly payment for an amount, yearly interest rate and years, and the total interest. Its chart
    shows how much of what you pay back is interest.
  - **Savings:** what a starting amount and a monthly deposit grow to, and how much of it is interest. Its chart
    shows the total growing over the years against what you put in.
- Alt+1–8 switches tabs on a keyboard.

### Fixed
- In the VAT and Interest charts, a large total in the middle of the ring no longer runs over its edges.

## 0.7.4 – 2026-10-10

### Fixed
- An app left open in the background (on a phone, or a browser tab) now updates to the new version when you come
  back to it, instead of only after closing it completely.

## 0.7.3 – 2026-10-10

### Changed
- Graph also starts over when you leave it, with its example function, and doesn't keep functions after closing the app.

## 0.7.2 – 2026-10-10

### Changed
- Changing tab now starts the tab you leave over, so switching is a quick way to clear: the numbers and results
  are gone when you come back (your calculations stay in History). Going from the Calculator to Units still takes
  the number along. The same for Percent's Discount / Change / Tip.
- Typed values are no longer kept after closing the app. Your choices are (units picked, VAT add/remove,
  Percent's kind), and so are Graph's functions and the fuel log.

## 0.7.1 – 2026-10-10

### Fixed
- In the VAT, Percent, Fuel and Energy fields on a computer, Backspace now deletes the selected text, or the digit
  before the cursor, instead of always the last digit. A comma typed over a selection replaces it, and − changes
  the sign instead of landing in the middle of the number.

## 0.7.0 – 2026-10-10

### Added
- **Percent** tab, with three kinds on a switch:
  - **Discount:** the price after a discount, and how much you save.
  - **Change:** how much a value went up or down, in percent (80 → 100 is +25%).
  - **Tip:** the tip on a bill and, for more than one person, what each pays. It starts at 10% for one person;
    shares are rounded up to the cent so the bill is covered.

### Changed
- The VAT tab's icon is now €, since % is the new Percent tab. Alt+1–7 switches tabs on a keyboard.

### Fixed
- Typing a second decimal comma into a VAT, Fuel or Energy field on a keyboard no longer gives a wrong number.

## 0.6.0 – 2026-10-10

### Added
- The app works without internet: once opened, it keeps a copy on the device, so it still opens in airplane mode
  or with no signal. When online it always loads the latest version, as before, and replaces the saved copy.

## 0.5.1 – 2026-10-10

### Changed
- A number can have up to 15 digits, and a calculation up to 150 characters, in every mode. A key that can't add
  more gives a small shake instead of doing nothing silently.
- Very large and very small numbers show with a proper power of ten, 1,234567 × 10²⁹, in results, Units, the tools and
  graph labels. Results show up to 16 digits in full.
- When a calculation can't be done, the reason shows (Can't divide by 0, Too large, Too small, Error) with the
  calculation above it. It stays until the next key, so you can fix it with ⌫ or start over with AC.
- Results above 10¹⁰⁰⁰⁰ say "Too large", as on Windows' calculator. 3248! is the largest factorial.

### Fixed
- Long calculations no longer disappear off the edge: the text gets smaller, then the end you're typing stays in view
  and the start fades out (swipe to see it). The same for the calculation above a result, Units values and tool fields.
- 10^−99999 showed "× 10^0", and very small values in Units showed "0,".
- e^1000 and similar large powers made the app pause for about 2 seconds; they're now instant.
- "Error" disappeared after a moment and took the last number typed with it.
- Huge amounts in VAT, Fuel and Energy showed "∞ €" or 40-digit figures.
- Units: 1 ÷ 0 kept showing the previous conversion.
- Graph: axis labels overlapped when zoomed far out, and labels hid behind the buttons; far from 0 curves turned
  into steps. Pan and zoom now stop where the graph is still accurate.
- History and the explanation wrap long calculations instead of cutting them off.
- x², xʸ and x! now apply to the whole value: −3 then x² gave −9 instead of 9, and x² three times on 9 gave 9¹⁶
  instead of 9⁸.

## 0.5.0 – 2026-10-10

### Added
- Scientific calculator: tap **f(x)** on the calculator's display. sin, cos, tan and their inverses, ln, log,
  powers, roots, 1/x, x!, π, e and EE, in degrees or radians. Answers stay exact wherever they are exact
  (2¹⁰, √(9/4), sin 30°), so sin 180° is exactly 0. Functions apply to the number just typed: 30 then sin gives sin(30).
- Themes: a menu on the theme button with Match device, Light, Paper, Rose, Sky, Dark, Black (true black for
  OLED screens), Ocean, Violet, Ember and Forest. Graphs and charts take the theme's colours.
- Phones held sideways get their own layout, with the keypad beside the display; the app now rotates on Android too.
- One-tap mode tabs (Calculator, Units, Graph, VAT, Fuel, Energy); Alt+1–6 on a keyboard.
- Tips & shortcuts for every mode, from the footer or the ? key.
- Install button, with a short Add to Home Screen guide on iPhone.
- New logo: "UC" on a calculator display.
- Hold ⌫ to clear everything; hold − (or F9) to change the sign.
- Delete clears the number being typed and Esc clears everything, in the Calculator and in Units.
- On big desktop screens (such as 4K) the whole app is shown larger.

### Changed
- New users start in English with the dark theme.
- Changing language or theme happens in place, without reloading; the theme spreads out in a circle from its button.
- Going from the Calculator to Units brings the number along.
- Brackets that change nothing are removed (((5)) → 5), and a number typed after ")" is multiplied.
- C clears only the number being typed; when there is none, the key shows AC and clears everything.
- A number made negative with ± shows in brackets: (−5).
- The Greek credits use the Greek names.
- On desktop Chrome and Edge the unit menus look like the rest of the app.
- The app's address is now https://uc.kampaxis.com.

### Fixed
- Screens of every common size (phones, iPad, laptops, 4K) fit without anything being cut off.
- History: the mouse wheel scrolls the right way and works from anywhere on the screen.
- Graph: typing with the Greek keyboard layout, or with a ^ key that waits for the next letter.
- The step-by-step explanation now explains calculations with negative numbers.
- Several cases where brackets or C could split a negative number from its minus sign.

## 0.4 – 7 to 9 October 2026

- Graph mode: up to three functions, with roots, minima, maxima and intersections marked; pan, zoom, and save as an image.
- Charts in the VAT, Fuel and Energy tools, and a chart of the History.
- Fuel: save calculations and see the averages.
- On phones the app's own keypad replaces the phone's keyboard.
- VAT add/remove became a sliding switch.
- Results are rounded instead of cut off, and continuing after a result keeps its exact value.
- A smart ( ) key; − after × ÷ ( starts a negative number.
- Fixes to security, input handling, units and the display.

## Before 0.4 – up to 6 October 2026

The first versions: the calculator with exact maths, the unit converter, the VAT, Fuel and Energy tools,
History, Greek and English, and dark and light themes. Not listed in detail.
