"""Vérifie le parseur sur de vrais avis (non versionnés) : python scripts/check_real_pdfs.py DOSSIER"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "impots", "src"))
from fisc.parsers import parse_pdf  # noqa: E402

for path in sorted(glob.glob(os.path.join(sys.argv[1], "*.pdf"))):
    try:
        a = parse_pdf(path)
    except ValueError as exc:
        print(f"{os.path.basename(path)[:50]:50} ERREUR {exc}")
        continue
    print(f"{os.path.basename(path)[:50]:50} {a.kind:8} {a.year}  avert.: {len(a.warnings)}")
    for w in a.warnings:
        print("   !", w)
    keys = ("impot_total", "solde", "revenu_fiscal_reference", "nombre_parts", "montant", "date_limite_paiement")
    print("  ", json.dumps({k: a.data[k] for k in keys if k in a.data}, ensure_ascii=False))
