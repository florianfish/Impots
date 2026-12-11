"""Lecture des avis d'impôt PDF (texte extrait par pdftotext -layout).

Impôt sur le revenu : formats 2017 à 2021 vérifiés (avant et après le prélèvement à la source).
Taxe foncière : lecture « au mieux » des libellés usuels, avec avertissement si un montant manque.
Tous les montants sont en euros entiers, comme sur les avis.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Avis:
    kind: str                      # "revenu" | "foncier"
    year: int                      # revenu : année des revenus ; foncier : année d'imposition
    data: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def pdf_text(path: str) -> str:
    out = subprocess.run(["pdftotext", "-layout", path, "-"],
                         check=True, capture_output=True, text=True, timeout=60)
    return out.stdout


def _norm(text: str) -> str:
    # ligatures (ﬁ) et apostrophes typographiques des PDF récents
    return (text.replace("ﬁ", "fi").replace("ﬂ", "fl").replace("’", "'")
            .replace(" ", " ").replace(" ", " "))


def fr_date(s: str) -> str:
    return datetime.strptime(s, "%d/%m/%Y").strftime("%Y-%m-%d")


def euros(s: str) -> float:
    """'1 952,00' -> 1952.0"""
    return float(re.sub(r"\s", "", s).replace(",", "."))


TRAILING = re.compile(r"(?:([-+])\s*)?(\d+)\s*$")


def line_amount(text: str, label: str) -> int | None:
    """Dernier nombre (signé) de la première ligne commençant par le libellé."""
    rx = re.compile(r"^[ \t]*" + label, re.I | re.M)
    for m in rx.finditer(text):
        end = text.find("\n", m.start())
        line = text[m.start():end if end >= 0 else len(text)]
        t = TRAILING.search(line)
        if t and t.start() > m.end() - m.start():
            v = int(t.group(2))
            return -v if t.group(1) == "-" else v
    return None


def amount_after(text: str, label: str, lines: int = 6) -> float | None:
    """Montant « 1 234,00 € » sur la ligne du libellé ou dans les lignes suivantes."""
    m = re.search(label, text, re.I)
    if not m:
        return None
    chunk = "\n".join(text[m.end():].split("\n")[:lines + 1])
    a = re.search(r"(\d{1,3}(?:[ .]\d{3})*,\d{2})\s*€", chunk)
    return euros(a.group(1).replace(".", " ")) if a else None


def detect(text: str) -> str | None:
    t = _norm(text)
    if re.search(r"TAXES?\s+FONCI[ÈE]RES?", t, re.I):
        return "foncier"
    if re.search(r"IMP[ÔO]T SUR LES REVENUS|imp[ôo]t (?:et pr[ée]l[èe]vements sociaux )?sur les revenus", t, re.I):
        return "revenu"
    return None


def parse_text(text: str) -> Avis:
    kind = detect(text)
    if kind == "revenu":
        return parse_revenu(_norm(text))
    if kind == "foncier":
        return parse_foncier(_norm(text))
    raise ValueError("Avis non reconnu (ni impôt sur le revenu, ni taxe foncière)")


def parse_pdf(path: str) -> Avis:
    return parse_text(pdf_text(path))


# --------------------------------------------------------------------------- impôt sur le revenu

def _parts(text: str) -> float | None:
    m = re.search(r"Nombre de parts\s*:\s*(\d{1,2}[.,]\d{1,2})", text)
    if m:
        return float(m.group(1).replace(",", "."))
    # tableau « situation du foyer … nombre de parts » : ligne ne portant qu'une lettre et/ou la valeur
    for line in text.split("\n"):
        m = re.fullmatch(r"\s*(?:[CMODV]\s+|\d\s+)?(\d{1,2}[.,]\d{1,2})\s*", line)
        if m and 1 <= float(m.group(1).replace(",", ".")) <= 20:
            return float(m.group(1).replace(",", "."))
    return None


def _situation(text: str) -> str | None:
    m = re.search(r"^\s*([CMODV])(?:\s+\d{1,2}[.,]\d{1,2})?\s*$", text, re.M)
    return m.group(1) if m else None


def parse_revenu(text: str) -> Avis:
    w: list[str] = []
    m = re.search(r"revenus\s+(?:de l'ann[ée]e\s+|de\s+)(\d{4})", text, re.I)
    if not m:
        raise ValueError("Année des revenus introuvable")
    year = int(m.group(1))
    d: dict = {"annee_revenus": year, "annee_avis": year + 1}

    d["revenu_fiscal_reference"] = line_amount(text, r"Revenu fiscal de r[ée]f[ée]rence 25")
    if d["revenu_fiscal_reference"] is None:
        m = re.search(r"Revenu fiscal de r[ée]f[ée]rence\s*:\s*(\d[\d ]*\d)", text)
        d["revenu_fiscal_reference"] = int(m.group(1).replace(" ", "")) if m else None
    d["revenu_brut_global"] = line_amount(text, r"Revenu brut global")
    d["revenu_imposable"] = line_amount(text, r"Revenu imposable")
    d["salaires_nets"] = line_amount(text, r"Salaires, pensions, rentes nets")
    d["nombre_parts"] = _parts(text)
    d["situation"] = _situation(text)

    d["impot_bareme"] = line_amount(text, r"Imp[ôo]t sur les revenus soumis au bar[èe]me")
    d["decote"] = abs(line_amount(text, r"D[ée]cote") or 0)
    d["reduction_sous_condition"] = abs(line_amount(text, r"R[ée]duction sous condition de revenu") or 0)
    impot_net = line_amount(text, r"Total de l.imp[ôo]t sur le revenu net")
    avant = (line_amount(text, r"Imp[ôo]t total(?:, et reprises [ée]ventuelles,)? avant cr[ée]dits")
             or line_amount(text, r"Imp[ôo]t sur le revenu net avant corrections"))
    d["impot_revenu"] = impot_net
    d["impot_avant_credits"] = avant if avant is not None else impot_net
    d["reductions_impot"] = abs(line_amount(text, r"Total des r[ée]ductions d.imp[ôo]t") or 0)
    # crédits (imputés après « impôt total avant crédits ») + réductions (imputées avant)
    d["credits_impot"] = max(0, (d["impot_avant_credits"] or 0) - (impot_net or 0)) + d["reductions_impot"]
    # avance de 60 % des crédits et réductions versée en janvier : elle s'ajoute au solde
    d["avance_credits"] = abs(line_amount(text, r"Avance (?:per[çc]ue )?sur les r[ée]ductions et cr[ée]dits") or 0)
    d["prelevements_sociaux"] = line_amount(text, r"Total des pr[ée]l[èe]vements sociaux nets") or 0
    if impot_net is None:
        w.append("impôt net introuvable")
    d["impot_total"] = (impot_net or 0) + d["prelevements_sociaux"]

    # déjà payé : acomptes (avant 2019) ou retenue / acomptes de prélèvement à la source
    deja = 0.0
    a = amount_after(text, r"Acomptes mensuels vers[ée]s", 0)
    if a:
        deja += a
    for lab in (r"Retenue [àa] la source pr[ée]lev[ée]e", r"Acomptes? (?:de pr[ée]l[èe]vement [àa] la source )?pr[ée]lev[ée]s?"):
        v = line_amount(text, lab)
        if v:
            deja += abs(v)
    d["deja_preleve"] = round(deja)

    # solde : positif = à payer, négatif = remboursé
    solde = None
    rem = amount_after(text, r"Somme qui vous est rembours[ée]e")
    if rem is not None:
        solde = -rem
    else:
        for lab in (r"MONTANT RESTANT [ÀA] (?:PR[ÉE]LEVER|PAYER)", r"Somme (?:restant )?[àa] payer",
                    r"Montant (?:restant )?[àa] payer"):
            v = amount_after(text, lab, 2)
            if v is not None:
                solde = v
                break
    if solde is None and re.search(r"aucun imp[ôo]t n'est mis en recouvrement|plus rien [àa] payer|rien [àa] payer", text, re.I):
        solde = 0.0
    if solde is None:
        s = line_amount(text, r"Solde d.imp[ôo]t sur les revenus")
        solde = float(s) if s is not None else None
    if solde is None:
        w.append("solde (à payer / remboursé) introuvable")
    d["solde"] = round(solde) if solde is not None else None

    m = re.search(r"Date d.[ée]tablissement\s*:\s*(\d\d/\d\d/\d{4})", text)
    if not m:  # avis 2021+ : dates sans libellé en en-tête, la première est celle d'établissement
        m = re.search(r"^\s*(\d\d/\d\d/\d{4})\s*$", text, re.M)
    d["date_etablissement"] = fr_date(m.group(1)) if m else None
    m = re.search(r"rembours[ée] par virement le\s+(\d\d/\d\d/\d{4})", text)
    d["date_remboursement"] = fr_date(m.group(1)) if m else None
    m = re.search(r"date\s+limite\s+de\s+paiement\s*:?\s*(?:fix[ée]e\s+au\s*)?(\d\d/\d\d/\d{4})", text, re.I)
    d["date_limite_paiement"] = fr_date(m.group(1)) if m else None
    m = re.search(r"Taux (?:pour le foyer|du foyer|de pr[ée]l[èe]vement[^\n%]*?)[^\d\n]{0,150}?(\d{1,2},\d{1,2})\s*%", text, re.I)
    d["taux_pas"] = float(m.group(1).replace(",", ".")) if m else None
    m = re.search(r"Taux marginal d.imposition\.*\s*(\d{1,2},\d{1,2})\s*%", text)
    d["taux_marginal"] = float(m.group(1).replace(",", ".")) if m else None
    m = re.search(r"Taux moyen d.imposition\.*\s*(-?\d{1,2},\d{1,2})\s*%", text)
    if m:  # indiqué sur les avis récents
        d["taux_moyen"] = float(m.group(1).replace(",", "."))
    elif d["revenu_imposable"]:
        d["taux_moyen"] = round(100 * (impot_net or 0) / d["revenu_imposable"], 2)
    return Avis("revenu", year, d, w)


# --------------------------------------------------------------------------- taxe foncière

NUMROW = re.compile(r"[ \t]*(?:[-+]?\d+(?:,\d+)?[ \t]+)*[-+]?\d+(?:,\d+)?[ \t]*")


def _tokens(line: str) -> list[tuple[str, int]]:
    """Nombres d'une ligne avec la colonne où ils se terminent (pour aligner taux et cotisations)."""
    return [(m.group(), m.end()) for m in re.finditer(r"[-+]?\d+(?:,\d+)?", line)]


