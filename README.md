# Que publie l'Université de Strasbourg ? Une analyse à partir de données ouvertes

## Les principaux résultats

1. **Environ 7 400 publications par an, dans toutes les disciplines.** L'université publie surtout en sciences sociales, en médecine, en arts et humanités et en physique : c'est une université généraliste, pas spécialisée.
2. **Deux publications sur trois sont en libre accès (68 %), mais pas partout.** C'est le cas de plus de 85 % des publications en physique et en mathématiques, et de moins d'une sur deux en sciences sociales et en gestion.
3. **Les articles sont cités deux fois plus que la moyenne mondiale de leur discipline.** 17 % d'entre eux figurent parmi les 10 % les plus cités au monde, alors qu'on en attendrait 10 %. Ce résultat tient en partie à quelques articles très cités : sans les grandes collaborations internationales, l'écart à la moyenne mondiale tombe à 1,6 fois.
4. **Plus de quatre publications sur dix (42 %) ont un co-auteur étranger.** L'Allemagne est le premier partenaire, et le CNRS co-signe 41 % des publications.
5. **Une partie de la production n'est pas comptée.** 2 268 libellés d'adresse qui citent Strasbourg ne sont reliés à aucune structure de l'université, dont 55 qui la désignent pourtant. Et selon le périmètre retenu, on compte 10 996 ou 14 807 publications, soit 35 % d'écart.

## Pourquoi ces résultats comptent

Ces chiffres servent à prendre des décisions et à évaluer l'université. Ils intéressent plusieurs publics :

- **La direction de l'université** les utilise pour son auto-évaluation (Hcéres), ses dossiers de financement et sa place dans les classements internationaux, qui reposent en grande partie sur le nombre de publications et de citations. Un périmètre mal défini ou des publications non attribuées modifient directement ces résultats. Le point 5 est donc le plus important : **avant de comparer, il faut s'assurer que l'on compte bien.**
- **Les équipes de science ouverte et les bibliothèques** voient où concentrer leurs efforts. L'écart de libre accès entre disciplines (point 2) montre que l'accompagnement au dépôt en archive ouverte (HAL) serait le plus utile en sciences sociales et en gestion.
- **Les relations internationales** disposent d'une carte des partenaires réels (point 4), utile pour choisir les coopérations à renforcer, par exemple dans le réseau transfrontalier Eucor.
- **Les chercheurs**, enfin, ont intérêt à écrire leur affiliation de façon complète et standard. Sinon, leurs publications risquent de ne pas être comptées pour l'université (point 5).

## Le projet

J'ai construit toute la chaîne d'analyse avec les outils d'un data scientist : collecte des données, calcul des indicateurs, cartographie des collaborations et nettoyage des données. J'y ai ajouté une note de deux pages lisible par une équipe de direction. Toutes les données viennent d'**OpenAlex**, une base mondiale, gratuite et ouverte, qui recense plus de 250 millions de publications scientifiques. On appelle **bibliométrie** ce type d'analyse.

> Projet personnel, sans lien officiel avec l'Université de Strasbourg. Les chiffres ne sont pas des statistiques officielles.

## Ce que j'ai fait, en quatre étapes

```mermaid
flowchart LR
    A["1. Collecter<br/>API OpenAlex<br/>14 807 publications"] --> B["2. Mesurer<br/>Python / pandas<br/>indicateurs + graphiques"]
    B --> C["3. Cartographier<br/>VOSviewer<br/>réseau des collaborations"]
    A --> D["4. Nettoyer<br/>OpenRefine<br/>affiliations mal reconnues"]
    B --> E["Note de synthèse<br/>2 pages"]
```

1. **Collecter.** Un script Python interroge OpenAlex et télécharge toutes les publications signées par l'université ou par l'un de ses laboratoires.
2. **Mesurer.** Il calcule ensuite des indicateurs (volumes, accès ouvert, citations, collaborations) et produit des graphiques.
3. **Cartographier.** Les collaborations sont exportées vers **VOSviewer**, un logiciel qui dessine les réseaux de co-publication.
4. **Nettoyer.** Les adresses des auteurs, qu'on appelle affiliations, sont vérifiées dans **OpenRefine**, un outil de nettoyage de données. Certaines sont mal reconnues, ce qui fausse les chiffres.

