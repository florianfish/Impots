"""Publication vers Home Assistant : capteurs MQTT et historique annuel (statistiques long terme)."""
from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

log = logging.getLogger("fisc.publish")

TZ = ZoneInfo(os.environ.get("TZ", "Europe/Paris"))
PREFIX = "impots"
DEVICE = {"identifiers": ["impots_foyer"], "name": "Impôts", "manufacturer": "Impots (florianfish)"}
EUR = {"unit_of_measurement": "EUR", "device_class": "monetary"}
PCT = {"unit_of_measurement": "%"}

# uid -> (nom, options de discovery, icône)
SENSORS = {
    "impots_revenu_impot": ("Impôt sur le revenu", EUR, "mdi:cash-register"),
    "impots_revenu_solde": ("Impôt sur le revenu : solde", EUR, "mdi:cash-sync"),
    "impots_revenu_deja_preleve": ("Impôt sur le revenu : déjà prélevé", EUR, "mdi:cash-check"),
    "impots_revenu_credits": ("Impôt sur le revenu : crédits et réductions", EUR, "mdi:cash-plus"),
    "impots_revenu_evolution": ("Impôt sur le revenu : évolution", PCT, "mdi:chart-line"),
    "impots_revenu_fiscal_reference": ("Revenu fiscal de référence", EUR, "mdi:file-document-outline"),
    "impots_revenu_imposable": ("Revenu imposable", EUR, "mdi:cash"),
    "impots_revenu_taux_moyen": ("Taux moyen d'imposition", PCT, "mdi:percent"),
    "impots_revenu_taux_marginal": ("Taux marginal d'imposition", PCT, "mdi:stairs"),
    "impots_revenu_parts": ("Nombre de parts", {}, "mdi:account-group"),
    "impots_foncier_montant": ("Taxe foncière", EUR, "mdi:home-city"),
    "impots_foncier_evolution": ("Taxe foncière : évolution", PCT, "mdi:chart-line"),
    "impots_foncier_date_limite": ("Taxe foncière : date limite", {"device_class": "date"}, "mdi:calendar-alert"),
    "impots_total": ("Impôts : total de l'année", EUR, "mdi:sigma"),
}


def _evolution(new, old) -> float | None:
    if new is None or not old:
        return None
    return round(100 * (new - old) / old, 1)


def totals(avis: dict) -> dict[int, dict]:
    """Par année : impôt sur le revenu (revenus de l'année, prélevés à la source cette année-là) + taxe foncière."""
    out: dict[int, dict] = {}
    for y in sorted(set(avis["revenu"]) | set(avis["foncier"])):
        r = avis["revenu"].get(y, {}).get("impot_total")
        f = avis["foncier"].get(y, {}).get("montant")
        out[y] = {"revenu": r, "foncier": f, "total": (r or 0) + (f or 0)}
    return out


