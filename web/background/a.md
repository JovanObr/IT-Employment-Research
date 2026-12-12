## Podjetja, vzroki in borza (1.-4. poglavje)

### Hipotezi, raziskovalna vprašanja in podrobni opisi metod

Hipotezi E in H, ki ju v predstavitvi poglobimo, in raziskovalna vprašanja (zapisana vnaprej, a ne poglobljena) imajo vsak svoj opis: vprašanje, točni podatki in od kod, vsi koraki priprave podatkov s števili vrstic, test, koda, rezultati in omejitve.

| Oznaka | Hipoteza ali raziskovalno vprašanje | Odgovor | Opis metode |
|---|---|---|---|
| C (1. krog) | Ali so imela podjetja z napovedjo odpuščanj 2021-2023 večji padec zaposlenih? | ne moremo trditi | [C.md](https://github.com/JovanObr/IT-Employment-Research/blob/main/docs/methods/C.md) |
| D (1. krog) | Ali borza ponovljene napovedi kaznuje bolj kot prve? | ne moremo trditi | [D.md](https://github.com/JovanObr/IT-Employment-Research/blob/main/docs/methods/D.md) |
| C2 (2. krog) | Ali se napoved odpuščanj 2024 in 2025 pokaže v številu zaposlenih? | da | [C2.md](https://github.com/JovanObr/IT-Employment-Research/blob/main/docs/methods/C2.md) |
| E (2. krog, hipoteza) | Ali podjetja odpuščanja napovedo ob četrtletnih poročilih? | da | [E.md](https://github.com/JovanObr/IT-Employment-Research/blob/main/docs/methods/E.md) |
| H (3. krog, hipoteza) | Je delež IT v Sloveniji po registru zaposlenih 2021-2023 zrasel, čeprav anketa kaže padec? | da | [H.md](https://github.com/JovanObr/IT-Employment-Research/blob/main/docs/methods/H.md) |

Vnaprejšnje registracije: [1. krog](https://github.com/JovanObr/IT-Employment-Research/blob/main/docs/hypotheses/PREREGISTRATION.md), [2. krog (C2, E)](https://github.com/JovanObr/IT-Employment-Research/blob/main/docs/hypotheses/round2/C2_E.md), [3. krog (H)](https://github.com/JovanObr/IT-Employment-Research/blob/main/docs/hypotheses/round3/H.md). Datum in ura vsake registracije sta zapisana v zgodovini repozitorija (git), zato se vidi, da je bila zapisana pred rezultati.

### Vprašanja, ki jih pričakujemo

**Layoffs.fyi zbirajo prostovoljci. Zakaj bi mu verjeli?**
Ker smo ga preverili z dvema neodvisnima viroma. Za leto 2023 se s štetjem podjetja Challenger ujema na 6 % (178.725 proti 168.032 ljudi). In napovedi se pokažejo v uradnih letnih poročilih: podjetja z napovedjo so imela manj zaposlenih (hipoteza C2). Za 2024 in 2025 seznam ujame manj (približno 70-80 % Challengerjevega števila), zato v teh letih ne trdimo nič o obsegu.

**Ali obrestna mera res povzroči odpuščanja? Saj je to le časovno sovpadanje.**
Res je, ne trdimo vzroka. Pokažemo, da je skok napovedi po prvem zvišanju večji kot pri 95 % drugih datumov, in da ga ob izidu ChatGPT ni bilo. Isto vprašanje smo preverili na mestih (hipoteza B, San Francisco proti Austinu) in ga podatki niso potrdili. Zato v govoru rečemo »odpuščanja so prišla za dražjim denarjem«, ne »zaradi dražjega denarja«.

**Zakaj ste ChatGPT izločili? Saj podjetja govorijo o umetni inteligenci.**
Ne trdimo, da umetna inteligenca nima vpliva na delo, le da ni sprožila vala 2022-2023: ob izidu ChatGPT se je val že dogajal in se ni povečal (21,3 napovedi na teden prej, 21,6 potem). Vpliv na vrste del obravnava 5. poglavje.

**Zakaj se uradna statistika (JOLTS) ni premaknila?**
JOLTS meri ves informacijski sektor (telekomunikacije, mediji, programska oprema …), kjer so znana tehnološka podjetja le del zaposlenih. Val napovedi je bil v novicah velik, v celotnem sektorju pa manjši od običajnih nihanj.

**Zakaj mediane in permutacijski testi, ne povprečja in t-test?**
Število zaposlenih se včasih spremeni skokovito (prevzemi, napake pri branju poročil). Povprečje bi premaknila ena sama skrajna vrednost, mediana ne. Permutacijski test ne predpostavlja nobene oblike porazdelitve: oznake »z napovedjo« in »brez« naključno premešamo 10.000-krat in pogledamo, kako pogosto je razlika tako velika kot v resnici.

**Anketa šteje strokovnjake IKT v vseh panogah, register pa vse zaposlene v IT podjetjih, tudi čistilce in računovodje. Ali hipoteza H sploh primerja isto?**
Sama po sebi ne, zato tega ne trdimo: hipoteza pravi le, da padca iz ankete v registru ni. Po registraciji smo preverili še anketo po dejavnostih (Eurostat, tabela lfsa_egan22d), ki šteje ljudi po dejavnosti podjetja, v katerem delajo, tako kot register. Zaposlenih v IT podjetjih (J62 in J63) je bilo po anketi 23.900 (2021), 21.200 (2023) in 23.500 (2024), po registru pa 18.564, 21.475 in 22.601. Ko merita isto, anketa še vedno pokaže padec in hiter povratek, register pa enakomerno rast, zato je padec najverjetneje posledica vzorca. Eurostat leto 2021 v anketi označi kot prelom v seriji, dejavnost J63 pa kot nezanesljivo. Ravni se razlikujeta (drugačen zajem), zato primerjamo spremembe. To preverjanje ni del registriranega testa.

**Ali so animacije na zaslonih prava simulacija?**
Da, v manjšem obsegu. Pri hipotezi E vsak klik prestavi vseh 708 napovedi na naključne dneve, vsako z njeno lastno verjetnostjo, da pade v okno ob poročilu, tako kot v registriranem testu; leto na sliki je le shema. Pri hipotezi H vsak poskus ustvari tri leta naključnega nihanja z istim modelom, kot ga uporablja registrirani test. Animacija naredi 1.000 poskusov, registrirani test jih je naredil 10.000; rezultat je isti. Pike pri hipotezi E so narisane iz seštevkov po mesecih in dnevih, zato v strani ni nobenega podjetja ali datuma.

**Kako veste, da test ne najde učinka, ki ga ni?**
Za vsak test: (1) izmišljeni podatki z vstavljenim učinkom (test ga najde) in brez njega (ne najde), (2) placebo: test na premešanih podatkih, kjer zmotno najde nekaj v približno 5 % primerov (C2: 4,4 %; pri E premiki datumov za ±30 in ±45 dni niso dali nobenega učinka), (3) izračun najmanjšega učinka, ki ga test zanesljivo opazi.

**Zakaj je vprašanje C v 1. krogu padlo, C2 v 2. krogu pa zdržalo?**
C je primerjala obdobje 2021-2023, ki vključuje leto 2021, ko so ista podjetja še močno zaposlovala; v dveh letih se rast in padec verjetno delno izničita. Pri pogledu na 2022-2023 smo razliko opazili, a to je bil pogled po rezultatu, zato smo ga preverili na novih letih (2024, 2025) kot C2. Tako hipoteze ne potrdimo na podatkih, ki so jo navdihnili.

**Ali ste velikost podjetja upoštevali?**
Da. Velika podjetja so pogosteje na seznamu, tudi zato, ker so v novicah. Pri vseh primerjavah podjetij (rast zaposlovanja, prihodki) smo velikost upoštevali v modelu ali pa primerjali podjetja s samimi seboj skozi čas.

**Ali se je borza na napovedi odpuščanj odzvala?**
Komaj. V dneh ob objavi se je cena delnice v povprečju spremenila za −0,6 % glede na celotno borzo (interval od −1,3 do +0,1 %), kar je v mejah naključja. Tudi hipoteza D (ponovljene napovedi borza kaznuje bolj) ni potrjena.

**Kako je velikost podjetja povezana z odpuščanji?**
Pri največji desetini javnih tehnoloških podjetij je napoved sledila skoraj vsakemu sedmemu četrtletju (15 %), pri najmanjši desetini nobenemu. Del razlike je vidnost: o velikih podjetjih poročajo mediji, zato jih seznam pogosteje ujame.