---

## Les résultats en détail

### 1. Une université généraliste, forte en sciences humaines et en médecine

![Publications par discipline](outputs/figures/01_publications_par_discipline.png)

Les sciences sociales, la médecine et les arts et humanités sont les domaines qui publient le plus, devant la physique et la biologie. Ce classement reflète la taille de chaque domaine. Il ne dit rien de la qualité des travaux.

### 2. Deux publications sur trois sont en libre accès

![Accès ouvert par statut](outputs/figures/02_acces_ouvert_par_statut.png)

Une publication en « accès ouvert » peut être lue gratuitement par n'importe qui. Elle peut l'être de plusieurs façons :

- **green** : l'auteur la dépose dans une archive ouverte, comme HAL en France ;
- **gold** et **diamond** : la revue est entièrement gratuite à lire. Avec « diamond », elle est aussi gratuite pour l'auteur ;
- **hybrid** : la revue est payante, mais l'auteur a payé pour rendre son article gratuit ;
- **bronze** : l'article est lisible chez l'éditeur, sans licence claire ;
- **closed** : l'article est réservé aux abonnés.

![Accès ouvert par discipline](outputs/figures/03_acces_ouvert_par_discipline.png)

Les écarts entre disciplines sont importants. Plus de 85 % des publications sont ouvertes en physique et en mathématiques, où le dépôt en archive ouverte est une habitude ancienne. C'est moins d'une sur deux en sciences sociales et en gestion.

### 3. Des articles plus cités que la moyenne mondiale

Le nombre de fois qu'un article est cité par d'autres chercheurs donne une idée de son influence. On ne peut pas comparer directement les disciplines : un article de physique reçoit en moyenne beaucoup plus de citations qu'un article d'histoire. On compare donc chaque article **à la moyenne mondiale des articles de la même discipline et de la même année**. Un score de 1 correspond à la moyenne mondiale, un score de 2 à deux fois plus de citations.

![Impact normalisé](outputs/figures/04_impact_normalise_par_discipline.png)

- La médecine et la physique dépassent largement la moyenne mondiale. Ce score est toutefois tiré vers le haut par quelques articles très cités, souvent issus de grandes collaborations internationales.
- Les sciences sociales et les humanités sont sous la moyenne. Elles publient davantage en français et sous forme de livres, que les bases de données comptent mal. Leur score sous-estime donc leur influence réelle.

J'ai calculé ce score moi-même. Je l'ai ensuite comparé à l'indicateur officiel d'OpenAlex, le FWCI. Les deux sont proches (1,85 contre 2,01), ce qui valide la méthode.

### 4. Des collaborations surtout européennes

![Pays partenaires](outputs/figures/05_pays_cosignataires.png)

L'Allemagne est le premier pays partenaire, devant les États-Unis, l'Italie, le Royaume-Uni et la Suisse. C'est cohérent avec la position de Strasbourg à la frontière et avec son réseau d'universités du Rhin supérieur.

![Institutions partenaires](outputs/figures/06_institutions_cosignataires.png)

Le CNRS co-signe 4 publications sur 10, parce que la plupart des laboratoires strasbourgeois sont communs à l'université et au CNRS. Viennent ensuite l'Inserm et les Hôpitaux universitaires de Strasbourg.

### 5. La carte des collaborations (VOSviewer)

![Carte VOSviewer des institutions](outputs/figures/07_carte_vosviewer_institutions.png)

Chaque cercle est une institution. Plus il est gros, plus elle publie avec Strasbourg. Deux institutions sont reliées quand elles signent des articles ensemble. Les couleurs sont des groupes calculés par VOSviewer : des institutions qui publient souvent ensemble, et donc des « familles » de partenaires. Sur cette carte, on en distingue quatre :