def entity_values(avis: dict) -> dict[str, dict]:
    """{uid: {'state': valeur, 'attrs': {...}}} pour les capteurs qui ont une valeur."""
    out: dict[str, dict] = {}

    def put(uid, state, attrs=None):
        if state is not None:
            out[uid] = {"state": state, "attrs": attrs or {}}

    rev = avis["revenu"]
    if rev:
        y = max(rev)
        d, prev = rev[y], rev.get(y - 1, {})
        common = {"annee_revenus": y, "annee_avis": d.get("annee_avis", y + 1)}

        def series(key):
            return {str(k): v.get(key) for k, v in rev.items() if v.get(key) is not None}

        put("impots_revenu_impot", d.get("impot_total"),
            {**common, "par_annee": series("impot_total"), "detail": d})
        solde = d.get("solde")
        sens = None if solde is None else ("remboursement" if solde < 0 else "à payer" if solde > 0 else "rien à payer")
        put("impots_revenu_solde", solde,
            {**common, "sens": sens, "avance_credits": d.get("avance_credits"),
             "date_remboursement": d.get("date_remboursement"),
             "date_limite_paiement": d.get("date_limite_paiement"), "par_annee": series("solde")})
        put("impots_revenu_deja_preleve", d.get("deja_preleve"), {**common, "par_annee": series("deja_preleve")})
        put("impots_revenu_credits", d.get("credits_impot"),
            {**common, "par_annee": series("credits_impot"), "decote": d.get("decote"),
             "reductions_impot": d.get("reductions_impot"), "avance_credits": d.get("avance_credits"),
             "reduction_sous_condition": d.get("reduction_sous_condition")})
        evo = _evolution(d.get("impot_total"), prev.get("impot_total"))
        put("impots_revenu_evolution", evo,
            {**common, "annee_precedente": prev.get("impot_total"),
             "ecart": None if evo is None else d["impot_total"] - prev["impot_total"]})
        put("impots_revenu_fiscal_reference", d.get("revenu_fiscal_reference"),
            {**common, "par_annee": series("revenu_fiscal_reference")})
        put("impots_revenu_imposable", d.get("revenu_imposable"), {**common, "par_annee": series("revenu_imposable")})
        put("impots_revenu_taux_moyen", d.get("taux_moyen"), {**common, "par_annee": series("taux_moyen")})
        put("impots_revenu_taux_marginal", d.get("taux_marginal"),
            {**common, "par_annee": series("taux_marginal")})
        put("impots_revenu_parts", d.get("nombre_parts"),
            {**common, "situation": d.get("situation"), "par_annee": series("nombre_parts")})

    fon = avis["foncier"]
    if fon:
        y = max(fon)
        d, prev = fon[y], fon.get(y - 1, {})
        par_annee = {str(k): v.get("montant") for k, v in fon.items() if v.get("montant") is not None}
        put("impots_foncier_montant", d.get("montant"),
            {"annee": y, **{k: d.get(k) for k in ("base", "cotisations", "teom", "taux_teom", "taux_commune",
                                                   "frais_gestion", "deja_preleve", "solde",
                                                   "date_limite_paiement")},
             "par_annee": par_annee})
        evo = _evolution(d.get("montant"), prev.get("montant"))
        put("impots_foncier_evolution", evo,
            {"annee": y, "annee_precedente": prev.get("montant"),
             "ecart": None if evo is None else d["montant"] - prev["montant"]})
        put("impots_foncier_date_limite", d.get("date_limite_paiement"), {"annee": y})

    tot = totals(avis)
    if tot:  # dernière année où les deux impôts sont connus, sinon la dernière année
        complete = [y for y, t in tot.items() if t["revenu"] is not None and t["foncier"] is not None]
        y = max(complete or tot)
        put("impots_total", tot[y]["total"],
            {"annee": y, **tot[y], "complet": bool(complete), "par_annee": {str(k): v for k, v in tot.items()}})
    return out


def discovery_payload(uid: str) -> dict:
    name, opts, icon = SENSORS[uid]
    base = f"{PREFIX}/{uid}"
    return {
        "name": name,
        "unique_id": uid,
        "object_id": uid,
        "default_entity_id": f"sensor.{uid}",
        "state_topic": base,
        "json_attributes_topic": f"{base}/attrs",
        "availability_topic": f"{PREFIX}/status",
        "icon": icon,
        **opts,
        "device": DEVICE,
    }


