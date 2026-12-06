# Pipeline de traitement — besoins numériques déclarés des artisans (Côte d'Ivoire)

## Lancer (une seule commande)
    pip install -r requirements.txt
    python run_all.py --input base_analyse.xlsx --outdir sorties --perm 999 --boot 999

## Étapes
1. **Contrôle et recodage** : audit de la base (doublons, identifiants, mineurs exclus), recodage des modalités (« ne sait pas » = manquant), valeurs manquantes décrites par variable.
2. **Indicateurs** : niveau moyen N, proportion élevée H, urgence U, insatisfaction D, priorité P, importance I, satisfaction S, indice d'opportunité O (0 à 200) ; neuf indicateurs individuels (0 à 100) avec test de sensibilité aux pondérations.
3. **Tests** : Friedman + W de Kendall, Q de Cochran (indicatif) et permutation à somme fixée, Wilcoxon apparié, Kruskal-Wallis, permutations multivariées, Benjamini–Hochberg, modèle linéaire, erreurs robustes par grappe (régions), bootstrap par régions.
4. **Réduction de dimension** : corrélations polychoriques, KMO, Bartlett (aucune réduction si KMO < 0,6).
5. **Segmentation des domaines** : Ward (principale), liaisons moyenne/complète, k-moyennes, k-médoïdes ; silhouette, permutation, Jaccard, ARI, Gap, contrôle positif simulé.
6. **Classification des répondants** (`classification_repondants.py`) : distance de Gower + PAM sur les 11 niveaux et 11 priorités, k = 2 à 5 ; bootstrap par régions (100), permutation (49), croisement avec zone, milieu, genre.
7. **Sorties** : `resultats_besoins.xlsx`, `rapport_pipeline.md`, `synthese.json`, `donnees_propres.csv`, `figures/`, `powerbi/*.csv` (cellules < 10 masquées), `classification_repondants/*.csv`.

## Reproductibilité
Graines fixes (2026) ; versions dans `requirements.txt`. La base brute n'est pas incluse : elle contient des données personnelles.
Règle de décision de la segmentation : retenue si p de permutation < 0,05, Jaccard minimal ≥ 0,6 et silhouette ≥ 0,5.
