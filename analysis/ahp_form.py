"""The AHP questionnaire of milestone 5 (docs/decisions/REGISTRATION.md, section 3): build the fillable PDF and read the answers back.

    python -m analysis.ahp_form build                       # -> docs/decisions/vprasalnik_AHP.pdf
    python -m analysis.ahp_form read FILLED.pdf jovan       # -> docs/decisions/odgovori_jovan.json
    python -m analysis.ahp_form read-revision FILLED.pdf petar P1:trg,P2:root   # -> docs/decisions/odgovori_petar_popravek.json

The criteria tree and the pairs are defined once here and imported by analysis.decision_models, so the form and the model cannot drift apart.
Each answer is one point of Saaty's scale: "L9" (left extremely more important) ... "L3", "1" (equal), "R3" ... "R9" (right ... more important).
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECISIONS = ROOT / "docs" / "decisions"
FORM = DECISIONS / "vprasalnik_AHP.pdf"

# the tree: group -> criteria (code, label); the same in AHP, MAUT and DEX
GROUPS = {
    "trg": ("Trg dela", [("K1", "rast zaposlenosti v IT 2019-2024"), ("K2", "rast števila IT podjetij 2019-2024"),
                         ("K3", "delež IT med vsemi zaposlenimi")]),
    "denar": ("Denar", [("K4", "plača v IT"), ("K5", "najemnina"), ("K6", "rast cen stanovanj 2019-2024")]),
    "okolje": ("Okolje", [("K7", "delo od doma"), ("K8", "visoko izobraženi prebivalci")]),
}
PERSONAS = {
    "P1": ("Strokovnjak IT", "Ste programer ali IT svetovalec in izbirate, v katero mesto v ZDA se preselite, da boste tam živeli in delali."),
    "P2": ("IT podjetje", "Vodite podjetje za IT storitve in izbirate, v katerem mestu v ZDA odprete novo pisarno s približno 50 zaposlenimi."),
}
CRITERIA_HELP = [  # (code, label, what it measures, P1 direction, P2 direction)
    ("K1", "rast zaposlenosti v IT 2019-2024", "za koliko % se je spremenilo število zaposlenih v IT storitvah", "več je bolje", "več je bolje"),
    ("K2", "rast števila IT podjetij 2019-2024", "za koliko % se je spremenilo število IT podjetij", "več je bolje", "več je bolje"),
    ("K3", "delež IT med vsemi zaposlenimi", "koliko od 100 zaposlenih dela v IT storitvah (2024)", "več je bolje", "več je bolje"),
    ("K4", "plača v IT", "povprečna tedenska plača v IT storitvah (2024)", "več je bolje (zaslužite)", "manj je bolje (plačate)"),
    ("K5", "najemnina", "mediana mesečne najemnine stanovanja (2024)", "manj je bolje", "manj je bolje"),
    ("K6", "rast cen stanovanj 2019-2024", "za koliko % so se podražila stanovanja", "manj je bolje", "manj je bolje"),
    ("K7", "delo od doma", "delež zaposlenih, ki delajo od doma (2024)", "več je bolje", "več je bolje"),
    ("K8", "visoko izobraženi prebivalci", "delež prebivalcev z vsaj visokošolsko izobrazbo (2024)", "več je bolje", "več je bolje"),
]
SCALE = ["L9", "L7", "L5", "L3", "1", "R3", "R5", "R7", "R9"]
SCALE_WORDS = ["izjemno", "zelo močno", "močno", "zmerno", "enako", "zmerno", "močno", "zelo močno", "izjemno"]


def nodes() -> list[tuple[str, str, list[tuple[str, str]]]]:
    """The tree's nodes with their children: ("root", "Primernost", groups), then each group with its criteria."""
    out = [("root", "Kateri del je pomembnejši?", [(k, v[0]) for k, v in GROUPS.items()])]
    out += [(k, f"{v[0]}: kateri kriterij je pomembnejši?", v[1]) for k, v in GROUPS.items()]
    return out


def pairs() -> list[tuple[str, str, str, str, str]]:
    """Every comparison of one persona, in form order: (node, left code, left label, right code, right label)."""
    out = []
    for node, _, kids in nodes():
        for i in range(len(kids)):
            for j in range(i + 1, len(kids)):
                out.append((node, kids[i][0], kids[i][1], kids[j][0], kids[j][1]))
    return out


