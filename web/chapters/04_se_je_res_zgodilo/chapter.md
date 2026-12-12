---
title: Se je res zgodilo?
question: Napovedi se pokažejo v številu zaposlenih in so načrtovane
minutes: 3.5
owner: A
---
## Napoved se pokaže v številu zaposlenih

Napoved še ni odpuščanje. Zato smo preverili letna poročila: podjetja, ki so v letih 2024 in 2025 napovedala odpuščanja, so imela konec leta v [[mediana|sredini]] **4 % manj** zaposlenih. Ostala so jih imela **1 % več**.

{{figure: 4w_zaposleni}}

{{govor: To je raziskovalno vprašanje C2. En primer je eno podjetje v enem letu: podjetje s poročili za obe leti šteje dvakrat, ker se napoved nanaša na leto, v katerem je bila objavljena. Prvič smo razliko opazili na letih 2022 in 2023, zato smo jo preverili na novih letih, ki je niso navdihnila. Potrjena je tudi po popravku za več testov.}}

---

## Poglobljeno: kdaj podjetja napovedo odpuščanja?

Če so odpuščanja panična reakcija, pridejo kadar koli. Če so načrtovana poslovna odločitev, jih uprava sporoči skupaj z rezultati poslovanja. To smo preverili s hipotezo E.

**Hipoteza E** (zapisana 20. 11. 2026, preden smo datume sploh primerjali): med napovedmi odpuščanj ameriških borznih podjetij je delež napovedi, objavljenih največ 3 delovne dni pred ali po [[četrtletno poročilo|četrtletnem poročilu]] istega podjetja, **večji**, kot bi bil, če bi bil dan napovedi naključen delovni dan istega leta.

> **Test:** preštejemo napovedi, objavljene največ 3 delovne dni pred ali po poročilu, in to število primerjamo s 10.000 simulacijami, v katerih je dan vsake napovedi naključen delovni dan istega leta.
>
> **Hipoteza je potrjena,** če je napovedi ob poročilih več kot v simulacijah (p < 0,05 po popravku za štiri teste).

{{govor: Hipoteza je merljiva: šteje se, koliko napovedi pade v okno treh delovnih dni okoli poročila, in to primerjamo s tem, koliko bi jih padlo tja po naključju. Zapisali smo jo in shranili v git, preden smo en sam datum napovedi primerjali z datumom poročila.}}

---

## Podatki: od 4.626 napovedi do 708

Vsaka pika je ena napoved s seznama Layoffs.fyi. Pravila, zapisana vnaprej, ohranijo le napovedi podjetij, za katera poznamo datume [[četrtletno poročilo|četrtletnih poročil]] (iz uradnih obvestil ameriški borzni agenciji).

{{interaktivno: e_pike@1 | 4w_lijak}}

{{govor: Najprej vidimo val: vsaka pika je ena napoved, po mesecih. Z vsakim klikom na Naprej eno pravilo vzame pike: ostanejo le podjetja na ameriški borzi, ker samo za njih poznamo datume poročil (obrazec 8-K, točka 2.02); ena napoved na podjetje in dan; obdobje od 11. 3. 2020 do 30. 6. 2026; in podjetje mora imeti v tistem letu vsaj tri poročila, sicer njegovega koledarja ne poznamo. Ostane 708 napovedi 306 podjetij.}}

---

## Kdaj so bile objavljene?

Istih 708 pik zdaj razporedimo po tem, koliko delovnih dni je bila napoved od najbližjega poročila istega podjetja.

{{interaktivno: e_pike@2 | 4w_srcni_utrip}}

{{govor: Prvi klik na Naprej prestavi pike, drugi doda primerjavo z naključjem. Na dan poročila je 132 napovedi; če bi bil dan napovedi naključen, bi jih bilo tam okoli 11, kar kaže oranžna črta. V oknu treh delovnih dni pred in po poročilu jih je 219. Sivi kupčki na robovih so napovedi, ki so bile več kot 15 delovnih dni od poročila. Ali je 219 lahko naključje, pokaže naslednji zaslon.}}

---

## Test: koliko bi jih padlo v okno po naključju?

Vsako napoved prestavimo na naključen delovni dan istega leta in preštejemo, koliko jih pade v okna ob poročilih. Nato poskus ponovimo tisočkrat.

{{interaktivno: e_simulacija | 4w_srcni_utrip}}

{{govor: Kliknem Premešaj: pike skočijo na naključne dni, oranžne so tiste, ki padejo v okno. Vsaka napoved pade v okno s svojo verjetnostjo, ki je delež delovnih dni tistega leta ob poročilih njenega podjetja; leto na sliki je le shema. Nato 1000-krat: nabere se kup okoli 79, kar je pričakovano število. Nato Pokaži resnico: 219, daleč desno od kupa. V registriranem testu smo naredili 10.000 poskusov in niti eden ni dosegel 219, zato je p manjši od 0,001 in hipoteza je potrjena tudi po popravku za štiri teste.}}

---

## Kako vemo, da ni naključje

- **Lažni datumi poročil:** ko smo vse datume poročil premaknili za 30 ali 45 dni, se napovedi ob njih niso zgostile.
- **Izmišljeni podatki:** test je našel zgostitev, kjer smo jo podtaknili, in je ni našel, kjer je ni bilo.
- **Smer:** večina pride na dan poročila ali takoj po njem (174 namesto pričakovanih 45), pred njim le malo več kot po naključju.

{{poudarek: Odpuščanja niso panika: podjetja jih praviloma napovejo skupaj z rezultati poslovanja. Napovedi so resnične (pokažejo se v številu zaposlenih) in načrtovane.}}

{{govor: Omejitve: datum na seznamu je datum novice, ki lahko zamuja dan ali dva; okno to pokrije. Test pove, kdaj podjetja napovedo odpuščanja, ne zakaj. Za leti 2020 in 2021 je podatkov malo, ker koledar poročil velikih podjetij ne seže tako daleč nazaj.}}
