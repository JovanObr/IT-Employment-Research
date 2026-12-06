---
title: Se je res zgodilo?
question: Napovedi se pokažejo v številu zaposlenih in so načrtovane
minutes: 3
owner: A
---
## Napoved se pokaže v številu zaposlenih

Napoved še ni odpuščanje. Zato smo preverili letna poročila: podjetja, ki so v letih 2024 in 2025 napovedala odpuščanja, so imela konec leta v [[mediana|sredini]] **4 % manj** zaposlenih. Ostala so jih imela **1 % več**.

{{figure: 4w_zaposleni}}

{{govor: To je hipoteza C2. En primer je eno podjetje v enem letu: podjetje s poročili za obe leti šteje dvakrat, ker se napoved nanaša na leto, v katerem je bila objavljena. Prvič smo razliko opazili na letih 2022 in 2023, zato smo jo preverili na novih letih, ki je niso navdihnila. Potrjena je tudi po popravku za več testov.}}

---

## Poglobljeno: kdaj podjetja napovedo odpuščanja?

Če so odpuščanja panična reakcija, pridejo kadar koli. Če so načrtovana poslovna odločitev, jih uprava sporoči skupaj z rezultati poslovanja. To smo preverili s hipotezo E.

**Hipoteza E** (zapisana 20. 11. 2026, preden smo datume sploh primerjali): med napovedmi odpuščanj ameriških borznih podjetij je delež napovedi, objavljenih največ 3 delovne dni pred ali po [[četrtletno poročilo|četrtletnem poročilu]] istega podjetja, **večji**, kot bi bil, če bi bil dan napovedi naključen delovni dan istega leta.

{{govor: Hipoteza je merljiva: šteje se, koliko napovedi pade v okno treh delovnih dni okoli poročila, in to primerjamo s tem, koliko bi jih padlo tja po naključju. Zapisali smo jo in shranili v git, preden smo en sam datum napovedi primerjali z datumom poročila.}}

---

## Podatki: od 4.626 napovedi do 708

Napovedi so s seznama Layoffs.fyi, datumi poročil pa iz uradnih obvestil, ki jih podjetja oddajo ameriški borzni agenciji ob objavi rezultatov (obrazec 8-K, točka 2.02).

{{figure: 4w_lijak}}

{{govor: Ostanejo le podjetja na ameriški borzi, ker samo za njih poznamo datume poročil. Napoved ohranimo le, če ima podjetje v tistem letu vsaj tri poročila, sicer njegovega koledarja ne poznamo. Pravila so bila zapisana vnaprej. Tako dobimo 708 napovedi 306 podjetij.}}

---

## Test: kaj bi pričakovali po naključju?

V simulaciji smo vsako napoved prestavili na naključen delovni dan istega leta. Tako bi jih v okno ob poročilih padlo okoli **79**. V resnici jih je padlo **219**, največ prav na dan poročila.

{{figure: 4w_srcni_utrip}}

{{govor: Za vsako napoved izračunamo, kolikšen del delovnih dni v tistem letu leži v oknih ob poročilih tega podjetja; to je verjetnost, da bi tja padla po naključju. Seštevek je pričakovano število, 79. Nato smo 10.000-krat simulirali naključne dneve: niti enkrat ni bilo 219 ali več. Zato je p manjši od 0,001 in hipoteza je potrjena tudi po popravku za štiri teste. Oranžna črta je skoraj ravna, modri stolpci pa na dan poročila poskočijo skoraj dvanajstkrat više.}}

---

## Kako vemo, da ni naključje

- **Lažni datumi poročil:** ko smo vse datume poročil premaknili za 30 ali 45 dni, se napovedi ob njih niso zgostile.
- **Izmišljeni podatki:** test je našel zgostitev, kjer smo jo podtaknili, in je ni našel, kjer je ni bilo.
- **Smer:** večina pride na dan poročila ali takoj po njem (174 namesto pričakovanih 45), pred njim le malo več kot po naključju.

{{poudarek: Odpuščanja niso panika: podjetja jih praviloma napovejo skupaj z rezultati poslovanja. Napovedi so resnične (pokažejo se v številu zaposlenih) in načrtovane.}}

{{govor: Omejitve: datum na seznamu je datum novice, ki lahko zamuja dan ali dva; okno to pokrije. Test pove, kdaj podjetja napovedo odpuščanja, ne zakaj. Za leti 2020 in 2021 je podatkov malo, ker koledar poročil velikih podjetij ne seže tako daleč nazaj.}}