def field(persona: str, node: str, left: str, right: str) -> str:
    return f"{persona}_{node}_{left}_{right}"


def saaty(answer: str) -> float:
    """Form answer -> a(left, right) of the comparison matrix: L7 -> 7, 1 -> 1, R5 -> 1/5."""
    if answer == "1":
        return 1.0
    side, k = answer[0], int(answer[1:])
    if side not in "LR" or k not in (3, 5, 7, 9):
        raise ValueError(f"not a point of the scale: {answer!r}")
    return float(k) if side == "L" else 1.0 / k


# ---------------------------------------------------------------------------------------- the PDF
def _font():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for reg, bold in (("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
                      ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf")):
        if Path(reg).exists() and Path(bold).exists():
            pdfmetrics.registerFont(TTFont("F", reg))
            pdfmetrics.registerFont(TTFont("FB", bold))
            return "F", "FB"
    raise SystemExit("no font with Slovenian letters found (DejaVu Sans or Arial)")


def build(out: Path = FORM, only: dict[str, list[str]] | None = None, notes: dict[tuple[str, str], str] | None = None,
          earlier: dict[str, dict[str, str]] | None = None, who: str = "") -> Path:
    """A4 landscape: page 1 instructions and criteria, then one page per persona (10 comparisons each).

    Revision form (registration, section 3: a node with CR above 0.10 may be revised, before any ranking): `only` = {persona: [nodes]}
    keeps only those nodes, `notes` = {(persona, node): text} explains each node's conflict, `earlier` = {persona: {field: answer}} pre-selects
    the earlier answers, so only what is changed needs a click. Field names are the same as in the full form."""
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.pdfgen import canvas
    F, FB = _font()
    ink, muted, accent, line, tint = HexColor("#222222"), HexColor("#5f6368"), HexColor("#4C78A8"), HexColor("#d5d7da"), HexColor("#f6f5f2")
    W, H = landscape(A4)
    out.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(out), pagesize=(W, H))
    c.setTitle("Vprašalnik AHP: kje je najboljše mesto za delo v IT?")
    c.setAuthor("IT-Employment-Research")
    M = 40

    def text(x, y, s, size=10, bold=False, color=ink, align="left"):
        c.setFont(FB if bold else F, size)
        c.setFillColor(color)
        {"left": c.drawString, "right": c.drawRightString, "center": c.drawCentredString}[align](x, y, s)

    def wrap(x, y, s, width, size=10, lead=13, color=ink, bold=False):
        from reportlab.pdfbase.pdfmetrics import stringWidth
        words, cur = s.split(), ""
        for w_ in words:
            t = (cur + " " + w_).strip()
            if stringWidth(t, FB if bold else F, size) > width:
                text(x, y, cur, size, bold, color)
                y, cur = y - lead, w_
            else:
                cur = t
        if cur:
            text(x, y, cur, size, bold, color)
        return y - lead

    personas = [p for p in PERSONAS if not only or only.get(p)]
    pages = 1 + len(personas)
    if only:
        # ---- page 1 of a revision form: what to do
        text(M, H - M - 10, f"Popravek vprašalnika AHP{': ' + who if who else ''}", 18, True)
        text(M, H - M - 30, "Registracija, razdelek 3: skupino s CR nad 0,10 lahko popravite, preden obstaja kakršnakoli razvrstitev.", 9, color=muted)
        y = H - M - 60
        y = wrap(M, y, "Pri nekaterih skupinah si odgovori med seboj nasprotujejo (razmerje skladnosti CR je nad 0,10). Na naslednjih straneh so "
                       "samo te skupine. Vaši prejšnji odgovori so že označeni; pod vsako skupino piše, kje je protislovje. Spremenite, kar se vam "
                       "zdi prav, ali pustite, kot je: oboje je dovoljeno in obe različici bomo navedli v rezultatih.", W - 2 * M, 10.5)
        y = wrap(M, y - 6, "Primer skladnosti: če je A trikrat pomembnejši od B in B trikrat pomembnejši od C, potem je A približno devetkrat "
                           "pomembnejši od C.", W - 2 * M, 10.5, color=muted)
        text(W - M, M - 10, f"stran 1 od {pages}", 8, color=muted, align="right")
        c.showPage()
    else:
      # ---- page 1: instructions
      text(M, H - M - 10, "Vprašalnik AHP: kje v ZDA je najboljše mesto za delo v IT?", 18, True)
      text(M, H - M - 30, "Milestone 5, odločitveni modeli (AHP, MAUT, DEX). Registracija: docs/decisions/REGISTRATION.md", 9, color=muted)
      y = H - M - 60
      text(M, y, "Ime:", 11, True)
      c.acroForm.textfield(name="ime", x=M + 40, y=y - 6, width=220, height=18, borderColor=line, fillColor=white, textColor=ink,
                           fontName="Helvetica", fontSize=10, tooltip="ime")
      text(M + 300, y, "Datum:", 11, True)
      c.acroForm.textfield(name="datum", x=M + 350, y=y - 6, width=120, height=18, borderColor=line, fillColor=white, textColor=ink,
                           fontName="Helvetica", fontSize=10, value=date.today().strftime("%d. %m. %Y"), tooltip="datum")
      y -= 34
      y = wrap(M, y, "Kako izpolniti: za vsak par obkrožite (kliknite) en krogec. Krogec bližje levemu kriteriju pomeni, da je levi pomembnejši; "
                     "bolj ko je krogec na levi, močnejša je razlika. Srednji krogec pomeni, da sta enako pomembna. Ne sprašujemo, katero mesto je "
                     "boljše, ampak koliko vam je pri izbiri mesta pomemben kriterij.", W - 2 * M, 10.5)
      y = wrap(M, y - 4, "Izpolnite sami, ne da bi videli odgovore drugega, in preden pogledate kakršnekoli podatke o mestih (plače, najemnine, rast). "
                         "Vprašalnik ima dve vlogi (strani 2 in 3): enkrat odgovarjate kot strokovnjak IT, enkrat kot IT podjetje.", W - 2 * M, 10.5)
      y -= 8
      text(M, y, "Lestvica (Saaty)", 11, True)
      y -= 16
      for k, word in ((9, "izjemno pomembnejši"), (7, "zelo močno pomembnejši"), (5, "močno pomembnejši"), (3, "zmerno pomembnejši"), (1, "enako pomembna")):
          text(M + 10, y, f"{k}", 10, True)
          text(M + 30, y, word, 10)
          y -= 14
      y -= 8
      text(M, y, "Kriteriji (enaki za obe vlogi; smer pove, katera vrednost je za vlogo boljša)", 11, True)
      y -= 6
      cols = [M, M + 30, M + 245, M + 545, M + 680]
      c.setFillColor(tint)
      c.rect(M - 4, y - 16, W - 2 * M + 8, 16, stroke=0, fill=1)
      for x, h in zip(cols, ("", "Kriterij", "Kaj meri", "Strokovnjak IT", "IT podjetje")):
          text(x, y - 12, h, 9.5, True)
      y -= 16
      group_of = {code: g[0] for g in GROUPS.values() for code, _ in g[1]}
      last = None
      for code, label, what, d1, d2 in CRITERIA_HELP:
          if group_of[code] != last:
              y -= 14
              text(M, y, group_of[code], 9.5, True, accent)
              last = group_of[code]
          y -= 14
          for x, s in zip(cols, (code, label, what, d1, d2)):
              text(x, y, s, 9.5, color=ink if x != cols[0] else muted)
      y -= 26
      c.acroForm.checkbox(name="brez_podatkov", x=M, y=y - 3, size=12, borderColor=ink, fillColor=white, buttonStyle="check",
                          tooltip="potrdilo")
      text(M + 20, y, "Potrjujem, da pred izpolnjevanjem nisem gledal(a) podatkov o teh mestih in da sem izpolnjeval(a) sam(a).", 10)
      text(W - M, M - 10, f"stran 1 od {pages}", 8, color=muted, align="right")
      c.showPage()

    # ---- one page per persona
    xs0, step = M + 225, 43
    xs = [xs0 + i * step for i in range(9)]
    for pi, pkey in enumerate(personas, 2):
        pname, pdesc = PERSONAS[pkey]
        text(M, H - M - 10, f"Vloga {list(PERSONAS).index(pkey) + 1}: {pname}", 18, True, accent)
        y = wrap(M, H - M - 32, pdesc, W - 2 * M, 11)
        y -= 4
        # scale header
        for x, word, k in zip(xs, SCALE_WORDS, SCALE):
            text(x, y, word, 7, color=muted, align="center")
            text(x, y - 11, k[1:] if k != "1" else "1", 9, True, color=muted, align="center")
        text(xs[0] - 20, y - 11, "levi pomembnejši ←", 8.5, color=muted, align="right")
        text(xs[-1] + 20, y - 11, "→ desni pomembnejši", 8.5, color=muted)
        y -= 22
        for node, title, _ in nodes():
            if only and node not in only.get(pkey, []):
                continue
            y -= 26
            text(M, y, title, 10.5, True)
            if notes and (pkey, node) in notes:
                y = wrap(M, y - 15, notes[(pkey, node)], W - 2 * M, 9.5, lead=12, color=HexColor("#b4530a")) + 10
            y -= 2
            for (n, lc, ll, rc, rl) in [p for p in pairs() if p[0] == node]:
                y -= 22
                c.setStrokeColor(line)
                c.line(M, y - 7, W - M, y - 7)
                text(xs[0] - 22, y, ll, 10, align="right")
                text(xs[-1] + 22, y, rl, 10)
                name = field(pkey, n, lc, rc)
                for x, val in zip(xs, SCALE):
                    c.acroForm.radio(name=name, value=val, selected=bool(earlier) and earlier.get(pkey, {}).get(name) == val, x=x - 7, y=y - 4, size=14, buttonStyle="circle",
                                     borderColor=accent if val == "1" else ink, fillColor=white, textColor=accent, forceBorder=True,
                                     tooltip=f"{ll} / {rl}: {val}")
        text(W - M, M - 10, f"stran {pi} od {pages}", 8, color=muted, align="right")
        c.showPage()
    c.save()
    return out


# ---------------------------------------------------------------------------------------- answers
def read(pdf: Path, only: dict[str, list[str]] | None = None) -> dict:
    """A filled questionnaire -> {"ime", "brez_podatkov", "answers": {persona: {field: answer}}, "missing": [fields]}.
    With `only` (a revision form), just those personas' nodes are read."""
    from pypdf import PdfReader
    fields = PdfReader(str(pdf)).get_fields() or {}

    def val(name):
        v = fields.get(name, {}).get("/V")
        return None if v is None else str(v).lstrip("/")
    out = {"ime": val("ime") or "", "brez_podatkov": (val("brez_podatkov") or "Off") not in ("Off", ""), "answers": {}, "missing": []}
    for p in PERSONAS:
        out["answers"][p] = {}
        for node, lc, _, rc, _ in pairs():
            if only is not None and node not in only.get(p, []):
                continue
            name = field(p, node, lc, rc)
            a = val(name)
            if a in SCALE:
                out["answers"][p][name] = a
            else:
                out["missing"].append(name)
    return out


def parse_only(spec: str) -> dict[str, list[str]]:
    """"P1:trg,P2:root" -> {"P1": ["trg"], "P2": ["root"]}."""
    out: dict[str, list[str]] = {}
    for item in spec.split(","):
        p, n = item.split(":")
        out.setdefault(p, []).append(n)
    return out


def main() -> None:
    args = sys.argv[1:]
    if args[:1] == ["build"]:
        print("written", build())
    elif args[:1] == ["read"] and len(args) == 3:
        res = read(Path(args[1]))
        if res["missing"]:
            raise SystemExit(f"{len(res['missing'])} comparisons have no answer: {res['missing']}")
        target = DECISIONS / f"odgovori_{args[2]}.json"
        target.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print("written", target, "| declared no data seen:", res["brez_podatkov"])
    elif args[:1] == ["read-revision"] and len(args) == 4:
        only = parse_only(args[3])
        res = read(Path(args[1]), only)
        if res["missing"]:
            raise SystemExit(f"{len(res['missing'])} comparisons have no answer: {res['missing']}")
        res["nodes"] = {p: n for p, n in only.items()}
        target = DECISIONS / f"odgovori_{args[2]}_popravek.json"
        target.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print("written", target)
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