def _fon_detail(lines: list[str]) -> dict:
    """Tableau de détail : taux N-1, taux N, base, cotisations N (dernier nombre = total), N-1, …"""
    for i, line in enumerate(lines):
        toks = _tokens(line)
        if (NUMROW.fullmatch(line) and len(toks) >= 3 and len({t for t, _ in toks}) == 1
                and toks[0][0].isdigit() and i >= 1 and i + 1 < len(lines)):
            # taux de l'année : la ligne de nombres décimaux la plus proche au-dessus de la base
            rates = next((_tokens(x) for x in reversed(lines[max(0, i - 6):i])
                          if x.strip() and NUMROW.fullmatch(x) and "," in x), [])
            cot = _tokens(lines[i + 1])
            if len(cot) < 2 or not NUMROW.fullmatch(lines[i + 1]):
                continue
            d = {"base": int(toks[0][0]), "cotisations": int(cot[-1][0]), "commune": int(cot[0][0])}
            if rates:
                d["taux_commune"] = float(rates[0][0].replace(",", "."))
                for val, end in cot[1:-1]:  # TEOM : taux entre 2 et 25 %, aligné sous sa colonne
                    rate, rend = min(rates[1:], key=lambda r: abs(r[1] - end), default=(None, 0))
                    if rate and abs(rend - end) <= 3 and 2 <= float(rate.replace(",", ".")) <= 25:
                        d["teom"], d["taux_teom"] = int(val), float(rate.replace(",", "."))
            return d
    return {}


