# Impôts

Dépose tes avis d'impôt PDF (**impôt sur le revenu** ou **taxe foncière**) : l'App les lit et met à jour
les capteurs. Un avis déjà connu est ignoré ; un avis rectificatif remplace l'avis initial de la même année.

## Déposer un avis

- Dans l'App (menu *Impôts*) : glisser les PDF sur la zone prévue.
- Ou dans le dossier `/share/impots` : les PDF y sont lus automatiquement puis rangés dans `traites/`.
- Pas de PDF ? Utilise la *saisie manuelle* de la page : seuls les champs remplis sont enregistrés.

## Capteurs créés (MQTT)

Impôt sur le revenu (dernière année de revenus connue) :

| Capteur | Contenu |
|---|---|
| `sensor.impots_revenu_impot` | impôt net (attribut `par_annee`, `detail` = toutes les valeurs de l'avis) |
| `sensor.impots_revenu_solde` | solde : positif à payer, négatif remboursé (attributs `sens`, `avance_credits`, `date_remboursement`, `date_limite_paiement`) |
| `sensor.impots_revenu_deja_preleve` | acomptes ou retenue à la source |
| `sensor.impots_revenu_credits` | crédits et réductions d'impôt (attributs `reductions_impot`, `avance_credits`, `decote`) |
| `sensor.impots_revenu_evolution` | évolution de l'impôt net sur un an, en % (attribut `ecart` en €) |
| `sensor.impots_revenu_fiscal_reference` | revenu fiscal de référence |
| `sensor.impots_revenu_imposable` | revenu imposable |
| `sensor.impots_revenu_taux_moyen` | impôt net / revenu imposable, en % |
| `sensor.impots_revenu_taux_marginal` | taux marginal d'imposition (avis récents) |
| `sensor.impots_revenu_parts` | nombre de parts (attribut `situation`) |

Taxe foncière (dernière année connue) : `sensor.impots_foncier_montant` (attributs `base`, `teom`, `frais_gestion`,
`deja_preleve`, `solde`, `par_annee`), `sensor.impots_foncier_evolution`,
`sensor.impots_foncier_date_limite`.

Total : `sensor.impots_total` (impôt sur les revenus de l'année + taxe foncière de l'année, pour la dernière année
où les deux sont connus ; attribut `par_annee`).

## Historique

Si l'option `statistics_history` est active, l'App importe une valeur par année dans les statistiques long terme :
`impots:revenu`, `impots:foncier`, `impots:total` (carte *Statistics graph*, période *année*, statistique
*variation*) et `impots:revenu_fiscal_reference`, `impots:revenu_imposable` (statistique *moyenne*).

## Options

| Option | Rôle |
|---|---|
| `watch_folder` | Dossier surveillé (par défaut `/share/impots`) |
| `statistics_history` | Importer l'historique annuel dans les statistiques |

Les PDF déposés dans la page web ne sont pas conservés : seules les valeurs extraites sont stockées
dans la base de l'App.
