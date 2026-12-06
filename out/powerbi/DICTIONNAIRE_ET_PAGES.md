# Tableau de bord Power BI - dictionnaire et pages

Charger tous les CSV de ce dossier (encodage UTF-8). Aucune table ne contient d'identifiant ni de réponse individuelle ; les cellules de moins de 10 observations sont vides.

## Pages proposées (section 6 du chapitre 3)
1. Structure générale : bilan_objectifs, besoins_par_theme.
2. Répartition géographique : besoin_par_zone, acces_par_contexte (contexte = zone), indicateurs_par_contexte (contexte = zone).
3. Indicateurs clés : indicateurs_synthese, acces_usages.
4. Comparaison des familles : familles, familles_obstacles, segments_besoins, comparaison_methodes.
5. Filtres par métier et par zone : besoin_par_branche, besoin_par_zone, indicateurs_par_contexte.
6. Besoins prioritaires par groupe : priorite_par_contexte, besoin_x_contexte, ecarts_acces_competences, ecarts_outils_besoins, recommandations.

## Relations à créer
Aucune clé étrangère obligatoire : chaque table est agrégée. Utiliser les colonnes contexte et niveau comme segments (filtres) communs.
