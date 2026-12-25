// Tips & shortcuts: one sheet per mode, opened from the footer (or ? on a keyboard).
// Tips: one sheet for the current mode, opened from the footer (or ? on a keyboard); keyboard shortcuts are a section in it.
// A tip is [key, title el, title en, text el, text en]; its key (or a number, a unit) is drawn round on the left, @name is a
// drawing (HELP_DRAWN). Keyboard rows are [[keys], Greek, English]. The keyboard part shows only on devices with a keyboard and mouse.
// How an entry goes, on the same kind of device as the × or the swipe (.history-delete in styles.css, setupHistorySwipe)
const HIST_DELETE=matchMedia('(hover:hover) and (pointer:fine)').matches?[', ή το × για διαγραφή.',', or × to delete it.']:[', ή σύρε αριστερά για διαγραφή.',', or swipe it left to delete it.'];
const HELP={
 calc:{tips:[
  ['−','Κράτα το −','Hold −','Αλλάζει το πρόσημο (±). Κράτα το + για να ξαναγίνει θετικό.','Changes the sign (±). Hold + to make it positive again.'],
  ['( )','Παρενθέσεις','Brackets','Ανοίγει ή κλείνει μόνο του. Μετά από μια πράξη τη βάζει όλη μέσα: 5 + 5 γίνεται (5 + 5).','Opens or closes on its own. After a calculation it puts all of it inside: 5 + 5 becomes (5 + 5).'],
  ['12','Κράτα έναν αριθμό','Hold a number','Αντιγραφή, επικόλληση ή αποστολή σε άλλη λειτουργία.','Copy it, paste one or send it to another mode (right-click on a computer).'],
  ['5+|','Πάτα πάνω στην πράξη','Tap the calculation','Μπαίνει δρομέας και αλλάζεις ό,τι θέλεις. Το = υπολογίζει όλη την πράξη.','The cursor goes there and you change what you like. = works out all of it.'],
  ['%','Ποσοστό','Percent','50 + 10% = 55, από τον προηγούμενο αριθμό. 50 × 10% = 5.','50 + 10% = 55, taken from the number before. 50 × 10% = 5.'],
  ['=','Πάτα ξανά =','Press = again','Επαναλαμβάνει την τελευταία πράξη: 2 + 3 = = δίνει 8.','Repeats the last operation: 2 + 3 = = gives 8.'],
  ['×−','Αρνητικός μέσα σε πράξη','A negative number inside','Πάτα − μετά από × ή ÷: 2 × − 3 = −6.','Press − right after × or ÷: 2 × − 3 = −6.'],
  ['?','Πώς υπολογίστηκε','How it was calculated','Δείχνει την πράξη βήμα βήμα.','Shows the calculation step by step.'],
  ['C','C και AC','C and AC','Το C σβήνει τον αριθμό που γράφεις. Ξανά, ή κρατημένο (και το ⌫), τα σβήνει όλα.','C clears the number you are typing. Again, or held (⌫ too), it clears everything.'],
  ['@undo','Αναίρεση','Undo','Κάτω αριστερά, μετά το AC: φέρνει πίσω ό,τι έσβησε.','At the bottom left after AC: brings back what was cleared.'],
  ['@modes','Όλες οι λειτουργίες','All modes','Η αναζήτηση απαντά κιόλας: 100 δολάρια σε ευρώ. Οι «Αλλαγές» ορίζουν τη γραμμή επάνω.','Its search answers too: 100 dollars in euros. Edit picks the modes in the bar at the top.'],
  ['@history','Ιστορικό','History','Πάτα μια πράξη για να την ξαναφέρεις'+HIST_DELETE[0],'Tap a calculation to bring it back'+HIST_DELETE[1]],
  ['f(x)','Επιστημονικά πλήκτρα','Scientific keys','sin, cos, tan, λογάριθμοι, δυνάμεις, ρίζες, π, e. Το 2nd δίνει τις αντίστροφες, το Deg/Rad μοίρες ή ακτίνια.','sin, cos, tan, logarithms, powers, roots, π, e. 2nd gives the inverse ones, Deg/Rad degrees or radians.'],
  ['sin','Συνάρτηση μετά τον αριθμό','A function after the number','30 και μετά sin δίνει sin(30). Χωρίς αριθμό ανοίγει παρένθεση.','30 then sin gives sin(30). With no number it opens a bracket.'],
  ['⋯','Όλες οι συναρτήσεις','Every function','cot, |x|, nCr … και φυσικές σταθερές, όπως η ταχύτητα του φωτός, με αναζήτηση.','cot, |x|, nCr … and physical constants like the speed of light, with a search.'],
  ['mod','Λιγότερο γνωστά πλήκτρα','Less common keys','hyp: sinh, cosh, tanh. nCr: συνδυασμοί. mod: υπόλοιπο (17 mod 5 = 2). Rand: τυχαίος από 0 ως 1. φ: χρυσή τομή.','hyp: sinh, cosh, tanh. nCr: combinations. mod: remainder (17 mod 5 = 2). Rand: random, 0 to 1. φ: golden ratio.'],
  ['i','Μιγαδικοί αριθμοί','Complex numbers','3 + 2i, √−4 = 2i. Το ∠ γράφει πολική μορφή: 2∠30 είναι μέτρο 2 σε γωνία 30°.','3 + 2i, √−4 = 2i. ∠ enters polar form: 2∠30 is size 2 at 30°.'],
  ['MR','Μνήμη','Memory','MS κρατά τον αριθμό, M+ και M− προσθέτουν ή αφαιρούν, MR τον φέρνει πίσω, MC τη σβήνει.','MS keeps the number, M+ and M− add or take away, MR brings it back, MC clears it.'],
  ['10²⁰','Μεγάλοι αριθμοί','Large numbers','Γράφεις ως 15 ψηφία. Πιο μεγάλα αποτελέσματα φαίνονται ως 1,23 × 10²⁰.','You can type 15 digits. Larger results show as 1,23 × 10²⁰.'],
  ['÷0','Όταν δεν γίνεται','When it can’t be done','Φαίνεται ο λόγος και η πράξη μένει: διόρθωσέ την με ⌫.','The reason shows and the calculation stays: fix it with ⌫.']],
  keys:[[['Ctrl','K'],'Όλες οι λειτουργίες','All modes'],[['Ctrl','C','V','Z'],'Αντιγραφή, επικόλληση, αναίρεση','Copy, paste, undo'],[['0–9'],'Αριθμοί','Numbers'],[['+','−','×','÷'],'Πράξεις (και * /)','Operators (also * /)'],[['Ctrl','M','P','Q','R','L'],'Μνήμη: MS, M+, M−, MR, MC','Memory: MS, M+, M−, MR, MC'],[['i'],'Φανταστική μονάδα','Imaginary unit'],[[',','.'],'Υποδιαστολή','Decimal point'],[['(',')'],'Παρενθέσεις','Parentheses'],[['←\uFE0E','→\uFE0E'],'Μετακινεί τον δρομέα (και Home, End)','Move the cursor (also Home, End)'],[['%'],'Ποσοστό','Percent'],[['^'],'Δύναμη','Power'],[['!'],'Παραγοντικό','Factorial'],[['F9'],'Αλλαγή προσήμου ± (και Shift + −)','Change sign ± (also Shift + −)'],[['Enter','='],'Αποτέλεσμα','Result'],[['Backspace'],'Σβήνει την επιλογή ή το ψηφίο πριν από τον δρομέα','Delete the selection, or the digit before the cursor'],[['−'],'Κρατημένο: αλλαγή προσήμου (±)','Held: change sign (±)'],[['Delete'],'Σβήνει τον αριθμό που γράφεις (C)','Clear the number you are typing (C)'],[['Esc'],'Καθαρίζει την πράξη (AC)','Clear the calculation (AC)'],[['Alt','1–9'],'Αλλαγή λειτουργίας','Switch mode'],[['?'],'Αυτές οι συμβουλές','These tips']]},
 currency:{tips:[
  ['12','Πάτα μια τιμή','Tap a value','Γράφεις εκεί και η άλλη μετατρέπεται αμέσως. Κάνει και πράξεις: 120 + 35.','Type there and the other converts right away. It calculates too: 120 + 35.'],
  ['EUR','Πάτα το όνομα','Tap the name','Διαλέγεις άλλο νόμισμα.','Picks another currency.'],
  ['@swap','Εναλλαγή','Swap','Αλλάζει θέση στα δύο νομίσματα.','The two currencies change places.'],
  ['€','Ισοτιμίες','Rates','Της Ευρωπαϊκής Κεντρικής Τράπεζας, κάθε εργάσιμη γύρω στις 17:00. Πάτα τη γραμμή επάνω για ενημέρωση.','The European Central Bank’s, every working day around 17:00 Greek time. Tap the line at the top to update.'],
  ['%','Τράπεζες','Banks','Οι τράπεζες και τα ανταλλακτήρια χρεώνουν συνήθως λίγο παραπάνω.','Banks and exchange offices usually charge a little more.'],
  ['@off','Χωρίς σύνδεση','Offline','Χρησιμοποιούνται οι τελευταίες ισοτιμίες που κατέβηκαν.','The last rates downloaded are used.']]},
 units:{tips:[
  ['12','Πάτα μια τιμή','Tap a value','Γράφεις εκεί και η άλλη μετατρέπεται αμέσως. Κάνει και πράξεις: (12 + 8) × 2.','Type there and the other converts right away. It calculates too: (12 + 8) × 2.'],
  ['km','Πάτα το όνομα','Tap the name','Διαλέγεις άλλη μονάδα.','Picks another unit.'],
  ['@swap','Εναλλαγή','Swap','Αλλάζει θέση στις δύο μονάδες.','The two units change places.'],
  ['m²','Κατηγορίες','Categories','Επάνω από τις τιμές· το «Όλες» τις έχει όλες. Ο αριθμός μένει. Το Εμβαδόν έχει και στρέμματα.','Above the values; All has every one. The number stays. Area includes the Greek stremma.'],
  ['−','Κράτα το −','Hold −','Αλλάζει το πρόσημο (±). Κράτα το + για να ξαναγίνει θετικός.','Changes the sign (±). Hold + to make it positive again.'],
  ['C','C και AC','C and AC','Το C σβήνει τον αριθμό που γράφεις. Ξανά, ή κρατημένο (και το ⌫), σβήνει και τις δύο τιμές.','C clears the number you are typing. Again, or held (⌫ too), it clears both values.'],
  ['@calc','Από την Αριθμομηχανή','From the Calculator','Ο αριθμός που φαίνεται έρχεται εδώ μαζί σου.','The number on screen comes along with you.']],
  keys:[[['0–9'],'Αριθμοί','Numbers'],[['+','−','×','÷'],'Πράξη μέσα στην τιμή','Math inside the value'],[['(',')'],'Παρενθέσεις','Parentheses'],[[',','.'],'Υποδιαστολή','Decimal point'],[['%'],'Ποσοστό','Percent'],[['F9'],'Αλλαγή προσήμου ± (και Shift + −)','Change sign ± (also Shift + −)'],[['Enter','='],'Ολοκλήρωση','Finish'],[['Backspace'],'Σβήνει την επιλογή ή το ψηφίο πριν από τον δρομέα','Delete the selection, or the digit before the cursor'],[['−'],'Κρατημένο: αλλαγή προσήμου (±)','Held: change sign (±)'],[['Delete'],'Σβήνει τον αριθμό που γράφεις (C)','Clear the number you are typing (C)'],[['Esc'],'Καθαρίζει τις τιμές (AC)','Clear both values (AC)'],[['Ctrl','Z'],'Αναίρεση μετά το AC','Undo after AC'],[['Alt','1–9'],'Αλλαγή λειτουργίας','Switch mode'],[['?'],'Αυτές οι συμβουλές','These tips']]},
 graph:{tips:[
  ['+','Έως τρεις συναρτήσεις','Up to three functions','Το + δίπλα στη συνάρτηση προσθέτει νέα.','The + next to a function adds a new one.'],
  ['@move','Μετακίνηση και ζουμ','Move and zoom','Σύρε το γράφημα. Ζουμ με δύο δάχτυλα, τη ροδέλα του ποντικιού ή τα − +.','Drag the graph. Zoom with two fingers, the mouse wheel or − +.'],
  ['●','Οι κουκκίδες','The dots','Ρίζες, ελάχιστα, μέγιστα και τομές. Πάτα μία για τις τιμές της ή το ? για λίστα.','Roots, minima, maxima and intersections. Tap one for its values, or ? for a list.'],
  ['⤢','Κουμπιά στο γράφημα','Buttons on the graph','Το ⤢ προσαρμόζει το ύψος, το ⌂ γυρίζει στην αρχή, το ⤓ το αποθηκεύει ως εικόνα.','⤢ fits the height, ⌂ goes back to the start, ⤓ saves it as an image.'],
  ['2x','Πώς διαβάζεται','How it is read','Το 2x είναι 2 × x και το sin x είναι sin(x). Οι γωνίες είναι σε ακτίνια.','2x is 2 × x and sin x is sin(x). Angles are in radians.'],
  ['AC','AC','AC','Σβήνει τη συνάρτηση που γράφεις. Κρατημένο, τις σβήνει όλες.','Clears the function you are typing. Held, it clears them all.']],
  keys:[[['x'],'Η μεταβλητή x','The variable x'],[['^'],'Δύναμη, π.χ. x^3','Power, e.g. x^3'],[['sin','sqrt','ln'],'Συναρτήσεις: γράψε το όνομα','Functions: type the name'],[['Enter'],'Επόμενη συνάρτηση','Next function'],[['↑','↓'],'Αλλαγή συνάρτησης','Switch function'],[['←','→'],'Μετακίνηση γραφήματος','Move the graph'],[['Backspace'],'Σβήνει την επιλογή ή το ψηφίο πριν από τον δρομέα','Delete the selection, or the digit before the cursor'],[['−'],'Αλλάζει το πρόσημο','Change the sign'],[['Esc'],'Καθαρίζει τη συνάρτηση','Clear the function'],[['Ctrl','Z'],'Αναίρεση μετά το AC','Undo after AC'],[['Alt','1–9'],'Αλλαγή λειτουργίας','Switch mode'],[['?'],'Αυτές οι συμβουλές','These tips']]},
 vat:{tips:[
  ['+','Πρόσθεσε ΦΠΑ','Add VAT','Από την καθαρή τιμή βρίσκεις την τελική.','From the net price you get the final one.'],
  ['−','Αφαίρεσε ΦΠΑ','Remove VAT','Από την τελική τιμή βρίσκεις την καθαρή και τον ΦΠΑ που είχε.','From the final price you get the net one and the VAT in it.'],
  ['24%','Συντελεστής','Rate','Ξεκινά στο 24%. Άλλαξέ τον αν χρειάζεσαι άλλον.','Starts at 24%. Change it if you need another one.'],
  ['@bars','Σύγκριση συντελεστών','Compare rates','Το ίδιο ποσό με 24%, 13% και 6%.','The same amount at 24%, 13% and 6%.'],
  ['0,01','Στρογγυλοποίηση','Rounding','Ο ΦΠΑ στρογγυλεύεται σε λεπτά, όπως στα τιμολόγια.','VAT is rounded to cents, as on invoices.'],
  ['?','Πώς υπολογίστηκε','How it was calculated','Δείχνει τον υπολογισμό βήμα βήμα.','Shows the calculation step by step.']]},
 pct:{tips:[
  ['%','% του','% of','Το 12% του 540 είναι 64,8. Από κάτω, το 540 συν και μείον 12%.','12% of 540 is 64,8. Below it, 540 plus and minus 12%.'],
  ['−%','Έκπτωση','Discount','Η τελική τιμή και πόσα γλιτώνεις.','The final price and how much you save.'],
  ['±%','Μεταβολή','Change','Από την παλιά τιμή στη νέα: από 80 σε 100 είναι +25%.','From the old value to the new one: 80 to 100 is +25%.'],
  ['€','Φιλοδώρημα','Tip','Λογαριασμός και ποσοστό· με άτομα, πόσα πληρώνει ο καθένας, στρογγυλεμένα προς τα πάνω.','The bill and the tip %; with people, what each pays, rounded up to the cent.'],
  ['AC','AC','AC','Καθαρίζει μόνο το είδος που βλέπεις.','Clears only the kind on screen.'],
  ['?','Πώς υπολογίστηκε','How it was calculated','Δείχνει τον υπολογισμό βήμα βήμα.','Shows the calculation step by step.']]},
 loan:{tips:[
  ['€','Δόση','Payment','Ποσό, επιτόκιο και χρόνια: η μηνιαία δόση και όλοι οι τόκοι.','Amount, interest rate and years: the monthly payment and all the interest.'],
  ['@cal','Διάρκεια','Payoff time','Πόσο καιρό πληρώνεις με τη δόση που αντέχεις: 10.000 € με 300 € τον μήνα.','How long you pay with the payment you can afford: 10.000 € at 300 € a month.'],
  ['+€','Αποταμίευση','Savings','Ό,τι έχεις ήδη και πόσα βάζεις κάθε μήνα. Ένα από τα δύο αρκεί.','What you have now and what you add each month. One of the two is enough.'],
  ['%','Επιτόκιο','Interest rate','Είναι ετήσιο και υπολογίζεται κάθε μήνα, όπως στις τράπεζες. Τα 2,5 χρόνια είναι 30 μήνες.','It is yearly and worked out every month, as banks do. 2,5 years are 30 months.'],
  ['@bars','Χρόνο με τον χρόνο','Year by year','Πόσους τόκους πληρώνεις και πόσα μένουν, ή πώς μεγαλώνουν οι αποταμιεύσεις.','The interest you pay and what’s left, or how your savings grow.'],
  ['≈','Ενδεικτικά ποσά','A guide','Η τράπεζα μπορεί να έχει έξοδα ή άλλες χρεώσεις.','A bank may add fees or other charges.']]},
 dates:{tips:[
  ['@cal','Πάτα μια ημερομηνία','Tap a date','Ανοίγει το ημερολόγιο. Η αρχή είναι η σημερινή.','Opens the calendar. The start is today.'],
  ['↔\uFE0E','Διάστημα','Between','Πόσες ημέρες, εβδομάδες, μήνες και χρόνια είναι ανάμεσα, και πόσες εργάσιμες.','How many days, weeks, months and years lie between, and how many working days.'],
  ['+','Πρόσθεση','Add days','Ποια ημερομηνία είναι σε τόσες ημέρες. Με το ± πας πίσω.','Which date it is so many days later. ± goes back.'],
  ['5','Εργάσιμες','Working days','Επάνω αριστερά: μετρά μόνο Δευτέρα με Παρασκευή, χωρίς τις αργίες.','At the top left: counts only Monday to Friday, without public holidays.'],
  ['?','Αργίες','Public holidays','Οι ελληνικές, μαζί με όσες αλλάζουν με το Πάσχα. Το ? δείχνει ποιες έπεσαν μέσα.','Greece’s, with the ones that move with Easter. ? lists the ones that fall inside.']]},
 net:{tips:[
  ['/24','Υποδίκτυο','Subnet','IP και πρόθεμα (24) ή μάσκα (255.255.255.0): δίκτυο, broadcast, πρώτη και τελευταία διεύθυνση.','An IP and a prefix (24) or mask (255.255.255.0): network, broadcast, first and last host.'],
  ['.','Οι τελείες','The dots','Μπαίνουν μόνες τους: 19216811 γίνεται 192.168.1.1. Το . χρειάζεται για μικρότερα μέρη.','They appear by themselves: 19216811 becomes 192.168.1.1. The . key is for shorter parts.'],
  ['/','Επικόλληση','Paste','Το 10.0.0.5/16 γεμίζει και τα δύο πεδία. Στο πληκτρολόγιο, το / πάει στο πρόθεμα.','10.0.0.5/16 fills in both fields. On a keyboard, / goes to the prefix.'],
  ['50','Συσκευές','Hosts','Πόσες χρειάζεσαι, και βγαίνει το μικρότερο υποδίκτυο που τις χωράει.','How many you need, and you get the smallest subnet that fits them.'],
  ['01','Σε δυαδικό','In binary','Το ? δείχνει διεύθυνση, μάσκα, δίκτυο και broadcast. Το /31 έχει 2 διευθύνσεις, το /32 μία.','? shows the address, mask, network and broadcast. /31 has 2 addresses, /32 one.']]},
 transfer:{tips:[
  ['h','Χρόνος','Time','Μέγεθος και ταχύτητα: τα 200 GB με 1 Gbps θέλουν 26 min 40 s.','Size and speed: 200 GB at 1 Gbps take 26 min 40 s.'],
  ['GB','Μέγεθος','Size','Πόσα δεδομένα περνούν σε έναν χρόνο με μια ταχύτητα.','How much data gets through in a time at a speed.'],
  ['MB/s','Ταχύτητα','Speed','Τι ταχύτητα χρειάζεται για να περάσει ένα μέγεθος σε έναν χρόνο.','The speed it takes to move a size in a time.'],
  ['8 bit','Mbps ή MB/s','Mbps or MB/s','Οι πάροχοι μετρούν σε bit, οι λήψεις σε byte: 1 Gbps = 125 MB/s. Πάτα τη μονάδα για να την αλλάξεις.','Providers count in bits, downloads in bytes: 1 Gbps = 125 MB/s. Tap a unit to change it.'],
  ['GiB','GB ή GiB','GB or GiB','Τα Windows μετρούν με 1024 αλλά γράφουν GB: ένας δίσκος 500 GB φαίνεται 465.','Windows counts in 1024s but writes GB: a 500 GB drive shows as 465.'],
  ['−%','Απώλειες %','Overhead %','Ό,τι δεν μεταφέρει το αρχείο σου: πρωτόκολλα, Wi-Fi, άλλες συσκευές. Άδειο: καθόλου.','What doesn’t carry your file: protocols, Wi-Fi, other devices. Empty: none.']]},
 fuel:{tips:[
  ['km','Απόσταση','Distance','Για ταξίδι με επιστροφή, βάλε τη διπλή.','For a round trip, enter double.'],
  ['L','Κατανάλωση','Consumption','Σε L/100 km, όπως τη δείχνει ο υπολογιστής ταξιδιού του αυτοκινήτου.','In L/100 km, as the car’s trip computer shows it.'],
  ['@bars','Αν αλλάξει η τιμή','If the price changes','Το κόστος με λίγο διαφορετική τιμή ή κατανάλωση, και με επιστροφή.','The cost at a slightly different price or consumption, and for a return trip.']]},
 hours:{tips:[
  ['8:45','Γράψε μόνο τα ψηφία','Type just the digits','Το 845 γίνεται 8:45 και το 1720 γίνεται 17:20. Το : χρειάζεται για ώρες όπως 1:30.','845 becomes 8:45 and 1720 becomes 17:20. You need : for times like 1:30.'],
  ['+1','Μετά τα μεσάνυχτα','Past midnight','Αν τελειώνεις πιο νωρίς απ’ ό,τι αρχίζεις, μετρά ως την επόμενη μέρα.','Finishing earlier than you start counts to the next day.'],
  ['€','Διάλειμμα και αμοιβή','Break and pay','Το διάλειμμα είναι σε λεπτά και βγαίνει από το σύνολο. Και τα δύο είναι προαιρετικά.','The break is in minutes and comes off the total. Both are optional.'],
  ['+','Πρόσθεση ωρών','Add hours','Πόσες ώρες δούλεψες κάθε μέρα: 8:00 + 7:30 = 15 h 30 min.','How long you worked each day: 8:00 + 7:30 = 15 h 30 min.']]},
 compare:{tips:[
  ['Α','Ένα προϊόν σε κάθε στήλη','A product to a column','Βάλε τιμή και ποσότητα. Το φθηνότερο ανά κιλό, λίτρο ή τεμάχιο φωτίζεται.','Enter its price and amount. The cheapest per kilo, litre or piece lights up.'],
  ['Γ','Το τρίτο','The third','Είναι προαιρετικό. Με ένα μόνο προϊόν βλέπεις την τιμή του ανά κιλό.','It is optional. With just one product you see its price per kilo.'],
  ['kg','Πάτα τη μονάδα','Tap the unit','g ή kg, mL, cL ή L. Κάθε προϊόν μπορεί να έχει τη δική του.','g or kg, mL, cL or L. Each product can have its own.'],
  ['2+1','Προσφορές','Offers','Βάλε όσα πληρώνεις στην τιμή και όσα παίρνεις στην ποσότητα.','Enter what you pay as the price and all you get as the amount.']]},
 numbers:{tips:[
  ['∧','ΜΚΔ · ΕΚΠ','GCD · LCM','Μέγιστος κοινός διαιρέτης και ελάχιστο κοινό πολλαπλάσιο δύο ή τριών αριθμών, από τους πρώτους παράγοντες.','The greatest common divisor and least common multiple of two or three numbers, from their prime factors.'],
  ['2³','Παράγοντες','Factors','360 = 2³ × 3² × 5, αν είναι πρώτος και πόσους διαιρέτες έχει. Το ? δείχνει ποιους.','360 = 2³ × 3² × 5, whether it is prime and how many divisors it has. ? lists them.'],
  ['15','Ως 15 ψηφία','Up to 15 digits','Δέχεται μόνο ακέραιους.','Whole numbers only.']]},
 equation:{tips:[
  ['x²','ax² + bx + c','ax² + bx + c','Οι ρίζες, πραγματικές ή μιγαδικές, ακριβείς όπου γίνεται (−1 ± √2). Με a = 0 λύνει την bx + c = 0.','The roots, real or complex, exact where they can be (−1 ± √2). With a = 0 it solves bx + c = 0.'],
  ['x, y','Σύστημα 2×2','2×2 system','Δύο εξισώσεις με x και y, με ορίζουσες (κανόνας του Cramer).','Two equations with x and y, by determinants (Cramer’s rule).'],
  ['±','Πρόσημο','Sign','Αλλάζει το πρόσημο του αριθμού που γράφεις.','Changes the sign of the number you are typing.'],
  ['?','Η λύση','The solution','Βήμα βήμα.','Step by step.']]},
 stats:{tips:[
  ['+','Προσθήκη','Add','Γράψε έναν αριθμό και πάτα Προσθήκη (ή Enter): μπαίνει στη λίστα.','Type a number and press Add (or Enter) to put it in the list.'],
  ['@back','Διόρθωση','Fix one','Πάτα έναν αριθμό της λίστας για να βγει. Το ⌫ σε άδειο πεδίο ξαναφέρνει τον τελευταίο.','Tap a number in the list to take it out. ⌫ in an empty field brings the last one back.'],
  ['σ','σ ή s','σ or s','σ: οι αριθμοί είναι όλος ο πληθυσμός (δια ν). s: είναι δείγμα (δια ν − 1, όπως το STDEV του Excel).','σ: the numbers are the whole population (by n). s: they are a sample (by n − 1, like Excel’s STDEV).'],
  ['?','Περισσότερα','More','Διακύμανση, εύρος και επικρατούσα τιμή.','Variance, range and mode.'],
  ['1, 2','Επικόλληση','Paste','Σε υπολογιστή, πολλοί αριθμοί μαζί, π.χ. μια στήλη από λογιστικό φύλλο.','On a computer, many numbers at once, e.g. a column from a spreadsheet.']]},
 prog:{tips:[
  ['FF','Γράψε σε όποιο πεδίο θες','Type in any field','Δεκαδικό, δεκαεξαδικό, δυαδικό και οκταδικό αλλάζουν μαζί.','Decimal, hexadecimal, binary and octal change together.'],
  ['8 bit','Η οθόνη','The display','Ο ίδιος αριθμός σε άλλη βάση και πόσα bit χρειάζεται.','The same number in another base and how many bits it needs.'],
  ['9','Αχνά πλήκτρα','Dimmed keys','Ψηφία που δεν έχει η βάση του πεδίου.','Digits the field’s base hasn’t got.'],
  ['64','Ως 64 bit','Up to 64 bits','Από 0 έως 18.446.744.073.709.551.615.','From 0 to 18.446.744.073.709.551.615.'],
  ['?','Η μετατροπή','The conversion','Βήμα βήμα: διαιρέσεις με τη βάση, ή κάθε ψηφίο επί τη θέση του.','Step by step: dividing by the base, or each digit times its place.']]},
 energy:{tips:[
  ['W','Ισχύς','Power','Είναι στο ταμπελάκι ή στο κουτί της συσκευής.','It is on the device’s label or box.'],
  ['€','Τιμή ανά kWh','Price per kWh','Είναι στον λογαριασμό του ρεύματος.','It is on your electricity bill.'],
  ['30','Ημέρες','Days','30 για έναν μήνα, 365 για έναν χρόνο.','30 for a month, 365 for a year.'],
  ['kWh','Από kWh','From kWh','Αν ξέρεις ήδη τις kWh, από τον λογαριασμό ή τον μετρητή.','If you already know the kWh, from your bill or meter.'],
  ['≈','Ψυγεία και άλλα','Fridges and the like','Ανάβουν και σβήνουν μόνα τους, οπότε οι ώρες είναι κατά προσέγγιση.','They switch on and off by themselves, so the hours are an estimate.'],
  ['@bars','Ανά ώρα ως χρόνο','Per hour to per year','Το κόστος και οι kWh ανά ώρα, ημέρα, μήνα και χρόνο.','The cost and kWh per hour, day, month and year.']]}
};
HELP.currency.keys=HELP.units.keys;
const HELP_TOOL_KEYS=[[['Ctrl','K'],'Όλες οι λειτουργίες','All modes'],[['Ctrl','C','V','Z'],'Αντιγραφή, επικόλληση, αναίρεση','Copy, paste, undo'],[['Tab'],'Επόμενο πεδίο','Next field'],[['Shift','Tab'],'Προηγούμενο πεδίο','Previous field'],[['0–9'],'Αριθμοί στο πεδίο','Type in the field'],[[',','.'],'Υποδιαστολή','Decimal point'],[['Backspace'],'Σβήνει την επιλογή ή το ψηφίο πριν από τον δρομέα','Delete the selection, or the digit before the cursor'],[['−'],'Αλλάζει το πρόσημο','Change the sign'],[['Esc'],'Καθαρίζει τα πεδία (AC)','Clear the fields (AC)'],[['Alt','1–9'],'Αλλαγή λειτουργίας','Switch mode'],[['?'],'Αυτές οι συμβουλές','These tips']];
HELP.prog.keys=[[['A–F'],'Ψηφία του δεκαεξαδικού','Hexadecimal digits'],...HELP_TOOL_KEYS];
HELP.stats.keys=[[['Enter'],'Προσθήκη στη λίστα','Add to the list'],...HELP_TOOL_KEYS];
const helpSvg=d=>'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="'+d+'"/></svg>';
const HELP_DRAWN={back:()=>BACK_ICON,bars:()=>CHART_ICON,cal:()=>CAL_ICON,swap:()=>SWAP_ICON,undo:()=>UNDO_ICON,calc:()=>ICONS.calc,
 modes:()=>$('#modesButton svg').outerHTML,history:()=>$('#historyButton svg').outerHTML,
 move:()=>helpSvg('M12 3v18M3 12h18M9.5 5.5 12 3l2.5 2.5M9.5 18.5 12 21l2.5-2.5M5.5 9.5 3 12l2.5 2.5M18.5 9.5 21 12l-2.5 2.5'),off:()=>helpSvg('M4 4l16 16M8.5 16a5 5 0 0 1 7 0M5 12.5a10 10 0 0 1 5-2.7M14.5 10a10 10 0 0 1 4.5 2.5M12 19.5v0')};