- **en rouge, un pôle biomédical** : l'Inserm, l'AP-HP, plusieurs CHU, les Hospices civils de Lyon et l'Université Paris Cité ;
- **en vert, autour de l'université, des partenaires internationaux** : Fribourg, Pise, Rome, l'EPFL, l'Académie chinoise des sciences ;
- **en jaune, les universités voisines** : Lorraine et Haute-Alsace ;
- **en bleu, des organismes nationaux de recherche**, notamment en sciences de la Terre (Institut de physique du globe).

*Carte réalisée avec VOSviewer Online à partir du fichier [`outputs/vosviewer/institutions.json`](outputs/vosviewer/institutions.json). Les noms trop longs sont coupés par le logiciel.*

### 6. Un problème de qualité des données, et sa correction (OpenRefine)

![Nettoyage des affiliations](outputs/figures/08_nettoyage_affiliations.png)

Pour attribuer une publication à l'université, OpenAlex lit l'adresse écrite par chaque auteur, par exemple « Université de Strasbourg, CNRS, UMR 7177 ». Il la relie ensuite automatiquement à une institution. Cette étape n'est pas parfaite.

- Sur **12 228** libellés d'adresse qui mentionnent Strasbourg, **2 268** ne sont reliés à aucune structure de l'université.
- Après nettoyage dans OpenRefine (regroupement des variantes d'écriture et classement), la plupart s'avèrent être des partenaires, comme les hôpitaux, l'IRCAD ou l'INSA. D'autres sont trop vagues pour conclure, comme « Strasbourg » tout seul.
- **55 libellés renvoient pourtant à l'université** sans lui être attribués : 8 la nomment explicitement et 47 ne la signalent que par une adresse e-mail en « @unistra.fr ». Ce sont des publications probablement « oubliées » dans les comptes de l'université. Pour les 47 cas où seul l'e-mail signale l'université, c'est un indice, pas une preuve : ils doivent être vérifiés.

*Les adresses e-mail des chercheurs ont été masquées dans les fichiers publiés. Seul le domaine (@unistra.fr, @inserm.fr…) est conservé.*

La leçon dépasse ce projet : **avant de calculer un indicateur, il faut vérifier les données qui le produisent.**

#### Le nettoyage en images, étape par étape

**Étape 1. Repérer les variantes d'un même nom.** Une même structure est écrite de dizaines de façons. Ici, un filtre sur « IHU » fait apparaître 21 variantes pour l'Institut hospitalo-universitaire de Strasbourg : majuscules, tirets, nom en anglais ou en français, adresse ajoutée…

![Filtre sur IHU dans OpenRefine](docs/captures/openrefine_2_filtre_ihu.png)

**Étape 2. Les regrouper automatiquement.** La fonction *Cluster* d'OpenRefine rapproche les libellés qui ne diffèrent que par la ponctuation, les majuscules, les accents ou l'ordre des mots (méthode *fingerprint*). Chaque groupe proposé est vérifié avant d'être fusionné en un seul nom. Cette étape réduit 1 249 noms à 1 091.

![Regroupement automatique dans OpenRefine](docs/captures/openrefine_1_regroupement_fingerprint.png)

**Étape 3. Classer chaque libellé.** Une colonne `decision` indique pour chaque libellé s'il relève de l'université (« Unistra »), d'un partenaire (« pas Unistra ») ou s'il est impossible à trancher (« à vérifier »). Le panneau de gauche donne le bilan : 1 297 / 916 / 55.

![Résultat du classement dans OpenRefine](docs/captures/openrefine_3_resultat_decisions.png)

**Étape 4. Garder une trace de chaque opération.** OpenRefine enregistre toutes les opérations (onglet *Undo / Redo*). Elles sont exportées dans [`operations_reference.json`](outputs/openrefine/operations_reference.json) et peuvent être rejouées à l'identique sur une nouvelle extraction : le nettoyage devient reproductible.

![Historique des opérations dans OpenRefine](docs/captures/openrefine_4_historique_etapes.png)

### 7. La note de synthèse

Les résultats sont résumés dans une [note de deux pages](outputs/note_de_synthese.pdf), écrite pour une équipe de direction : les points clés d'abord, puis un graphique et un paragraphe par thème, et enfin les limites et les recommandations.

<a href="outputs/note_de_synthese.pdf"><img src="docs/captures/note_de_synthese_apercu.png" alt="Aperçu de la note de synthèse" width="600"></a>

---

## Limites

- **Le périmètre change tout.** Avec les seules publications signées « Université de Strasbourg », on en compte 10 996. Avec ses laboratoires, on arrive à 14 807. Ce choix doit être fixé avant toute comparaison.
- **OpenAlex n'est pas exhaustif.** Les livres, les publications en français et les sciences humaines y sont moins bien couverts.
- **Les citations de 2025 sont encore peu nombreuses** : les chiffres d'impact de 2025 sont provisoires.
- **Les moyennes sont sensibles aux valeurs extrêmes.** Quelques articles très cités les font monter. C'est pourquoi la médiane et la part dans le top 10 % sont aussi données.

Une analyse critique détaillée, avec des pistes d'amélioration, se trouve dans [CRITIQUE.md](CRITIQUE.md).

---

## Pour aller plus loin : méthode technique

### Reproduire l'analyse

```bash
pip install -r requirements.txt
python src/01_collecte.py                       # téléchargement OpenAlex -> data/
python src/02_indicateurs.py                    # indicateurs, tableaux, graphiques
python src/03_exports_vosviewer_openrefine.py   # réseaux VOSviewer + fichier OpenRefine
python src/04_note_pdf.py                       # note de synthèse en PDF (Google Chrome requis)
python src/05_reference_openrefine.py           # nettoyage de référence + étapes OpenRefine en JSON
```

Les paramètres (identifiant de l'université, années, périmètre) sont dans [`src/config.py`](src/config.py).

### Choix techniques

- **Identification de l'université** par son identifiant international **ROR** (`00pg6eq24`) plutôt que par son nom, qui s'écrit de nombreuses façons.
- **Périmètre** : filtre `authorships.institutions.lineage`, qui inclut les laboratoires rattachés.
- **Pagination** : par curseur si une clé API gratuite est fournie (`OPENALEX_API_KEY`), sinon par numéro de page (limite de 10 000 résultats par requête, suffisante ici).
- **Discipline** : le *field* du *primary topic* attribué par OpenAlex, soit 26 grandes disciplines.
- **Impact normalisé** : citations de l'article / moyenne mondiale des articles de la même discipline et de la même année. La référence est estimée sur un échantillon aléatoire et reproductible de 600 articles (`sample=600&seed=42`). Le résultat est comparé au FWCI d'OpenAlex.
- **Réseaux** : comptage entier ; les publications à plus de 50 institutions sont exclues ; formats *map/network* et JSON de VOSviewer.
- **Nettoyage** : regroupement *key collision / fingerprint*, regroupements manuels et règles de décision. Le nettoyage a été fait dans OpenRefine ([`affiliations_nettoyees.csv`](outputs/openrefine/affiliations_nettoyees.csv)) et refait par un script Python ([`affiliations_nettoyees_reference.csv`](outputs/openrefine/affiliations_nettoyees_reference.csv)). Les deux versions donnent exactement les mêmes décisions. Les étapes sont exportées au format OpenRefine ([`operations_reference.json`](outputs/openrefine/operations_reference.json)) et rejouables dans OpenRefine via *Undo / Redo → Apply*.

### Contenu du dépôt

```
src/                 scripts Python (collecte, indicateurs, exports, PDF, nettoyage)
outputs/figures/     graphiques
outputs/tables/      tableaux CSV
outputs/vosviewer/   réseaux pour VOSviewer
outputs/openrefine/  affiliations brutes, nettoyées et étapes OpenRefine
outputs/note_de_synthese.pdf   note de 2 pages
docs/captures/       captures d'écran (OpenRefine, note)
```

Les données brutes (`data/`) ne sont pas versionnées : le premier script les régénère.

**Outils** : Python (requests, pandas, matplotlib), VOSviewer, OpenRefine. **Données** : OpenAlex (licence CC0), extraction du 14/12/2026.
