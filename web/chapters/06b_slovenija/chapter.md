---
title: Je Slovenija res izgubila strokovnjake IT?
question: Anketa je pokazala padec, register vseh zaposlenih ga ne pokaže
minutes: 2.5
owner: A
---
## Poglobljeno: slovenski padec

Po Eurostatovi [[anketa o delovni sili|anketi]] je bil delež strokovnjakov IKT med zaposlenimi v Sloveniji leta 2021 **4,8 %**, leta 2023 pa le še **3,8 %**, medtem ko je v EU rasel. Je to res?

{{figure: 6w_slovenija}}

{{govor: To vprašanje je odprl naš prvi krog: Slovenija je bila po rasti zadnja med 27 državami, in tega nismo znali pojasniti. Zapis hipoteze smo shranili v git 43 sekund preden so se podatki začeli prenašati, in koda brez tega zapisa sploh ne teče.}}

---

## Hipoteza in podatki: anketa vpraša nekatere, register šteje vse

**Hipoteza H** (zapisana 25. 11. 2026, preden smo podatke prenesli): v [[register zaposlenih|registru]] Statističnega urada je bil povprečni mesečni delež vseh zaposlenih, ki delajo v IT podjetjih (dejavnosti J62 in J63), leta 2023 **večji** kot leta 2021.

| | Anketa o delovni sili (Eurostat) | Register zaposlenih (SURS) |
|---|---|---|
| Kdo je zajet | vzorec gospodinjstev | vsak zaposleni, vsak mesec |
| Napaka vzorca | da, pri majhnih skupinah velika | ne |
| Kaj šteje | strokovnjake IKT v vseh panogah | vse zaposlene v IT podjetjih |
| Obdobje | letno | mesečno, 2015-2025 |

{{govor: Anketa in register ne merita istega. Register šteje vse, ki delajo v IT podjetjih, tudi tiste, ki niso programerji; anketa pa strokovnjake IKT tudi v bankah ali industriji. Zato primerjamo spremembe, ne ravni. Če bi bil padec v anketi pravi, bi se moral nekje poznati tudi v registru.}}

---

## Test: razlika med letoma proti običajnemu nihanju

> **Test:** razliko med povprečnim deležem let 2023 in 2021 primerjamo z 10.000 simulacijami običajnega mesečnega nihanja (izmerjenega 2015-2019). **Hipoteza je potrjena,** če je razlika pozitivna in večja kot v simulacijah (p < 0,05 po popravku za dva testa).

{{figure: 6bw_kalibracija}}

{{govor: Ta test smo izbrali, ker bi običajni test na izmišljenih podatkih brez spremembe spremembo »našel« v do 54 % primerov namesto v 5 %, kar kaže graf. Mesečni podatki so si zelo podobni, isti ljudje mesec za mesecem, zato 24 mesecev nosi veliko manj informacije, kot se zdi. Naš test zato primerja razliko med letoma s tem, kako zelo delež sam od sebe niha. To nihanje smo izmerili v letih 2015 do 2019, ko se ni zgodilo nič posebnega, in ga 10.000-krat simulirali. Zamenjavo smo naredili pred registracijo, samo na izmišljenih podatkih, in jo v zapisu hipoteze tudi opisali.}}

---

## Rezultat: v registru ni padca

V IT podjetjih je bilo leta 2023 **21.475** ljudi, leta 2021 pa **18.564**: **16 % več**. Ali je razlika med letoma večja od običajnega mesečnega nihanja?

{{interaktivno: h_simulacija | 6w_register}}

{{govor: Kliknem Nov poskus: oranžna črta je delež, kot bi se gibal, če se ne bi zgodilo nič, samo z nihanjem, ki smo ga izmerili v letih 2015 do 2019. Razlika med povprečjema let 2023 in 2021 je tu le nekaj stotink točke. 1000-krat: vse razlike so blizu nič. Pokaži resnico: delež je zrasel z 2,06 % na 2,30 %, za 0,24 odstotne točke, daleč zunaj običajnega nihanja. V registriranem testu z 10.000 simulacijami ni bila nobena tako velika, zato je p manjši od 0,001 in hipoteza je potrjena tudi po popravku za dva testa. Tudi rast se ni upočasnila: 2022 in 2023 sta bili nad trendom let pred pandemijo. Anketa je v istem času kazala padec.}}

---

## Preverili smo še: ko anketa in register štejeta isto

Anketa šteje ljudi tudi po dejavnosti podjetja, tako kot register: vse zaposlene v IT podjetjih, ne le programerje. Tudi tako pokaže padec leta 2023, register pa rast.

| Zaposleni v IT podjetjih (J62 in J63) | 2021 | 2023 | 2024 |
|---|---|---|---|
| anketa (Eurostat, vzorec) | 23.900 | 21.200 | 23.500 |
| register (SURS, vsi) | 18.564 | 21.475 | 22.601 |

Preverjeno po registraciji, zato ni del testa. Primerjamo spremembe, ne ravni.

{{poudarek: Slovenski padec je najverjetneje naključje majhnega vzorca ankete, ne pravi upad: register, ki šteje vse zaposlene, kaže 16 % več ljudi v IT podjetjih.}}

{{govor: Očitek, ki ga pričakujemo: anketa šteje strokovnjake IKT v vseh panogah, register pa vse zaposlene v IT podjetjih, tudi čistilce in računovodje. Zato smo pogledali še anketo po dejavnostih, ki šteje natanko tako kot register. Tudi ta pokaže padec v letu 2023 in hiter povratek v 2024, register pa ves čas raste; ko merita isto, se razlikujeta le še v tem, da anketa vpraša vzorec. Eurostat leto 2021 v anketi označi kot prelom v seriji, dejavnost J63 pa kot nezanesljivo zaradi majhnega vzorca. To preverjanje smo naredili po registraciji, zato ga ne štejemo v test. Test pove, ali je padec, ne zakaj.}}
