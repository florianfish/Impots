import io

from fixtures import FONCIER_2025, REVENU_2017, REVENU_2020
from fisc import publish, web
from fisc.parsers import parse_text
from fisc.store import Store


def make_store():
    s = Store(":memory:")
    for text in (REVENU_2017, REVENU_2020, FONCIER_2025):
        a = parse_text(text)
        s.put_avis(a.kind, a.year, a.data)
    return s


def test_avis_rectificatif_et_ancien():
    s = make_store()
    a = parse_text(REVENU_2020)
    newer = {**a.data, "impot_total": 150, "date_etablissement": "2021-11-02"}
    assert s.put_avis("revenu", 2020, newer) == "remplacé"
    assert s.put_avis("revenu", 2020, a.data) == "ignoré"  # l'avis initial ne remplace pas le rectificatif
    assert s.all_avis()["revenu"][2020]["impot_total"] == 150


def test_capteurs():
    v = publish.entity_values(make_store().all_avis())
    assert v["impots_revenu_impot"]["state"] == 102
    assert v["impots_revenu_impot"]["attrs"]["par_annee"] == {"2017": 1500, "2020": 102}
    assert v["impots_revenu_solde"]["state"] == -1000
    assert v["impots_revenu_solde"]["attrs"]["sens"] == "remboursement"
    assert v["impots_revenu_parts"]["state"] == 2.5
    assert "impots_revenu_evolution" not in v  # pas d'avis 2019 pour comparer
    assert v["impots_foncier_montant"]["state"] == 1234
    assert v["impots_foncier_date_limite"]["state"] == "2025-10-15"
    assert v["impots_total"]["state"] == 1234 and v["impots_total"]["attrs"]["annee"] == 2025
    assert v["impots_total"]["attrs"]["complet"] is False
    p = publish.discovery_payload("impots_revenu_impot")
    assert p["unit_of_measurement"] == "EUR" and p["device_class"] == "monetary"


def test_evolution():
    s = make_store()
    s.put_avis("revenu", 2019, {"impot_total": 204})
    v = publish.entity_values(s.all_avis())
    assert v["impots_revenu_evolution"]["state"] == -50.0
    assert v["impots_revenu_evolution"]["attrs"]["ecart"] == -102


def test_total_derniere_annee_complete():
    s = make_store()
    s.put_avis("revenu", 2025, {"impot_total": 1500})
    s.put_avis("foncier", 2026, {"montant": 1300})  # impôt sur les revenus 2026 pas encore connu
    t = publish.entity_values(s.all_avis())["impots_total"]
    assert (t["state"], t["attrs"]["annee"], t["attrs"]["complet"]) == (2734, 2025, True)


def test_statistiques_annuelles():
    series = {m["statistic_id"]: (m, s) for m, s in publish.statistics_series(make_store().all_avis())}
    meta, rev = series["impots:revenu"]
    assert [p["sum"] for p in rev] == [1500, 1602] and meta["has_sum"]
    assert rev[0]["start"] == "2016-12-31T23:00:00+00:00"  # 1er janvier 2017, heure de Paris
    assert [p["sum"] for p in series["impots:total"][1]] == [1500, 1602, 2836]
    meta, rfr = series["impots:revenu_fiscal_reference"]
    assert meta["mean_type"] == 1 and [p["mean"] for p in rfr] == [20000, 40016]


def test_web(monkeypatch):
    s = Store(":memory:")
    calls = []
    monkeypatch.setattr("fisc.ingest.parse_pdf", lambda path: parse_text(REVENU_2020))
    client = web.create_app(s, lambda: calls.append(1)).test_client()
    data = {"files": [(io.BytesIO(b"%PDF-1 un"), "avis.pdf"), (io.BytesIO(b"x"), "notes.txt")]}
    res = client.post("/api/upload", data=data, content_type="multipart/form-data").get_json()
    assert res[0]["status"] == "importé" and res[0]["year"] == 2020 and res[0]["outcome"] == "nouveau"
    assert res[1]["status"].startswith("ignoré")
    again = client.post("/api/upload", data={"files": [(io.BytesIO(b"%PDF-1 un"), "avis.pdf")]},
                        content_type="multipart/form-data").get_json()
    assert again[0]["status"] == "déjà importé"

    r = client.post("/api/avis", json={"kind": "foncier", "year": "2024", "montant": "1 100,00", "teom": ""})
    assert r.status_code == 200
    r = client.post("/api/avis", json={"kind": "revenu", "year": 2021, "impot_total": "900",
                                       "revenu_imposable": "45000"})
    assert r.status_code == 200
    assert client.post("/api/avis", json={"kind": "revenu", "year": 2022}).status_code == 400

    summary = client.get("/api/summary").get_json()
    assert summary["avis"]["foncier"]["2024"]["montant"] == 1100
    assert summary["avis"]["revenu"]["2021"]["taux_moyen"] == 2.0
    assert summary["avis"]["revenu"]["2021"]["source"] == "manuel"
    assert summary["sensors"]["impots_revenu_evolution"] == round(100 * (900 - 102) / 102, 1)
    assert client.delete("/api/avis/foncier/2024").status_code == 200
    assert client.delete("/api/avis/foncier/2024").status_code == 404
    assert client.get("/").status_code == 200
    assert len(calls) == 4
