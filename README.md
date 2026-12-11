# Impots

App Home Assistant qui suit l'**impôt sur le revenu** et la **taxe foncière** du foyer à partir des avis
d'impôt PDF : on dépose un avis, les capteurs se mettent à jour.

- Lecture des avis d'impôt sur le revenu (avis 2017 à 2026 vérifiés, avant et après le prélèvement
  à la source) et des avis de taxe foncière (avis 2022 à 2026 vérifiés : montant, base, ordures ménagères,
  frais de gestion, acomptes, solde). Aucun accès à impots.gouv.fr, pas de mot de passe.
- Un avis par type et par année : redéposer un avis ne change rien, un avis rectificatif (établi plus tard)
  remplace l'initial.
- Saisie manuelle dans la page de l'App pour une année sans PDF ou pour corriger une valeur.
- Capteurs MQTT (Mosquitto) : impôt net, solde (à payer / remboursé), revenu fiscal de référence, taux moyen,
  parts, évolution sur un an, taxe foncière, total de l'année…
- Historique annuel importé dans les statistiques long terme de Home Assistant
  (`impots:revenu`, `impots:foncier`, `impots:total`, `impots:revenu_fiscal_reference`, `impots:revenu_imposable`),
  utilisable avec la carte *Statistics graph* (période : année).

## Installation

1. Le dépôt ne contient aucune donnée personnelle (les PDF sont exclus par `.gitignore`, les tests utilisent
   des avis fictifs), il peut donc rester public.
2. *Paramètres → Apps → Boutique → ⋮ → Dépôts* : ajouter `https://github.com/florianfish/Impots`.
3. Installer **Impôts**, démarrer, puis ouvrir *Impôts* dans la barre latérale.

## Utilisation

- **Page web (Ingress)** : glisser un ou plusieurs avis PDF.
- **Dossier** : déposer les PDF dans `/share/impots` (Samba ou SSH) ; ils sont lus toutes les 30 secondes
  puis rangés dans `traites/`.

Les avis se téléchargent sur impots.gouv.fr, *Espace particulier → Documents*.

## Règles de calcul

- Impôt sur le revenu rangé par **année des revenus** (l'avis 2021 porte sur les revenus 2020). Depuis 2019,
  c'est aussi l'année où l'impôt est prélevé à la source.
- *Impôt net* = total de l'impôt sur le revenu net + prélèvements sociaux de l'avis, après décote,
  réductions et crédits d'impôt. 2018 (année « blanche ») ressort donc presque à zéro grâce au crédit
  d'impôt modernisation du recouvrement.
- *Solde* : positif s'il reste à payer, négatif s'il est remboursé ; *déjà prélevé* = acomptes mensuels
  (avant 2019) ou retenue à la source ; l'avance de crédits d'impôt versée en janvier s'ajoute au solde.
- *Taux moyen* = impôt net / revenu imposable.
- *Total de l'année* N = impôt sur les revenus N + taxe foncière N.

## Développement

```
python -m pytest tests                     # avis fictifs, aucune donnée réelle
python scripts/check_real_pdfs.py DOSSIER  # contrôle sur de vrais avis (non versionnés)
```

Les avis contiennent des données fiscales personnelles : ne jamais les versionner.
