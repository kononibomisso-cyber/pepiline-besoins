# Rapport automatique du pipeline (modélisation et segmentation des besoins)

Base : 2081 lignes, 129 colonnes. Base d'analyse (18 ans et plus) : 2058 artisans. Unité d'analyse : le besoin (11 domaines).

## 1. Contrôle initial

- Identifiants uniques : 2081 pour 2081 lignes (0 lignes partagent un identifiant) ; lignes identiques hors identifiant : 0.
- Consentement refusé : 0 ; mineurs écartés : 23 (dont 0 déclarant plus de 10 ans d'activité) ; état de date_enquete : colonne absente (date non utilisée dans les analyses).
- Répondants sans exactement trois priorités : 5.
- Besoin faible ou nul déclaré très urgent : 1039 cas (sur 11 besoins × répondants) ; besoin très élevé déclaré satisfait : 63 cas.
- Valeurs manquantes par besoin (niveau : « ne sait pas / ne peut pas évaluer »; urgence : « ne sait pas »; satisfaction : « non concerné / ne sait pas ») : niveau 87-115, urgence 205-242, satisfaction 114-144.

## 2. Modèle de comparaison des besoins

- Test de Friedman sur les niveaux de besoin (n = 1246 cas complets) : chi2 = 409.3, ddl = 10, p = 9.8e-82 ; W de Kendall = 0.0328 (faible différenciation globale des rangs dans cet échantillon; ce résultat ne démontre pas une équivalence des besoins).
- Q de Cochran sur les priorités (n = 2058) : Q = 246.6, ddl = 10, p = 2.8e-47.
- Niveau moyen de besoin : de 2.13 (Information) à 2.68 (Compétences) sur 0-4.
- Indice d'opportunité : premier = Compétences (105.0), dernier = Information (74.5).
- Intervalles de rang (IC95 bootstrap) : Équipements 1-2 ; Connexion 5-6 ; Compétences 1-2 ; Communication 3-4 ; Clientèle 3-4 ; Commandes 7-7 ; Gestion 9-11 ; Paiements 8-11 ; Information 9-11 ; Sécurité 5-6 ; Livraison 8-9.

## 3. Structure entre besoins (4.3)

- besoins : corrélation polychorique moyenne = 0.015, KMO = 0.489, Bartlett p < 0,0001 -> structure latente non démontrée.
- urgence : corrélation polychorique moyenne = 0.006, KMO = 0.493, Bartlett p = 0.0005 -> structure latente non démontrée.
- satisfaction : corrélation polychorique moyenne = 0.02, KMO = 0.515, Bartlett p < 0,0001 -> structure latente non démontrée.

## 4. Segmentation des besoins (4.4-4.5)

- k retenu : 2 (silhouette = 0.453 ; silhouettes par k : k=2: 0.453, k=3: 0.385, k=4: 0.359).
- Test de permutation des besoins à l'intérieur de chaque répondant (999 permutations) : p silhouette = 0.034 ; p étendue des niveaux moyens = 0.001.
- Stabilité bootstrap (999 rééchantillonnages) : Jaccard moyen par segment = 0.88, 0.90 ; k identique dans 89.5 % des rééchantillons.
- Segment 1 : Gestion, Paiements, Information, Livraison.
- Segment 2 : Équipements, Connexion, Compétences, Communication, Clientèle, Commandes, Sécurité.
- **Décision : aucune segmentation n'est retenue.**

## 5. Effets du contexte (4.5)

- branche : T = 98.4, part de variance expliquée = 0.41 %, p de permutation = 0.198, p corrigé BH = 0.247.
- zone : T = 364.7, part de variance expliquée = 1.51 %, p de permutation = 0.001, p corrigé BH = 0.005.
- milieu : T = 35.8, part de variance expliquée = 0.15 %, p de permutation = 0.098, p corrigé BH = 0.213.
- genre : T = 17.7, part de variance expliquée = 0.07 %, p de permutation = 0.149, p corrigé BH = 0.213.
- age : T = 75.9, part de variance expliquée = 0.31 %, p de permutation = 0.117, p corrigé BH = 0.213.
- formel : T = 48.1, part de variance expliquée = 0.20 %, p de permutation = 0.141, p corrigé BH = 0.213.
- instruction : T = 102.4, part de variance expliquée = 0.42 %, p de permutation = 0.003, p corrigé BH = 0.010.
- taille : T = 46.5, part de variance expliquée = 0.19 %, p de permutation = 0.575, p corrigé BH = 0.639.
- anciennete : T = 21.4, part de variance expliquée = 0.09 %, p de permutation = 0.971, p corrigé BH = 0.971.
- aisance : T = 115.4, part de variance expliquée = 0.48 %, p de permutation = 0.001, p corrigé BH = 0.005.
- Kruskal-Wallis facteur × besoin : 99 tests, 5 significatifs après correction BH ; epsilon² maximal = 0.096.

## 6. Sensibilité

- principal : n = 2058, k = 2, silhouette = 0.453.
- cas complets : n = 189, k = 3, silhouette = 0.397.
- liaison average : n = 2058, k = 2, silhouette = 0.435.
- liaison complete : n = 2058, k = 2, silhouette = 0.453.

## 7. Contrôle positif (données synthétiques à 3 groupes de besoins connus)

- k retrouvé = 3, silhouette = 0.960, p = 0.005, Jaccard minimal = 1.00, indice de Rand ajusté contre la vérité = 1.00.
- La méthode détecte donc une structure de besoins quand elle existe.

## 8. Accès, équipements et usages (objectif 1)

- Mode d'accès à Internet : Données mobiles personnelles 60.1 % ; Wi-Fi personnel ou professionnel 19.7 % ; Connexion partagée / empruntée 11.9 % ; Pas d'accès habituel à Internet 3.7 % ; Cybercafé ou espace public 3.4 % ; Autre 1.2 %.
- Fréquence d'usage d'Internet : Tous les jours 39.1 % ; Plusieurs fois par semaine 28.8 % ; Environ une fois par semaine 14.6 % ; Quelques fois par mois 8.7 % ; Rarement 5.2 % ; Jamais 3.5 %.
- Aisance avec le numérique : Moyennement à l'aise 27.3 % ; Assez à l'aise 26.1 % ; Peu à l'aise 20.6 % ; Très à l'aise 13.6 % ; Pas du tout à l'aise 9.1 % ; Ne sait pas 3.3 %.
- Souhait de formation ou d'accompagnement : Oui 72.6 % ; Non 14.6 % ; Pas encore décidé 12.8 %.

## 9. Indicateurs standardisés par répondant, 0-100 (objectif 4)

- Équipement : moyenne 32.8 (IC95 32.0-33.6), médiane 25.0, n = 2058.
- Usage d’Internet : moyenne 75.4 (IC95 74.3-76.6), médiane 80.0, n = 2058.
- Aisance autoévaluée : moyenne 53.7 (IC95 52.4-54.9), médiane 50.0, n = 1990.
- Usages : moyenne 33.7 (IC95 32.9-34.4), médiane 28.6, n = 2058.
- Contraintes : moyenne 21.8 (IC95 21.4-22.4), médiane 18.2, n = 2058.
- Besoins déclarés : moyenne 60.3 (IC95 59.9-60.7), médiane 61.1, n = 2058.
- Urgence : moyenne 56.0 (IC95 55.4-56.8), médiane 55.6, n = 2057.
- Insatisfaction : moyenne 62.5 (IC95 61.8-63.2), médiane 63.6, n = 2058.
- Accompagnement : moyenne 45.1 (IC95 44.3-46.0), médiane 50.0, n = 2058.

## 10. Dimensions des besoins (objectif 2)

- Indicateurs de situation (n = 1989) : corrélation absolue moyenne = 0.081, maximale = 0.285, KMO = 0.649, Bartlett p = 0, valeurs propres > 1 : 3 -> structure en dimensions justifiée.
- H1 : corrélation de Spearman entre équipement et besoins déclarés = -0.099 (p = 6.95e-06) ; part de variance partagée = 0.98 %.
- H1 : corrélation de Spearman entre équipement et urgence = -0.01 (p = 0.651) ; part de variance partagée = 0.01 %.
- H1 : corrélation de Spearman entre équipement et insatisfaction = -0.012 (p = 0.579) ; part de variance partagée = 0.01 %.
- H1 : corrélation de Spearman entre équipement et accompagnement = -0.094 (p = 1.8e-05) ; part de variance partagée = 0.89 %.

## 11. Écarts entre accès, compétences et usages (objectif 3 du chapitre 3)

- Équipés (smartphone, ordinateur ou tablette) mais peu ou pas à l'aise : 29.6 % (IC95 27.5-31.7, n = 536 sur 1811).
- Internet au moins plusieurs fois par semaine mais peu ou pas à l'aise : 27.2 % (IC95 24.9-29.6, n = 368 sur 1353).
- Utilisateurs d'au moins un outil, peu satisfaits en sécurité : 62.5 % (IC95 60.3-64.7, n = 1162 sur 1858).
- Utilisateurs d'au moins un outil, peu satisfaits en gestion : 60.3 % (IC95 58.1-62.5, n = 1114 sur 1847).
- Utilisateurs d'au moins un outil souhaitant un accompagnement : 72.5 % (IC95 70.5-74.4, n = 1433 sur 1976).
- WhatsApp / Communication : parmi les utilisateurs (n = 1235), 54.7 % ont un besoin élevé et 64.2 % sont peu satisfaits ; non-utilisateurs : 59.2 % de besoin élevé.
- Réseaux sociaux / Communication : parmi les utilisateurs (n = 942), 56.1 % ont un besoin élevé et 62.7 % sont peu satisfaits ; non-utilisateurs : 56.1 % de besoin élevé.
- Paiement mobile / Paiements : parmi les utilisateurs (n = 754), 41.9 % ont un besoin élevé et 61.8 % sont peu satisfaits ; non-utilisateurs : 40.6 % de besoin élevé.
- Plateforme / Commandes : parmi les utilisateurs (n = 389), 50.6 % ont un besoin élevé et 60.4 % sont peu satisfaits ; non-utilisateurs : 49.0 % de besoin élevé.
- Outil numérique de gestion / Gestion : parmi les utilisateurs (n = 326), 42.0 % ont un besoin élevé et 66.0 % sont peu satisfaits ; non-utilisateurs : 39.0 % de besoin élevé.
- Services publics / Information : parmi les utilisateurs (n = 300), 37.7 % ont un besoin élevé et 60.3 % sont peu satisfaits ; non-utilisateurs : 39.7 % de besoin élevé.

## 12. Facteurs associés (objectif 5)

- 81 tests facteur × indicateur ; 16 significatifs après correction de Benjamini-Hochberg ; taille d'effet maximale = 0.127.
  - zone × Usages : statistique = 261.82, taille d'effet = 0.1273, p corrigé = 1.3e-52.
  - zone × Équipement : statistique = 140.5, taille d'effet = 0.0683, p corrigé = 5.66e-27.
  - zone × Aisance autoévaluée : statistique = 132.21, taille d'effet = 0.0665, p corrigé = 2.18e-25.
  - zone × Usage d’Internet : statistique = 106.55, taille d'effet = 0.0518, p corrigé = 4.38e-20.
  - zone × Besoins déclarés : statistique = 106.12, taille d'effet = 0.0516, p corrigé = 4.38e-20.
  - zone × Accompagnement : statistique = 58.86, taille d'effet = 0.0286, p corrigé = 2.82e-10.
  - zone × Contraintes : statistique = 57.47, taille d'effet = 0.0279, p corrigé = 4.69e-10.
  - instruction × Usages : statistique = 0.127, taille d'effet = 0.127, p corrigé = 2.98e-07.
  - instruction × Usage d’Internet : statistique = 0.102, taille d'effet = 0.102, p corrigé = 6.78e-05.
  - instruction × Contraintes : statistique = -0.101, taille d'effet = 0.101, p corrigé = 7.63e-05.
- Modèle linéaire du niveau de besoin (n = 2056) : R² = 0.0723, R² ajusté = 0.0538, F = 3.92, p = 4.74e-15.
- Accès antérieur à une formation numérique : variable absente du questionnaire, donc non évaluable.

## 13. Familles de besoins et comparaison de méthodes (objectif 6)

- Famille 1 « Besoins de usages commerciaux, services et protection » : Gestion, Paiements, Information, Livraison ; niveau moyen 2.18, urgent 56.4 %, insatisfait 60.5 %, priorité 21.5 % ; besoin dominant : Livraison.
- Famille 2 « Besoins d'accès et équipement » : Équipements, Connexion, Compétences, Communication, Clientèle, Commandes, Sécurité ; niveau moyen 2.54, urgent 55.9 %, insatisfait 63.7 %, priorité 30.5 % ; besoin dominant : Compétences.
- ward, k = 2 : silhouette 0.453, ARI vs Ward 1.0.
- ward, k = 3 : silhouette 0.385, ARI vs Ward 1.0.
- ward, k = 4 : silhouette 0.359, ARI vs Ward 1.0.
- average, k = 2 : silhouette 0.435, ARI vs Ward 0.344.
- average, k = 3 : silhouette 0.399, ARI vs Ward 0.593.
- average, k = 4 : silhouette 0.359, ARI vs Ward 1.0.
- complete, k = 2 : silhouette 0.453, ARI vs Ward 1.0.
- complete, k = 3 : silhouette 0.385, ARI vs Ward 1.0.
- complete, k = 4 : silhouette 0.359, ARI vs Ward 1.0.
- k-means, k = 2 : silhouette 0.476, ARI vs Ward 0.636.
- PAM (k-médoïdes), k = 2 : silhouette 0.476, ARI vs Ward 0.636.
- k-means, k = 3 : silhouette 0.385, ARI vs Ward 1.0.
- PAM (k-médoïdes), k = 3 : silhouette 0.421, ARI vs Ward 0.543.
- k-means, k = 4 : silhouette 0.359, ARI vs Ward 1.0.
- PAM (k-médoïdes), k = 4 : silhouette 0.359, ARI vs Ward 1.0.

## 14. Qualité et stabilité (objectif 7)

- Réplication par moitiés aléatoires (200 tirages) : ARI moyen entre moitiés = 0.60 (minimum 0.13) ; k identique dans 80 % des tirages.
- Exclusion d'un groupe (branche ou zone) : ARI minimal contre la partition de référence = 0.13, moyen = 0.81.
- Ces vérifications sont internes. Une validation externe exige un nouvel échantillon.

## 15. Recommandations prudentes (objectif 8)

- 3.1 Accès et équipement : 89 % des artisans disposent d'un smartphone et 17 % d'un ordinateur ; 21 % jugent le coût de la connexion fortement limitant ; l'insatisfaction sur la connexion est de 61 % en milieu rural contre 59 % en milieu urbain. -> Étudier des appuis à l'équipement et à la connexion adaptés aux métiers, en testant d'abord le coût de la connexion et en distinguant milieux rural et urbain. Limite : Aucun coût ni effet d'un dispositif n'est mesuré ici.
- 3.2 Compétences : 30 % se déclarent peu ou pas à l'aise avec le numérique ; sujets de formation les plus cités : promotion et visibilité en ligne (33 %), communication et réseaux sociaux (30 %), vente en ligne et commandes (29 %). -> Proposer des formations pratiques liées aux métiers, centrées sur les sujets les plus cités, avec un suivi après la formation. Limite : Les compétences sont déclarées et non testées.
- 3.3 Usages professionnels : Les trois besoins au plus fort indice d'opportunité sont compétences, équipements, clientèle. Outils les plus utilisés : WhatsApp (66 %), réseaux sociaux (50 %), paiement mobile / mobile money (41 %). -> Examiner des outils simples sur ces thèmes (compétences, équipements, clientèle) avant d'élargir l'offre. Limite : Les rangs des besoins se recouvrent en partie (voir intervalles de rang).
- 3.4 Accompagnement : 73 % souhaitent une formation ou un accompagnement ; appuis publics les plus cités : formation pratique (76 %), aide à l’équipement (34 %), conseil / accompagnement personnalisé (33 %). -> S'appuyer sur les chambres de métiers et organisations professionnelles pour des points d'assistance de proximité et des diagnostics individuels ou collectifs. Limite : La faisabilité institutionnelle n'est pas évaluée.
- 3.5 Gouvernance des données : Sécurité et protection des données : rang 6 sur 11 pour l'opportunité ; confiance ou crainte des arnaques citée par 20 % des artisans. -> Actualiser régulièrement les données, les utiliser sous forme agrégée et ne pas considérer les familles de besoins comme permanentes. Limite : Enquête transversale : les besoins peuvent évoluer.

## 16. Bilan des objectifs

- Décrire l'accès et les usages numériques : **Atteint**. Tables d'accès, d'usages, de connexion et d'aisance avec IC95 ; indicateurs par zone, milieu et branche. Valable pour l'échantillon étudié, sans généralisation.
- Identifier les dimensions des besoins : **Atteint**. Onze domaines mesurés ; corrélations entre besoins : structure latente non démontrée (KMO = 0.489) ; entre indicateurs de situation : structure en dimensions justifiée (KMO = 0.649).
- Mesurer le niveau, l'urgence et l'insatisfaction : **Atteint**. Niveau, urgence, satisfaction et priorité pour les onze domaines, avec valeurs manquantes déclarées.
- Construire des indicateurs : **Atteint**. 9 indicateurs standardisés par répondant (0-100) et 5 indicateurs par domaine, dont un indice d'opportunité exploratoire.
- Analyser les facteurs associés : **Atteint (analyses réalisées)**. 24 association(s) significative(s) après correction de Benjamini-Hochberg ; modèle linéaire R² ajusté = 0.0538. L'accès antérieur à une formation n'a pas été collecté : variable non évaluable.
- Identifier des familles homogènes de besoins : **Partiellement atteint**. 2 famille(s) sur l'échantillon principal ; scénarios de sensibilité : k = 2, 3 ; accord entre méthodes dans la table de comparaison.
- Évaluer la qualité, la stabilité et l'interprétabilité : **Partiellement atteint**. Silhouette = 0.45, Jaccard minimal = 0.88, ARI moyen entre moitiés = 0.60, ARI minimal en excluant un groupe = 0.13. Aucune validation externe sur un nouvel échantillon n'est possible avec cette base.
- Formuler des recommandations prudentes : **Atteint comme propositions**. Table de recommandations dérivée des résultats ; les coûts et l'efficacité des interventions ne sont pas mesurés.

## Écarts par rapport au protocole du chapitre 2

- Le regroupement des districts en zones est un choix de l'auteur à valider.
- Avec 11 besoins seulement, la classification porte sur 11 points : la silhouette est sensible à un ou deux besoins atypiques, d'où le recours au test de permutation et au bootstrap.
- Les mineurs sont exclus par défaut (option --keep-minors pour les conserver).