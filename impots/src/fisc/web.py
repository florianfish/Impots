"""Page de dépôt des avis (Ingress), saisie manuelle et petite API."""
from __future__ import annotations

import os
import tempfile

from flask import Flask, jsonify, render_template, request

from .ingest import ingest_file
from .publish import entity_values, totals
from .store import KINDS, Store

# champs saisissables à la main (nombres sauf dates)
MANUAL_FIELDS = {
    "revenu": ("impot_total", "revenu_fiscal_reference", "revenu_imposable", "nombre_parts", "solde",
               "deja_preleve", "credits_impot", "date_remboursement"),
    "foncier": ("montant", "teom", "frais_gestion", "date_limite_paiement"),
}


def clean_manual(kind: str, raw: dict) -> dict:
    out = {}
    for key in MANUAL_FIELDS[kind]:
        v = raw.get(key)
        if v in (None, ""):
            continue
        if key.startswith("date_"):
            out[key] = str(v)[:10]
        else:
            n = float(str(v).replace(" ", "").replace(",", "."))
            out[key] = n if key == "nombre_parts" else round(n)
    return out


def create_app(store: Store, on_change) -> Flask:
    app = Flask(__name__, template_folder=os.path.join(os.path.dirname(__file__), "templates"))
    app.json.sort_keys = False
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024 * 1024

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/api/upload")
    def upload():
        results = []
        for f in request.files.getlist("files"):
            if not f.filename.lower().endswith(".pdf"):
                results.append({"file": f.filename, "status": "ignoré : ce n'est pas un PDF", "warnings": []})
                continue
            with tempfile.TemporaryDirectory() as tmp:
                path = os.path.join(tmp, "avis.pdf")
                f.save(path)
                results.append(ingest_file(store, path, filename=os.path.basename(f.filename)))
        if any(r["status"] == "importé" for r in results):
            on_change()
        return jsonify(results)

    @app.get("/api/summary")
    def summary():
        avis = store.all_avis()
        return jsonify({
            "avis": {k: {str(y): d for y, d in v.items()} for k, v in avis.items()},
            "totals": {str(y): t for y, t in totals(avis).items()},
            "sensors": {uid: v["state"] for uid, v in entity_values(avis).items()},
            "documents": store.documents(),
        })

    @app.post("/api/avis")
    def manual():
        body = request.get_json(force=True) or {}
        kind = body.get("kind")
        try:
            year = int(body.get("year"))
            if kind not in KINDS:
                raise ValueError("type inconnu")
            fields = clean_manual(kind, body)
        except (TypeError, ValueError) as exc:
            return jsonify({"status": f"erreur : {exc}"}), 400
        if not fields:
            return jsonify({"status": "erreur : aucun montant saisi"}), 400
        data = {**store.all_avis()[kind].get(year, {}), **fields}
        data.pop("source", None)
        if kind == "revenu":
            data.setdefault("annee_revenus", year)
            data.setdefault("annee_avis", year + 1)
            if "impot_total" in fields:
                data["impot_revenu"] = fields["impot_total"] - (data.get("prelevements_sociaux") or 0)
            if data.get("revenu_imposable"):
                data["taux_moyen"] = round(100 * (data.get("impot_revenu") or 0) / data["revenu_imposable"], 2)
        else:
            data.setdefault("annee", year)
        outcome = store.put_avis(kind, year, data, source="manuel")
        on_change()
        return jsonify({"status": "ok", "outcome": outcome})

    @app.delete("/api/avis/<kind>/<int:year>")
    def delete(kind, year):
        if not store.delete_avis(kind, year):
            return jsonify({"status": "introuvable"}), 404
        on_change()
        return jsonify({"status": "ok"})

    @app.post("/api/republish")
    def republish():
        on_change()
        return jsonify({"status": "ok"})

    return app
