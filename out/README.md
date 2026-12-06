# Pipeline - modélisation et segmentation des besoins numériques des artisans

## Lancer
    python3 pipeline_besoins.py --input artisans_besoins.xlsx --outdir outputs --perm 999 --boot 999
Dépendances : pandas, numpy, scipy, scikit-learn, matplotlib, xlsxwriter, openpyxl.

## Sorties (outputs/)
- resultats_besoins.xlsx : audit, fiche des besoins, Friedman, Cochran, Wilcoxon, structure polychorique, segmentation, effets de contexte, sensibilité, témoin positif.
- rapport_pipeline.md : synthèse automatique ; synthese.json : résultats chiffrés.
- donnees_propres.csv : base recodée (sans variables identifiantes brutes autres que l'identifiant d'origine).
- powerbi/*.csv : tables agrégées (cellules < 10 masquées) à charger dans Power BI.
- figures/*.png : figures 1 à 19.
- powerbi/DICTIONNAIRE_ET_PAGES.md : pages proposées du tableau de bord.

## Règle de décision (segmentation des besoins)
Retenue seulement si p de permutation < 0,05, Jaccard minimal >= 0,6 et silhouette >= 0,5. Cellules < 10 masquées.