const hasKeyboard=()=>matchMedia('(hover:hover) and (pointer:fine)').matches;
function syncHelpButton(){const l=$('#helpLabel');if(l)l.textContent=t('tips')}
// A tool's keyboard list leaves out the keys none of the fields on screen takes: − (Fuel, Interest, Transfer…) and the
// decimal point (Numbers, Programmer)
function helpKeys(tab,keys){
 const ids=TOOL_MODES.includes(tab)?[...document.querySelectorAll('#toolPanel input[data-tool-input]')].map(x=>x.id):[];
 if(!ids.length)return keys;
 const sign=ids.some(id=>!noSignField(id)),point=ids.some(id=>!noDecimalField(id));
 return keys.filter(k=>(sign||k[0][0]!=='−')&&(point||k[0][0]!==','));
}
function showHelp(){
 const tab=currentTab(),h=HELP[tab]||HELP.calc,i=lang==='el'?0:1,keys=helpKeys(tab,h.keys||HELP_TOOL_KEYS);
 $('#howTitle').textContent=t('tips')+' · '+modeText(tab);
 // sending the result, Undo, and in every mode but the Calculator (its own list has them) a word on its own History
 const tips=[...h.tips],row=(...x)=>tips.push(x);
 if(SEND_FROM.includes(mode)&&tab!=='calc')row('12','Κράτα το αποτέλεσμα','Hold the result','Αντιγραφή ή αποστολή στην Αριθμομηχανή και σε άλλες λειτουργίες.','Copy it, or send it to the Calculator or another mode (right-click on a computer).');
 if(tab!=='calc'){const g=tab==='graph';row('@undo','Αναίρεση','Undo',(g?'Πάνω δεξιά στο γράφημα':'Κάτω αριστερά')+', μετά το AC: φέρνει πίσω ό,τι έσβησε.','At the '+(g?'top right of the graph':'bottom left')+' after AC: brings back what was cleared.');
  row('@history','Ιστορικό','History','Κρατά τα αποτελέσματα όταν φεύγεις, πατάς AC ή αντιγράφεις. Πάτα ένα για να ξαναφέρεις τους αριθμούς του'+HIST_DELETE[0],'Keeps the results when you leave, press AC or copy. Tap one to bring its numbers back'+HIST_DELETE[1])}
 $('#howContent').innerHTML='<div class="help"><section class="help-section"><ul class="help-tips">'+tips.map(x=>'<li><span class="help-key'+(x[0].length>3&&x[0][0]!=='@'?' long':'')+'" aria-hidden="true">'+(x[0][0]==='@'?HELP_DRAWN[x[0].slice(1)]():esc(x[0]))+'</span><div><strong>'+esc(x[1+i])+'</strong><p>'+esc(x[3+i])+'</p></div></li>').join('')+'</ul></section>'+
  (hasKeyboard()?'<section class="help-section"><h3 class="help-heading">'+esc(t('keyboard'))+'</h3><ul class="help-keys">'+keys.map(([k,el,en])=>'<li><span class="help-caps">'+k.map(x=>'<kbd>'+esc(x)+'</kbd>').join('')+'</span><span>'+esc(i?en:el)+'</span></li>').join('')+'</ul></section>':'')+'</div>';
 $('#howModal').classList.add('help-open');$('#howModal').classList.remove('hidden');
 fitHelp();
 $('#howContent').scrollTop=0;
}
// Big screens (styles.css): when the tips don't fit beside the shortcuts, they go into two columns in a wider sheet.
function fitHelp(){
 const m=$('#howModal'),c=m.querySelector('.modal-card');if(!m.classList.contains('help-open')||m.classList.contains('hidden'))return;
 m.classList.remove('help-wide');
 if(matchMedia('(min-width:900px) and (min-height:600px)').matches&&c.scrollHeight>c.clientHeight+1)m.classList.add('help-wide');
}
addEventListener('resize',()=>fitHelp());