def parse_foncier(text: str) -> Avis:
    w: list[str] = []
    year = None
    for rx, delta in ((r"date\s+limite\s+de\s+paiement[^\d]{0,40}\d\d/\d\d/(\d{4})", 0),
                      (r"^\s*\d\d/\d\d/(\d{4})\s*$", 0),
                      (r"Avis d.[ée]ch[ée]ances\s+(\d{4})", -1),
                      (r"TAXES?\s+FONCI[ÈE]RES?\s+(?:DE\s+|POUR\s+)?(\d{4})", 0),
                      (r"AVIS D.IMP[ÔO]T\s+(\d{4})", 0)):
        m = re.search(rx, text, re.I | re.M)
        if m and 2000 <= int(m.group(1)) + delta <= 2100:
            year = int(m.group(1)) + delta
            break
    if year is None:
        raise ValueError("Année de la taxe foncière introuvable")
    d: dict = {"annee": year}
    montant = None
    for lab in (r"Montant de vos taxes fonci[èe]res", r"Montant de votre imp[ôo]t\s*:", r"Total [àa] payer"):
        montant = amount_after(text, lab, 1)
        if montant:
            break
    detail = _fon_detail(text.split("\n"))
    if not montant and detail:
        m = re.search(r"^\s*(\d+)\s*$\s*^\s*R[ée]f[ée]rences administratives", text, re.M)
        montant = float(m.group(1)) if m else None
    if not montant:
        w.append("montant de la taxe foncière introuvable : vérifie l'avis ou saisis-le à la main")
    d["montant"] = round(montant) if montant else None
    d.update(detail)
    if detail.get("cotisations") and d["montant"]:
        d["frais_gestion"] = d["montant"] - detail["cotisations"]
    if "teom" not in d:
        v = line_amount(text, r"Taxe d.enl[èe]vement des ordures m[ée]nag[èe]res")
        d["teom"] = v
    if "frais_gestion" not in d:
        d["frais_gestion"] = line_amount(text, r"Frais de gestion")
    a = amount_after(text, r"Acomptes mensuels d[ée]j[àa] vers[ée]s", 0)
    d["deja_preleve"] = round(a) if a is not None else 0
    solde = amount_after(text, r"Somme [àa] (?:pr[ée]lever|payer)", 3)
    d["solde"] = round(solde) if solde is not None else None
    m = re.search(r"date\s+limite\s+de\s+paiement[^\d]{0,40}(\d\d/\d\d/\d{4})", text, re.I)
    d["date_limite_paiement"] = fr_date(m.group(1)) if m else None
    m = (re.search(r"Date d.[ée]tablissement\s*:\s*(\d\d/\d\d/\d{4})", text)
         or re.search(r"^\s*(\d\d/\d\d/\d{4})\s*$", text, re.M))
    d["date_etablissement"] = fr_date(m.group(1)) if m else None
    return Avis("foncier", year, d, w)
