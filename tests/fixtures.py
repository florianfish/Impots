"""Avis fictifs (personnes et montants inventés) reproduisant la mise en page des vrais avis."""

# Avis avant le prélèvement à la source (acomptes mensuels)
REVENU_2017 = """\
                                   DIRECTION GÉNÉRALE DES FINANCES PUBLIQUES
                                   AVIS D’IMPÔT 2018
                                   IMPÔT SUR LES REVENUS
                                   de l'année 2017
        Pour vos démarches,                                        M EXEMPLE ALICE
                               Vos références                                               Votre situation
         Pour accéder à votre espace particulier                 MONTANT RESTANT À PRÉLEVER                                     500,00 €
         Numéro fiscal (C) :          00 00 000 000 000                     ________________________
         Revenu fiscal de référence :                20 000      Montant de votre impôt sur le revenu                          1 500,00 €
                                                                 Acomptes mensuels versés                                      1 000,00 €
         Date d'établissement :               07/08/2018
Détail des revenus                                                                                 Déclar. 1                                                           Total
Total des salaires et assimilés 2................................................                    22222
Déduction 10% ou frais réels.....................................................                  -  2222
Salaires, pensions, rentes nets..................................................                    20000                                                             20000
Revenu brut global..................................................................                                                                                   20000
Revenu imposable...................................................................                                                                                    20000
Impôt sur les revenus soumis au barème 14                                                                                                                              1500
Impôt sur le revenu net avant corrections............................                                                                                               1500
Total de l'impôt sur le revenu net...............................................                                                                                   1500
TOTAL DE VOTRE IMPOSITION NETTE A RECOUVRER.....                                                                                                                       1500
Revenu fiscal de référence 25..................................................                                                                                        20000
 SITUATION    CAS           ENFANTS MINEURS OU    DONT ENFANTS       ENFANTS MINEURS OU    DONT ENFANTS   ENFANTS MAJEURS      ENFANTS   PERSONNES RECUEILLIES   NOMBRE
 DU FOYER     PARTICULIER   HANDICAPÉS            HANDICAPÉS         HANDICAPÉS            HANDICAPÉS     CÉLIBATAIRES         MARIÉS    HANDICAPÉES             DE PARTS

  C                                                                                                                                                              1.0
Taux pour le foyer                                                                          7,50%
"""

# Avis récent (prélèvement à la source, remboursement, libellés d'en-tête absents)
REVENU_2020 = """\
                            Impôt sur les revenus de 2020
                 :                                             EXEMPLE ALICE
Déclarant 1 (C) :           00 00 000 000 000                  OU EXEMPLE BOB
                     000 00 00 0000000000 0 A
                                          011                             Somme qui vous est remboursée
                                   08/07/2021
                                   31/07/2021                                                         1 000,00 €
                                                Vous n'avez plus rien à payer au titre des revenus de 2020.
                                                Vous serez remboursé par virement le 20/07/2021
                                                                                                              40 016
                                                                                                                2,50
                 O
                 1                                                                                                   2,50
Détail des revenus                                                           Déclar. 1    Déclar. 2                                 Total
Salaires..................................................................     25000        19445
Déduction 10% ou frais réels.................................                -  2500      -  1945
Salaires, pensions, rentes nets..............................                  22500        17500                               40000
Revenu brut global..............................................                                                                40000
Revenu imposable...............................................                                                                 40000
Revenus au taux forfaitaire....................................                    Taux     12,8%         Montant                  13
Impôt sur les revenus soumis au barème 14                                                                                           1600
Décote....................................................................                                              -            500
Impôt proportionnel................................................                                                      +             2
Impôt total avant crédits d'impôt........................                                                   1102
Montant du crédit d'impôt calculé...........................                                                            -            400
Montant du crédit d'impôt calculé...........................                                                            -   600
Total de l'impôt sur le revenu net...........................                                                                102
Impôt sur le revenu 2020 dû 53:                                                                                                       102
Retenue à la source prélevée en 2020 par vos verseurs de revenus :                                                     -            1102
Solde d'impôt sur les revenus 2020 :.................                                                                  -            1000
Revenu fiscal de référence 25..............................                                                             40016
"""

FONCIER_2025 = """\
                                   DIRECTION GÉNÉRALE DES FINANCES PUBLIQUES
                                   AVIS D’IMPÔT 2025
                                   TAXES FONCIÈRES
        M EXEMPLE ALICE
         Montant de votre impôt :                                   1 234,00 €
         Date limite de paiement :                                  15/10/2025
         Date d’établissement :               28/08/2025
Taxe d'enlèvement des ordures ménagères ............                         150
Frais de gestion de la fiscalité directe locale .....                         80
"""