def statistics_series(avis: dict) -> list[tuple[dict, list[dict]]]:
    """Une valeur par année, au 1er janvier : montants en somme cumulée (graphe « variation » par année),
    revenu fiscal de référence en moyenne."""
    def start(y: int) -> str:
        return datetime(y, 1, 1, tzinfo=TZ).astimezone(timezone.utc).isoformat()

    sums = {
        "revenu": ("Impôt sur le revenu", {y: d.get("impot_total") for y, d in avis["revenu"].items()}),
        "foncier": ("Taxe foncière", {y: d.get("montant") for y, d in avis["foncier"].items()}),
        "total": ("Impôts (revenu + foncier)", {y: t["total"] for y, t in totals(avis).items()}),
    }
    series = []
    for key, (name, by_year) in sums.items():
        by_year = {y: v for y, v in by_year.items() if v is not None}
        if not by_year:
            continue
        total, stats = 0.0, []
        for y in sorted(by_year):
            total += by_year[y]
            stats.append({"start": start(y), "state": by_year[y], "sum": round(total, 2)})
        series.append(({"source": PREFIX, "statistic_id": f"{PREFIX}:{key}", "name": name,
                        "unit_of_measurement": "EUR", "unit_class": None, "mean_type": 0, "has_sum": True}, stats))
    for key, name in (("revenu_fiscal_reference", "Revenu fiscal de référence"),
                      ("revenu_imposable", "Revenu imposable")):
        pts = [{"start": start(y), "mean": d[key], "min": d[key], "max": d[key]}
               for y, d in sorted(avis["revenu"].items()) if d.get(key) is not None]
        if pts:
            series.append(({"source": PREFIX, "statistic_id": f"{PREFIX}:{key}", "name": name,
                            "unit_of_measurement": "EUR", "unit_class": None, "mean_type": 1,
                            "has_sum": False}, pts))
    return series


def import_statistics(series: list, token: str, url: str = "ws://supervisor/core/websocket") -> None:
    from websockets.sync.client import connect

    with connect(url, open_timeout=15, close_timeout=5) as ws:
        json.loads(ws.recv())  # auth_required
        ws.send(json.dumps({"type": "auth", "access_token": token}))
        if json.loads(ws.recv()).get("type") != "auth_ok":
            raise RuntimeError("authentification WebSocket refusée")
        for n, (meta, stats) in enumerate(series, start=1):
            ws.send(json.dumps({"id": n, "type": "recorder/import_statistics",
                                "metadata": meta, "stats": stats}))
            reply = json.loads(ws.recv())
            if not reply.get("success"):
                raise RuntimeError(f"import {meta['statistic_id']} refusé : {reply.get('error')}")


class Publisher:
    """Publie les capteurs MQTT (discovery) et, si demandé, l'historique annuel."""

    def __init__(self, store, mqtt_conf: dict | None, statistics: bool, token: str | None):
        self.store, self.mqtt_conf, self.statistics, self.token = store, mqtt_conf, statistics, token
        self.client = None
        if mqtt_conf:
            self._connect()

    def _connect(self) -> None:
        import paho.mqtt.client as mqtt

        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="impots_foyer")
        if self.mqtt_conf.get("user"):
            c.username_pw_set(self.mqtt_conf["user"], self.mqtt_conf.get("password"))
        c.will_set(f"{PREFIX}/status", "offline", retain=True)
        c.on_connect = lambda cl, ud, fl, rc, pr=None: (
            cl.subscribe("homeassistant/status"), self.publish())
        c.on_message = lambda cl, ud, msg: (
            self.publish() if msg.payload == b"online" else None)
        c.connect_async(self.mqtt_conf["host"], int(self.mqtt_conf.get("port", 1883)))
        c.loop_start()
        self.client = c

    def publish(self) -> None:
        avis = self.store.all_avis()
        if self.client:
            self._publish_mqtt(avis)
        if self.statistics and self.token:
            try:
                import_statistics(statistics_series(avis), self.token)
            except Exception:  # l'historique est un confort : on ne bloque pas le reste
                log.exception("Import de l'historique impossible")

    def _publish_mqtt(self, avis: dict) -> None:
        c = self.client
        values = entity_values(avis)
        for uid in SENSORS:
            topic = f"homeassistant/sensor/{uid}/config"
            if uid not in values:  # plus de valeur (avis supprimé) : on retire le capteur
                c.publish(topic, "", retain=True)
                continue
            payload = discovery_payload(uid)
            c.publish(topic, json.dumps(payload, ensure_ascii=False), retain=True)
            c.publish(payload["state_topic"], str(values[uid]["state"]), retain=True)
            c.publish(payload["json_attributes_topic"],
                      json.dumps(values[uid]["attrs"], ensure_ascii=False), retain=True)
        c.publish(f"{PREFIX}/status", "online", retain=True)
