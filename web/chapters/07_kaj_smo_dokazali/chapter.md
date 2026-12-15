---
title: Kaj smo dokazali in česa ne?
question: Dve hipotezi in osem raziskovalnih vprašanj, zapisanih vnaprej
minutes: 1
owner: A
---
## Dve hipotezi, ki smo ju preverili poglobljeno

| | Hipoteza | Test | Odgovor |
|---|---|---|---|
| **E** | Podjetja odpuščanja napovedo ob četrtletnih poročilih. | [[monte carlo test|Monte Carlo test]] | **potrjena**: 219 namesto okoli 79 |
| **H** | Delež zaposlenih v IT podjetjih v Sloveniji je po registru 2021-2023 zrasel, čeprav anketa kaže padec. | [[monte carlo test|Monte Carlo test]] z modelom AR(1) | **potrjena**: +0,24 odstotne točke |

Obe smo zapisali, preden smo videli rezultat, in obe zdržita tudi po popravku za več testov.

{{govor: Vsako [[hipoteza|hipotezo]] smo zapisali, preden smo videli rezultat, to je [[vnaprejšnja registracija]]. Tako ne moremo naknadno prilagajati vprašanja podatkom. Ti dve smo poglobili: za vsako je zapisano, kaj točno trdi, s katerim testom jo preverimo in kdaj je potrjena. Oba testa sta Monte Carlo testa: pri E 10.000-krat prestavimo napovedi na naključne dni in štejemo, koliko jih pade ob poročila; pri H 10.000-krat simuliramo tri leta običajnega mesečnega nihanja (model AR(1)) in primerjamo razliko med letoma.}}

---

## Osem raziskovalnih vprašanj

| | [[raziskovalno vprašanje|Raziskovalno vprašanje]] | Odgovor |
|---|---|---|
| **C** | Imajo podjetja z napovedjo odpuščanj 2021-2023 večji padec zaposlenih? | ne&nbsp;moremo&nbsp;trditi |
| **D** | Borza ponovljene napovedi odpuščanj kaznuje bolj kot prve? | ne&nbsp;moremo&nbsp;trditi |
| **A** | Je v Sloveniji delež strokovnjakov IKT 2021-2024 zrasel bolj kot v EU? | ne&nbsp;moremo&nbsp;trditi |
| **B** | Je po zvišanju obrestne mere San Francisco izgubil proti Austinu? | ne&nbsp;moremo&nbsp;trditi |
| **C2** | Se napoved odpuščanj 2024-2025 pokaže v številu zaposlenih? | **da** |
| **A2** | Je delež IKT 2021-2024 zrasel za manj točk v državah z višjim izhodiščem? | ne&nbsp;moremo&nbsp;trditi |
| **F** | Je bila rast IT 2019-2024 na vzhodni obali drugačna kot na zahodni? | ne&nbsp;moremo&nbsp;trditi |
| **G** | So prosta delovna mesta v IT v državah EU sledila lastni obrestni meri? | ne&nbsp;moremo&nbsp;trditi |

{{govor: Tudi ta vprašanja smo zapisali vnaprej in vsako preverili z enim testom, s popravkom za več testov v istem krogu. Ker jih ne opišemo tako natančno kot hipotez E in H, jih imenujemo raziskovalna vprašanja. »Da« pomeni, da odgovor zdrži tudi po popravku in je v smeri, ki smo jo napovedali. »Ne moremo trditi« ne pomeni, da je odgovor ne, ampak da podatki ne zadoščajo za odgovor. Vse je opisano v delu Za radovedne.}}
