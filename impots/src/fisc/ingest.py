"""Import d'un PDF d'avis d'impôt."""
from __future__ import annotations

import hashlib
import os
import shutil

from .parsers import parse_pdf
from .store import Store

LABELS = {"revenu": "impôt sur le revenu", "foncier": "taxe foncière"}


def ingest_file(store: Store, path: str, filename: str | None = None) -> dict:
    name = filename or os.path.basename(path)
    with open(path, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    if store.has_document(sha):
        return {"file": name, "status": "déjà importé", "warnings": []}
    try:
        avis = parse_pdf(path)
    except Exception as exc:  # fichier illisible ou non reconnu
        return {"file": name, "status": f"erreur : {exc}", "warnings": []}
    outcome = store.put_avis(avis.kind, avis.year, avis.data)
    store.add_document(sha, name, avis.kind, avis.year)
    return {"file": name, "status": "importé", "kind": avis.kind, "label": LABELS[avis.kind],
            "year": avis.year, "outcome": outcome, "warnings": avis.warnings}


def archive(path: str) -> None:
    """Range le PDF traité dans un sous-dossier « traites » à côté de lui."""
    folder = os.path.join(os.path.dirname(path), "traites")
    os.makedirs(folder, exist_ok=True)
    dest = os.path.join(folder, os.path.basename(path))
    n = 1
    while os.path.exists(dest):
        root, ext = os.path.splitext(os.path.basename(path))
        dest = os.path.join(folder, f"{root}-{n}{ext}")
        n += 1
    shutil.move(path, dest)
