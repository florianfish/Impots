import pytest

from fixtures import FONCIER_2025, REVENU_2017, REVENU_2020, REVENU_2025
from fisc.parsers import parse_text


def test_avis_avant_prelevement_a_la_source():
    a = parse_text(REVENU_2017)
    assert (a.kind, a.year, a.warnings) == ("revenu", 2017, [])
    d = a.data
    assert d["annee_avis"] == 2018
    assert d["revenu_fiscal_reference"] == 20000 and d["revenu_imposable"] == 20000
    assert d["impot_total"] == 1500 and d["impot_bareme"] == 1500 and d["credits_impot"] == 0
    assert d["deja_preleve"] == 1000 and d["solde"] == 500
    assert d["nombre_parts"] == 1.0 and d["situation"] == "C"
    assert d["date_etablissement"] == "2018-08-07"
    assert d["taux_pas"] == 7.5 and d["taux_moyen"] == 7.5


def test_avis_prelevement_a_la_source_avec_remboursement():
    a = parse_text(REVENU_2020)
    assert (a.kind, a.year, a.warnings) == ("revenu", 2020, [])
    d = a.data
    assert d["revenu_fiscal_reference"] == 40016
    assert d["impot_bareme"] == 1600 and d["decote"] == 500
    assert d["impot_avant_credits"] == 1102 and d["impot_total"] == 102 and d["credits_impot"] == 1000
    assert d["deja_preleve"] == 1102 and d["solde"] == -1000
    assert d["nombre_parts"] == 2.5 and d["situation"] == "O"
    assert d["date_etablissement"] == "2021-07-08" and d["date_remboursement"] == "2021-07-20"


def test_taxe_fonciere():
    a = parse_text(FONCIER_2025)
    assert (a.kind, a.year, a.warnings) == ("foncier", 2025, [])
    d = a.data
    assert d["montant"] == 1234 and d["cotisations"] == 1150 and d["frais_gestion"] == 84
    assert d["base"] == 2200 and d["commune"] == 880 and d["taux_commune"] == 40.0
    assert d["teom"] == 220 and d["taux_teom"] == 10.0
    assert d["deja_preleve"] == 1000 and d["solde"] == 234
    assert d["date_limite_paiement"] == "2025-10-15" and d["date_etablissement"] == "2025-08-28"


def test_document_inconnu():
    with pytest.raises(ValueError):
        parse_text("Relevé de compte bancaire")


def test_avis_recent_avance_et_reductions():
    a = parse_text(REVENU_2025)
    assert (a.kind, a.year, a.warnings) == ("revenu", 2025, [])
    d = a.data
    assert d["impot_total"] == 1500 and d["reductions_impot"] == 100
    assert d["credits_impot"] == 400  # 300 de crédits + 100 de réductions
    assert d["deja_preleve"] == 1540 and d["avance_credits"] == 240 and d["solde"] == 200
    assert d["taux_moyen"] == 3.0 and d["taux_marginal"] == 11.0
    assert d["nombre_parts"] == 2.5 and d["situation"] == "M"
    assert d["date_etablissement"] == "2026-07-10" and d["date_limite_paiement"] == "2026-09-15"
