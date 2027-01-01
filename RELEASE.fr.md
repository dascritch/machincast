# Versions de MachinCast

*[English version](RELEASE.md)*

Les versions publiées, la plus récente d'abord. Procédure : [doc/fr/developpement/release.md](doc/fr/developpement/release.md).

## 0.9.4 — 2026-12-30

Une version d'affinage de l'antenne : les fondus se corrigent et se montrent, les formes d'onde ne figent plus l'interface, la grille se règle par jour et par semaine, le calendrier de l'intranet tient sur un téléphone, et l'assistant de prise en main se lance dès l'installation.

### À savoir avant de mettre à jour

- **La sauvegarde de la base** est désormais un fichier SQL texte, que `psql` rejoue et qu'on peut éditer ; les anciennes sauvegardes `.dump` ne sont pas reprises ([#922](https://github.com/dascritch/machincast/issues/922)).
- **L'intranet et son API** ne s'ouvrent qu'avec leurs plugins : sur un poste où l'intranet est allumé, cochez « API », et « Espace web » pour ses pages, dans l'onglet « Plugins » des Paramètres du service ; jusque-là, Machin webserver ne démarre pas, et dit pourquoi ([#999](https://github.com/dascritch/machincast/issues/999)).
- **La base** gagne une migration, qui laisse chaque binaire lire les migrations appliquées pour vérifier qu'un plugin est installé : `Machin maintenance-db`, ou `./install.sh`, l'applique, après une sauvegarde ([#759](https://github.com/dascritch/machincast/issues/759)).
- **Les formes d'onde** se gardent dans un cache sur disque, dans le cache XDG du compte, plafonné, et qui n'écrit plus sous 10 % d'espace libre : « Maintenance → Espace disque… » dit où il est, ce qu'il occupe et s'il est bloqué ([#945](https://github.com/dascritch/machincast/issues/945), [#947](https://github.com/dascritch/machincast/issues/947)).
- **Le plugin de formes d'onde en couleurs** s'appelle `spectrum_wave` ([#807](https://github.com/dascritch/machincast/issues/807), [#853](https://github.com/dascritch/machincast/issues/853)).
- **`./install.sh`** lance `Machin prepare`, l'assistant de prise en main, à la fin d'une installation neuve, quand un affichage graphique existe ([#372](https://github.com/dascritch/machincast/issues/372)).

### Diffusion à l'antenne

- Les fondus revus : un niveau de pic maximal, global, par banque ou par sonore, au-delà duquel un sonore ne se fond pas ; la position du fondu, intérieure, médiane ou extérieure au point de référence, réglable dans la fiche d'un sonore ; et des crossfades qui reprennent ([#823](https://github.com/dascritch/machincast/issues/823), [#816](https://github.com/dascritch/machincast/issues/816)).
- Pendant un crossfade, l'onglet Antenne garde le sonore sortant à gauche et montre l'entrant à droite, avec sa tête de lecture ([#955](https://github.com/dascritch/machincast/issues/955)).
- Machin player passe avant les autres programmes de MachinCast sur un poste modeste ([#514](https://github.com/dascritch/machincast/issues/514)).
- Une locale propre aux services de diffusion et du serveur web, pour que l'intranet et les envois du player parlent la langue de la radio, et l'identité « MachinCast » dans PipeWire ([#855](https://github.com/dascritch/machincast/issues/855)).
- Les propriétés des plugins, comme le station ID régulier, restent appliquées au fil musical qu'un événement reprend sous son nom ([#824](https://github.com/dascritch/machincast/issues/824)).

### Grille et calendrier

- Le jour de la grille commence à 0 h, 2 h, 4 h ou 6 h, au choix, et la semaine à dimanche ou à lundi, selon les préférences du système ([#756](https://github.com/dascritch/machincast/issues/756), [#762](https://github.com/dascritch/machincast/issues/762), [#787](https://github.com/dascritch/machincast/issues/787)).
- Une vue « Semaine type » dessine tous les événements récurrents, même ceux qui ne passent pas cette semaine-là : quinzomadaires, mensuels ([#731](https://github.com/dascritch/machincast/issues/731), [#757](https://github.com/dascritch/machincast/issues/757)).
- Le calendrier de l'intranet pense d'abord au téléphone : un seul jour sur un écran étroit, la semaine empilée jour sous jour, et la bascule au jour seul des documents autonomes ([#758](https://github.com/dascritch/machincast/issues/758), [#887](https://github.com/dascritch/machincast/issues/887), [#889](https://github.com/dascritch/machincast/issues/889)).
- Les exports PDF du calendrier suivent le début du jour, les alternances et la taille de la police ([#817](https://github.com/dascritch/machincast/issues/817), [#856](https://github.com/dascritch/machincast/issues/856)).
- La grille horaire du plugin push garde les couleurs des émissions après un redémarrage, dessine des semaines entières, du lundi au dimanche, et mène à l'adresse qu'une métadonnée donne à une émission ([#759](https://github.com/dascritch/machincast/issues/759), [#760](https://github.com/dascritch/machincast/issues/760), [#761](https://github.com/dascritch/machincast/issues/761)).

### Plugins

- **`spectrum_wave`** colore la forme d'onde des sonores d'après leur spectre, et le menu « Maintenance » exporte le fichier de paramètres ([#807](https://github.com/dascritch/machincast/issues/807), [#853](https://github.com/dascritch/machincast/issues/853), [#819](https://github.com/dascritch/machincast/issues/819)).
- **Normalisation du niveau** : des préréglages, dont l'UER/EBU et le maximum de dynamique ; l'enregistrement de ses réglages se fait en tâche de fond, par lots, avec sa progression, sans figer l'interface sur un catalogue de dizaines de milliers de sonores ([#677](https://github.com/dascritch/machincast/issues/677), [#959](https://github.com/dascritch/machincast/issues/959)).
- **Diffusion en stream** : une autre fenêtre d'ajout de stream, une URL de sortie, un test de la diffusion, un son qui ne hache plus quand Machin player est chargé, et un tiret qui n'arrive plus en `&#8211;` chez les auditeurs d'un flux MP3 ([#797](https://github.com/dascritch/machincast/issues/797), [#811](https://github.com/dascritch/machincast/issues/811), [#813](https://github.com/dascritch/machincast/issues/813), [#822](https://github.com/dascritch/machincast/issues/822)).
- **Push** : l'implant PHP vérifie son numéro de version, et un reparamétrage est pris par Machin player sans redémarrage ([#781](https://github.com/dascritch/machincast/issues/781), [#788](https://github.com/dascritch/machincast/issues/788)).
- **Simulation** : des résultats plus rapides à construire, une période d'une heure par défaut, et l'artiste et le titre toujours renseignés, même masqués pour le public ([#878](https://github.com/dascritch/machincast/issues/878), [#879](https://github.com/dascritch/machincast/issues/879)).
- **Fonctions au choix** : celles qui ne servent pas à votre radio, comme les feeds ou la simulation, se masquent dans l'onglet « Plugins » ([#374](https://github.com/dascritch/machincast/issues/374)).

### Interface

- L'onglet Antenne : le sonore en cours et le suivant préfixés de leur état, les décomptes sans saut de seconde, rafraîchis au dixième de seconde, l'heure de début en rouge, les noms à venir justes, les métadonnées rafraîchies, les couleurs des sonores à venir, les bornes jouées, les fondus et le gain appliqué, et « Régénérer les prochains titres » ([#793](https://github.com/dascritch/machincast/issues/793), [#801](https://github.com/dascritch/machincast/issues/801), [#858](https://github.com/dascritch/machincast/issues/858), [#934](https://github.com/dascritch/machincast/issues/934), [#941](https://github.com/dascritch/machincast/issues/941)).
- Les formes d'onde ne figent plus l'interface, quelle que soit la durée du sonore : rendu en cache, décodages un par un, dessin en tâche de fond, durée lue dans le fichier, rafraîchissement chaque minute de sonore, image reprise d'une frise à l'autre, et mesures gardées sur disque ([#943](https://github.com/dascritch/machincast/issues/943), [#945](https://github.com/dascritch/machincast/issues/945), [#947](https://github.com/dascritch/machincast/issues/947), [#949](https://github.com/dascritch/machincast/issues/949), [#951](https://github.com/dascritch/machincast/issues/951), [#953](https://github.com/dascritch/machincast/issues/953), [#957](https://github.com/dascritch/machincast/issues/957)).
- La fiche d'un sonore déplace les curseurs de lecture et de fondu sur la frise, et la pré-écoute verrouille ses réglages pendant une nouvelle analyse du sonore ([#937](https://github.com/dascritch/machincast/issues/937), [#939](https://github.com/dascritch/machincast/issues/939)).
- Pré-écouter un sonore n'enregistre rien tant qu'on ne touche pas à ses paramètres fins de lecture ; un clic sur « Fade-in » ou « Fade-out » y règle le fondu à la main, et « Valeurs défaut » le rend à la banque et aux paramètres du service ([#1222](https://github.com/dascritch/machincast/issues/1222)).
- La fenêtre de pré-écoute et l'onglet Antenne se ressemblent : police numérique des décomptes, bouton « Recommencer », VU-mètre commun ([#732](https://github.com/dascritch/machincast/issues/732), [#796](https://github.com/dascritch/machincast/issues/796)).
- La fiche d'un feed : adresses de secours, authentification par compte et mot de passe ou par jeton, pré-écoute, mémoire tampon et erreurs de connexion ([#795](https://github.com/dascritch/machincast/issues/795), [#803](https://github.com/dascritch/machincast/issues/803), [#804](https://github.com/dascritch/machincast/issues/804), [#805](https://github.com/dascritch/machincast/issues/805)).
- Ctrl+Q ferme l'interface, Ctrl+W l'onglet ou la fenêtre, les fenêtres s'ouvrent à une taille lisible, le curseur d'aide et le clic du milieu sur les onglets ([#854](https://github.com/dascritch/machincast/issues/854)).
- Montrer les raccourcis, en tenant Ctrl ou Alt, n'abîme plus les menus : fermer un onglet ou en changer ensuite marche comme d'habitude ([#735](https://github.com/dascritch/machincast/issues/735)).
- Les boutons inutiles se masquent ; la colonne « Séquence » n'apparaît que s'il y a des séquences, la colonne « Événement » qu'avec au moins deux événements ; de petits réglages d'aspect ([#737](https://github.com/dascritch/machincast/issues/737), [#819](https://github.com/dascritch/machincast/issues/819), [#898](https://github.com/dascritch/machincast/issues/898)).
- Les fenêtres des plugins n'ont plus de bouton « Fermer » : « Enregistrer » est grisé tant qu'un champ n'a pas changé ([#959](https://github.com/dascritch/machincast/issues/959)).
- La recherche des onglets Sonores et Recherche est paginée ([#857](https://github.com/dascritch/machincast/issues/857)).

### Prise en main

- L'assistant s'ouvre à la fin d'une installation neuve et propose des scénarios d'usage ; il ne recrée plus ce qu'il a déjà créé, même renommé ou dans une autre langue ([#372](https://github.com/dascritch/machincast/issues/372), [#825](https://github.com/dascritch/machincast/issues/825), [#882](https://github.com/dascritch/machincast/issues/882)).

### Sonores et indexation

- Les textes des métadonnées d'un sonore qui ne sont pas en UTF-8 se lisent en ISO-8859-15, plutôt que de s'afficher de travers ([#826](https://github.com/dascritch/machincast/issues/826)).

### Installation et administration

- La sauvegarde de la base en SQL texte ([#922](https://github.com/dascritch/machincast/issues/922)), la locale des services ([#855](https://github.com/dascritch/machincast/issues/855)), le cache des formes d'onde dans « Espace disque » ([#947](https://github.com/dascritch/machincast/issues/947)).

### Documentation et qualité

- Toute la documentation, plugins, développement, règles et spécification comprises, traduite en anglais ; l'aide et la documentation s'ouvrent dans la langue de la session, et l'interface en anglais n'affiche plus ni texte ni nombre à la française ; les captures d'écran du guide existent en anglais ([#764](https://github.com/dascritch/machincast/issues/764), [#766](https://github.com/dascritch/machincast/issues/766), [#768](https://github.com/dascritch/machincast/issues/768), [#769](https://github.com/dascritch/machincast/issues/769)).
- Des tests de décodage GStreamer isolés, un ordonnanceur testé avec un moteur simulé et une horloge virtuelle, et sa suite de contrat sur un PostgreSQL jetable ; le rapport de tests au format JUnit dans la CI ; des compréhensions simples et un `Result` maison dans le code ([#771](https://github.com/dascritch/machincast/issues/771), [#772](https://github.com/dascritch/machincast/issues/772), [#773](https://github.com/dascritch/machincast/issues/773), [#845](https://github.com/dascritch/machincast/issues/845), [#846](https://github.com/dascritch/machincast/issues/846)).
- Des gabarits à la place des inclusions HTML du code, et des tests d'interface plus fiables ([#736](https://github.com/dascritch/machincast/issues/736), [#883](https://github.com/dascritch/machincast/issues/883)).

### Merci

À Xavier Mouton-Dubosc ([dascritch](https://github.com/dascritch)), *broadcasting manager* de [Radio &lt;FMR&gt; 89.1 Toulouse](https://radio-fmr.net), qui a demandé chacune de ces améliorations, signalé chaque problème et relu chaque changement.

À Guillaume St Étienne ([guillaumeagile](https://github.com/guillaumeagile)), qui a consolidé l'architecture et les tests : décodage isolé, ordonnanceur simulé, suite de contrat, rapport JUnit, compréhensions simples.

## 0.9.3 — 2026-12-14

Une version d'ouverture : MachinCast accueille des plugins, et en livre une quinzaine, publie son antenne sur un intranet et une API, joue les entrées audio du studio, et son interface se réorganise autour du direct.

### À savoir avant de mettre à jour

- **Machin webserver** : le serveur web de MachinCast, qui sert l'intranet et l'API, s'appelle désormais `Machin webserver`, et non plus `Machin intranet` ; `./install.sh` met à jour un poste installé : unité, compte, rôles et certificat ([#654](https://github.com/dascritch/machincast/issues/654)).
- **La base** gagne de nouvelles tables et colonnes (comptes et sessions de l'API, propriétés des éléments, paramètres, début et fin des diffusions) : `Machin maintenance-db`, ou `./install.sh`, les applique, après une sauvegarde ([#607](https://github.com/dascritch/machincast/issues/607), [#674](https://github.com/dascritch/machincast/issues/674)).
- **Les plugins** s'activent un par un, dans l'onglet « Plugins » des Paramètres du service ; ceux qui ont leurs propres tables ou droits les installent à leur activation, ou à `./install.sh` ([#587](https://github.com/dascritch/machincast/issues/587)).
- **Les fichiers de MachinCast** : il ne modifie, ne remplace ni n'efface que ceux qu'il a créés, listés dans `fichiers-machincast.txt`, à côté de la configuration ([#652](https://github.com/dascritch/machincast/issues/652)).

### Plugins

- Les plugins, leur répertoire, leur vérification, leur activation et leurs points d'extension, dans Machin player, Machin indexer, Machin interface et Machin webserver ; leurs tables et leurs droits ; l'avertissement d'un incident grave ([#348](https://github.com/dascritch/machincast/issues/348), [#585](https://github.com/dascritch/machincast/issues/585), [#586](https://github.com/dascritch/machincast/issues/586), [#587](https://github.com/dascritch/machincast/issues/587), [#588](https://github.com/dascritch/machincast/issues/588), [#589](https://github.com/dascritch/machincast/issues/589), [#590](https://github.com/dascritch/machincast/issues/590), [#591](https://github.com/dascritch/machincast/issues/591), [#592](https://github.com/dascritch/machincast/issues/592), [#608](https://github.com/dascritch/machincast/issues/608), [#611](https://github.com/dascritch/machincast/issues/611), [#635](https://github.com/dascritch/machincast/issues/635), [#640](https://github.com/dascritch/machincast/issues/640), [#643](https://github.com/dascritch/machincast/issues/643), [#644](https://github.com/dascritch/machincast/issues/644), [#693](https://github.com/dascritch/machincast/issues/693)).
- **Émissions en alternance**, qui se partagent un créneau, une par semaine du mois ([#606](https://github.com/dascritch/machincast/issues/606), [#609](https://github.com/dascritch/machincast/issues/609), [#661](https://github.com/dascritch/machincast/issues/661), [#702](https://github.com/dascritch/machincast/issues/702), [#705](https://github.com/dascritch/machincast/issues/705), [#712](https://github.com/dascritch/machincast/issues/712)).
- **Rediffusions**, qui rejouent la session précédente d'une émission, ses mêmes sonores ou sa liste ([#664](https://github.com/dascritch/machincast/issues/664), [#701](https://github.com/dascritch/machincast/issues/701), [#721](https://github.com/dascritch/machincast/issues/721)).
- **Imprévu vers un feed** : couper aussitôt l'antenne vers un feed, jusqu'à la prochaine émission, pendant quelques heures ou jusqu'à sa coupure, après l'avoir écouté ([#473](https://github.com/dascritch/machincast/issues/473), [#725](https://github.com/dascritch/machincast/issues/725), [#729](https://github.com/dascritch/machincast/issues/729)).
- **Diffusion en stream** de l'antenne vers des relais Icecast, en MP3, Ogg Vorbis ou AAC ([#386](https://github.com/dascritch/machincast/issues/386)).
- **Push** des informations de l'antenne vers les partenaires, en HTTP ou par un implant PHP ([#665](https://github.com/dascritch/machincast/issues/665), [#303](https://github.com/dascritch/machincast/issues/303)), et **métadonnées** des émissions et de la radio ([#649](https://github.com/dascritch/machincast/issues/649)).
- **Calendrier** des semaines à venir, à imprimer, par semaine ou par jour, en PDF, HTML ou CSV, aux couleurs des émissions ([#662](https://github.com/dascritch/machincast/issues/662), [#715](https://github.com/dascritch/machincast/issues/715), [#717](https://github.com/dascritch/machincast/issues/717)), et **couleurs des émissions** par genre ou par priorité ([#628](https://github.com/dascritch/machincast/issues/628), [#711](https://github.com/dascritch/machincast/issues/711)).
- **Cartouchier** : des boutons tactiles, dans l'intranet, qui agissent sur l'antenne, et un blanc de 5 secondes avant ou après une insertion ([#512](https://github.com/dascritch/machincast/issues/512), [#594](https://github.com/dascritch/machincast/issues/594)).
- **Normalisation du niveau** des sonores, EBU R128, sous un plafond de crête, mesuré à l'audit complet ([#43](https://github.com/dascritch/machincast/issues/43), [#642](https://github.com/dascritch/machincast/issues/642), [#646](https://github.com/dascritch/machincast/issues/646)).
- **Station ID** environ tous les quarts d'heure ([#460](https://github.com/dascritch/machincast/issues/460)), **audit des rotations** des banques ([#433](https://github.com/dascritch/machincast/issues/433)), et **un emoji** devant le nom d'une banque ([#505](https://github.com/dascritch/machincast/issues/505)).

### Intranet et API

- Machin webserver, un serveur HTTPS éteint par défaut, allumé depuis les Paramètres du service, sous son propre compte, avec son certificat ([#524](https://github.com/dascritch/machincast/issues/524), [#538](https://github.com/dascritch/machincast/issues/538), [#544](https://github.com/dascritch/machincast/issues/544), [#549](https://github.com/dascritch/machincast/issues/549), [#556](https://github.com/dascritch/machincast/issues/556), [#578](https://github.com/dascritch/machincast/issues/578)).
- Les comptes de l'API, dans l'onglet « API » ; la connexion validée au pupitre par un code à 6 chiffres, ou par un second facteur ; des sessions qui finissent avec le compte ([#537](https://github.com/dascritch/machincast/issues/537), [#539](https://github.com/dascritch/machincast/issues/539), [#547](https://github.com/dascritch/machincast/issues/547), [#548](https://github.com/dascritch/machincast/issues/548), [#600](https://github.com/dascritch/machincast/issues/600), [#601](https://github.com/dascritch/machincast/issues/601), [#720](https://github.com/dascritch/machincast/issues/720)) ; la connexion d'un vrai navigateur, ses cookies et ses connexions déjà fermées ([#550](https://github.com/dascritch/machincast/issues/550), [#551](https://github.com/dascritch/machincast/issues/551), [#571](https://github.com/dascritch/machincast/issues/571), [#572](https://github.com/dascritch/machincast/issues/572)).
- L'API REST, son schéma OpenAPI, l'accueil en direct, le calendrier en grille horaire et l'agenda des événements à venir ; des gabarits que les plugins surchargent ([#540](https://github.com/dascritch/machincast/issues/540), [#541](https://github.com/dascritch/machincast/issues/541), [#542](https://github.com/dascritch/machincast/issues/542), [#523](https://github.com/dascritch/machincast/issues/523), [#579](https://github.com/dascritch/machincast/issues/579), [#580](https://github.com/dascritch/machincast/issues/580), [#593](https://github.com/dascritch/machincast/issues/593), [#596](https://github.com/dascritch/machincast/issues/596), [#597](https://github.com/dascritch/machincast/issues/597), [#598](https://github.com/dascritch/machincast/issues/598), [#599](https://github.com/dascritch/machincast/issues/599), [#602](https://github.com/dascritch/machincast/issues/602), [#334](https://github.com/dascritch/machincast/issues/334)).

### Diffusion à l'antenne

- Les entrées audio du studio, choisies et nommées dans les Paramètres du service, jouées comme un feed, avec leur VU-mètre et leur pré-écoute ([#477](https://github.com/dascritch/machincast/issues/477), [#513](https://github.com/dascritch/machincast/issues/513), [#622](https://github.com/dascritch/machincast/issues/622), [#623](https://github.com/dascritch/machincast/issues/623), [#624](https://github.com/dascritch/machincast/issues/624), [#625](https://github.com/dascritch/machincast/issues/625)).
- Une occurrence peut rejouer la session d'un autre événement, ou les mêmes sonores qu'une session passée ([#691](https://github.com/dascritch/machincast/issues/691), [#692](https://github.com/dascritch/machincast/issues/692)).
- Plus sûre : l'empreinte de la grille, la sonde d'un stream qui tombe, l'heure répétée du passage à l'heure d'hiver, la publication de l'état une fois par seconde, et un stream, dernier élément d'un événement sans fin, qui joue jusqu'à ce qu'il s'arrête ([#562](https://github.com/dascritch/machincast/issues/562), [#564](https://github.com/dascritch/machincast/issues/564), [#565](https://github.com/dascritch/machincast/issues/565), [#566](https://github.com/dascritch/machincast/issues/566), [#725](https://github.com/dascritch/machincast/issues/725)).

### Interface

- L'onglet Antenne : un seul tableau des sonores à venir, en cours et passés, depuis le dernier lancement de la diffusion, l'horaire en « → », le statut de diffusion en couleur, les VU-mètres grisés quand l'écoute est indisponible, et le moniteur de l'antenne ([#617](https://github.com/dascritch/machincast/issues/617), [#673](https://github.com/dascritch/machincast/issues/673), [#674](https://github.com/dascritch/machincast/issues/674), [#495](https://github.com/dascritch/machincast/issues/495), [#497](https://github.com/dascritch/machincast/issues/497), [#531](https://github.com/dascritch/machincast/issues/531), [#627](https://github.com/dascritch/machincast/issues/627)).
- Les menus du direct regroupés, avec icônes ; insérer après le sonore en cours depuis la recherche ; menus Affichage, Maintenance et Tableau ; raccourcis en surimpression, couper, tout sélectionner, copier-coller dans une liste ([#511](https://github.com/dascritch/machincast/issues/511), [#527](https://github.com/dascritch/machincast/issues/527), [#528](https://github.com/dascritch/machincast/issues/528), [#529](https://github.com/dascritch/machincast/issues/529), [#530](https://github.com/dascritch/machincast/issues/530), [#532](https://github.com/dascritch/machincast/issues/532), [#675](https://github.com/dascritch/machincast/issues/675), [#129](https://github.com/dascritch/machincast/issues/129)).
- L'aide de chaque onglet, et l'aide contextuelle ([#534](https://github.com/dascritch/machincast/issues/534)).
- L'onglet Événements : l'heure seule d'un événement récurrent, sa prochaine diffusion et sa reprogrammation ; le calendrier en vue privée ou publique, et le décalage d'une session ([#663](https://github.com/dascritch/machincast/issues/663), [#668](https://github.com/dascritch/machincast/issues/668), [#670](https://github.com/dascritch/machincast/issues/670), [#666](https://github.com/dascritch/machincast/issues/666), [#631](https://github.com/dascritch/machincast/issues/631)).
- Les fiches : les heures de la grille et les ordres d'une banque plus lisibles, un événement qui finit à « 00:00 le lendemain », les réglages qu'appliquent à un sonore ses appelants, pas d'alerte de liste vide quand la fin de liste prête son nom au fil musical, et les fiches vierges réglables ([#669](https://github.com/dascritch/machincast/issues/669), [#535](https://github.com/dascritch/machincast/issues/535), [#671](https://github.com/dascritch/machincast/issues/671), [#672](https://github.com/dascritch/machincast/issues/672), [#667](https://github.com/dascritch/machincast/issues/667)).
- L'airplay entre deux moments du passé, à exporter ([#629](https://github.com/dascritch/machincast/issues/629)).
- Maintenance : l'espace disque, les éléments supprimés, à rétablir, et la vérification de la grille ([#533](https://github.com/dascritch/machincast/issues/533), [#700](https://github.com/dascritch/machincast/issues/700), [#703](https://github.com/dascritch/machincast/issues/703), [#710](https://github.com/dascritch/machincast/issues/710)).
- Fermer un onglet ramène à celui où l'on était ; les paramètres du service demandent le mot de passe d'un administrateur ; de petits réglages et corrections ([#632](https://github.com/dascritch/machincast/issues/632), [#603](https://github.com/dascritch/machincast/issues/603), [#604](https://github.com/dascritch/machincast/issues/604), [#502](https://github.com/dascritch/machincast/issues/502), [#552](https://github.com/dascritch/machincast/issues/552), [#560](https://github.com/dascritch/machincast/issues/560), [#567](https://github.com/dascritch/machincast/issues/567), [#650](https://github.com/dascritch/machincast/issues/650), [#658](https://github.com/dascritch/machincast/issues/658), [#660](https://github.com/dascritch/machincast/issues/660)).

### Sonores et indexation

- Une saisie faite pendant un audit n'est plus écrasée, et un disque de banque démonté ne retire plus durablement ses sonores de l'antenne ([#561](https://github.com/dascritch/machincast/issues/561), [#563](https://github.com/dascritch/machincast/issues/563)).

### Installation et administration

- `Machin status` dit le mode du poste, la radio, l'événement en cours ou à venir ; l'invite du shell montre `[ON AIR]` en mode service ([#518](https://github.com/dascritch/machincast/issues/518), [#707](https://github.com/dascritch/machincast/issues/707)).
- L'installateur vérifie que le service n'est pas déjà installé ; les cartes son ne se mettent plus en économie d'énergie ([#517](https://github.com/dascritch/machincast/issues/517), [#557](https://github.com/dascritch/machincast/issues/557), [#499](https://github.com/dascritch/machincast/issues/499)).
- Le journal garde le traceback d'une erreur imprévue ([#574](https://github.com/dascritch/machincast/issues/574)).

### Documentation et qualité

- Relectures critiques du dépôt et leurs corrections ; des requêtes SQL regroupées par binaire ; des scénarios plus fiables, indépendants des logiciels du poste ([#546](https://github.com/dascritch/machincast/issues/546), [#553](https://github.com/dascritch/machincast/issues/553), [#555](https://github.com/dascritch/machincast/issues/555), [#583](https://github.com/dascritch/machincast/issues/583), [#504](https://github.com/dascritch/machincast/issues/504), [#508](https://github.com/dascritch/machincast/issues/508), [#619](https://github.com/dascritch/machincast/issues/619), [#620](https://github.com/dascritch/machincast/issues/620), [#656](https://github.com/dascritch/machincast/issues/656), [#709](https://github.com/dascritch/machincast/issues/709), [#749](https://github.com/dascritch/machincast/issues/749)).

### Merci

À Xavier Mouton-Dubosc ([dascritch](https://github.com/dascritch)), *broadcasting manager* de [Radio &lt;FMR&gt; 89.1 Toulouse](https://radio-fmr.net), qui a demandé chacune de ces améliorations, signalé chaque problème et relu chaque changement.

## 0.9.1 — 2026-11-23

Une version de consolidation : MachinCast parle français et anglais, le service de diffusion tourne sous son propre compte, l'interface gagne en confort, et la base se sauvegarde et se reprend sur un poste neuf.

### À savoir avant de mettre à jour

- **Noms anglais** : les commandes (`Machin player`, `Machin indexer`…), leurs options, les clés de `machincast.toml` et le schéma de la base sont en anglais ([#352](https://github.com/dascritch/machincast/issues/352), [#356](https://github.com/dascritch/machincast/issues/356), [#357](https://github.com/dascritch/machincast/issues/357), [#358](https://github.com/dascritch/machincast/issues/358), [#359](https://github.com/dascritch/machincast/issues/359), [#367](https://github.com/dascritch/machincast/issues/367), [#368](https://github.com/dascritch/machincast/issues/368)). Un ancien `machincast.toml` est refusé, et une base à l'ancien schéma ne se met pas à jour : la configuration se refait depuis le modèle, et les bases se recréent ([Mettre à jour](INSTALL.fr.md#mettre-à-jour)).
- **Service de diffusion** : il tourne désormais sous son propre compte, avec son propre PipeWire, et ne lit plus les répertoires personnels ; `./install.sh --service` le met à jour, et propose de déplacer MachinCast et les sonores hors d'un répertoire personnel ([#381](https://github.com/dascritch/machincast/issues/381), [#376](https://github.com/dascritch/machincast/issues/376)).

### Langues

- L'interface, les messages, l'aide, `Machin` et `install.sh` parlent la langue de la session, français ou anglais ([#360](https://github.com/dascritch/machincast/issues/360)) ; les nouveautés de la version aussi ([#369](https://github.com/dascritch/machincast/issues/369)).
- Les documents de premier niveau sont en anglais, avec leur source française, et la documentation se range par langue ([#355](https://github.com/dascritch/machincast/issues/355)) ; le guide de l'antenne et le guide d'administration sont traduits en anglais, dans `doc/en`.

### Diffusion à l'antenne

- La priorité « imprévu » (breaking), au-dessus des spéciaux ([#402](https://github.com/dascritch/machincast/issues/402)), et ce que fait un événement à la fin de sa liste ([#350](https://github.com/dascritch/machincast/issues/350)).
- Revenir au début du sonore, ou recommencer l'événement, depuis le menu Diffusion ([#366](https://github.com/dascritch/machincast/issues/366)) ; couper l'antenne depuis le prochain sonore, par le secours ou par un feed ([#323](https://github.com/dascritch/machincast/issues/323)).
- Un secours qui fait appel à un flux externe est signalé ([#403](https://github.com/dascritch/machincast/issues/403)) ; la mémoire tampon d'un feed se règle, et l'onglet Antenne montre son remplissage ([#351](https://github.com/dascritch/machincast/issues/351)).
- L'antenne reprend après la disparition de sa sortie audio ([#237](https://github.com/dascritch/machincast/issues/237)) ; une sortie factice se joue sur une carte virtuelle, que le VU-mètre écoute ([#400](https://github.com/dascritch/machincast/issues/400)).
- Les banques dans l'ordre du nom de fichier de leurs sonores, de A à Z ou de Z à A ([#454](https://github.com/dascritch/machincast/issues/454)).
- Une émission peut prêter son nom au fil musical jusqu'à son heure de fin, liste vide comprise, quand l'équipe ne peut pas prendre l'antenne à l'heure ([#399](https://github.com/dascritch/machincast/issues/399)).

### Interface

- L'onglet Antenne, avec le témoin du service et de la diffusion, et les emoji de ses actions ([#322](https://github.com/dascritch/machincast/issues/322), [#344](https://github.com/dascritch/machincast/issues/344)).
- Les onglets retenus d'un lancement à l'autre ([#321](https://github.com/dascritch/machincast/issues/321)), déplaçables ([#405](https://github.com/dascritch/machincast/issues/405)), au titre limité à 40 caractères ([#398](https://github.com/dascritch/machincast/issues/398)), et de nouveaux raccourcis : Ctrl+W, Ctrl+S, Ctrl+Entrée, Ctrl+Maj+T ([#428](https://github.com/dascritch/machincast/issues/428)).
- La pré-écoute dans une fenêtre indépendante ([#325](https://github.com/dascritch/machincast/issues/325)), et le calendrier en liste du jour ou de la semaine, avec le zoom des heures ([#326](https://github.com/dascritch/machincast/issues/326)).
- Les listes et tableaux : colonne d'anomalie à gauche ([#327](https://github.com/dascritch/machincast/issues/327)), export en CSV ([#329](https://github.com/dascritch/machincast/issues/329)), filtre plein texte ([#393](https://github.com/dascritch/machincast/issues/393)), lignes alternées ([#412](https://github.com/dascritch/machincast/issues/412)), et lecture par pages des longues listes ([#383](https://github.com/dascritch/machincast/issues/383)).
- Les fiches : liste vide en avertissement, masquage plus explicite ([#328](https://github.com/dascritch/machincast/issues/328)), grisées pendant l'enregistrement et fermées quand il réussit ([#382](https://github.com/dascritch/machincast/issues/382)).
- La fiche d'un sonore : début et fin réglables sur la frise ([#330](https://github.com/dascritch/machincast/issues/330)), relations à retirer ([#331](https://github.com/dascritch/machincast/issues/331)), et l'analyse complète proposée, avec le retour aux valeurs du fichier ([#388](https://github.com/dascritch/machincast/issues/388)).
- Les préférences de l'interface et les paramètres du service, séparés selon ce qui redémarre la diffusion ([#389](https://github.com/dascritch/machincast/issues/389)) ; le seuil de silence à la page Crossfades ([#324](https://github.com/dascritch/machincast/issues/324)) ; le choix des cartes son au lancement ([#339](https://github.com/dascritch/machincast/issues/339)).
- Le statut des indexations de sonores ([#392](https://github.com/dascritch/machincast/issues/392)), et la fenêtre de version, avec ses liens ([#332](https://github.com/dascritch/machincast/issues/332)).
- Aide → « Votre installation », le document éditable de l'équipe, ouvert dans un éditeur de texte, et le lien de l'équipe ([#451](https://github.com/dascritch/machincast/issues/451), [#491](https://github.com/dascritch/machincast/issues/491)).
- Plus réactive : le VU-mètre se met en pause pendant la veille de la session, et les attentes ne figent plus la fenêtre ([#346](https://github.com/dascritch/machincast/issues/346), [#387](https://github.com/dascritch/machincast/issues/387), [#345](https://github.com/dascritch/machincast/issues/345), [#343](https://github.com/dascritch/machincast/issues/343)) ; plus stable ([#413](https://github.com/dascritch/machincast/issues/413), [#320](https://github.com/dascritch/machincast/issues/320)).

### Sauvegarde et reprise

- `Machin backup-db` exporte la base, aussi depuis Maintenance → Exporter la base… ; sur un poste neuf, `install.sh` propose de la réimporter ; la page Sauvegarde des paramètres du service copie aussi `machincast.toml` ([#347](https://github.com/dascritch/machincast/issues/347)).

### Installation et administration

- Les minuteurs du service : l'indexation rapide toutes les heures, et chaque jour, à l'heure réglée, la purge puis l'audit complet ([#455](https://github.com/dascritch/machincast/issues/455)).
- Le poste d'antenne ne s'éteint, ne redémarre ni ne se met en veille sans le mot de passe d'un administrateur ([#448](https://github.com/dascritch/machincast/issues/448)).
- `Machin grant-read` fait lire les sonores au service ; la désinstallation ne retire jamais un répertoire qui contient des sonores ([#381](https://github.com/dascritch/machincast/issues/381), [#430](https://github.com/dascritch/machincast/issues/430)).
- `Machin logs` suit le journal du service ([#459](https://github.com/dascritch/machincast/issues/459)) ; les démarrages et arrêts des programmes sont notés ([#341](https://github.com/dascritch/machincast/issues/341)) ; un plantage laisse un rapport ([#342](https://github.com/dascritch/machincast/issues/342)).
- Le verrou de l'indexation par mode : rapide et complète peuvent tourner ensemble ([#401](https://github.com/dascritch/machincast/issues/401)).

### Documentation et qualité

- La documentation relue d'un bout à l'autre ([#461](https://github.com/dascritch/machincast/issues/461)), précisée ([#338](https://github.com/dascritch/machincast/issues/338)), le document d'architecture arc42 ([#446](https://github.com/dascritch/machincast/issues/446)), et le guide de contribution renommé `CONTRIBUTING.md` ([#456](https://github.com/dascritch/machincast/issues/456)).
- La qualité du code : dépendances verrouillées, fonctions et classes découpées, requêtes regroupées, tests plus robustes ([#340](https://github.com/dascritch/machincast/issues/340), [#390](https://github.com/dascritch/machincast/issues/390), [#437](https://github.com/dascritch/machincast/issues/437), [#438](https://github.com/dascritch/machincast/issues/438), [#439](https://github.com/dascritch/machincast/issues/439), [#440](https://github.com/dascritch/machincast/issues/440), [#441](https://github.com/dascritch/machincast/issues/441), [#442](https://github.com/dascritch/machincast/issues/442), [#443](https://github.com/dascritch/machincast/issues/443), [#444](https://github.com/dascritch/machincast/issues/444), [#445](https://github.com/dascritch/machincast/issues/445), [#384](https://github.com/dascritch/machincast/issues/384), [#470](https://github.com/dascritch/machincast/issues/470)) ; des tests ciblés par ticket ([#408](https://github.com/dascritch/machincast/issues/408)) et le flux des branches `preprod`, `qualif`, `main` ([#480](https://github.com/dascritch/machincast/issues/480)).

### Merci

À Xavier Mouton-Dubosc ([dascritch](https://github.com/dascritch)), *broadcasting manager* de [Radio &lt;FMR&gt; 89.1 Toulouse](https://radio-fmr.net), qui a demandé chacune de ces améliorations, signalé chaque problème et relu chaque changement.

## 0.9.0 — 2026-10-28

Première version publiée, avant la 1.0 : tout ce que fait MachinCast, fonctionnalité par fonctionnalité.

### Diffusion à l'antenne : Machin player

- L'événement actif, selon les priorités et les horaires de la grille ([#12](https://github.com/dascritch/machincast/issues/12)), et le choix d'un sonore dans une banque, séquentielle ou aléatoire ([#13](https://github.com/dascritch/machincast/issues/13)).
- Le déroulé de la liste de lecture d'un événement, et les transitions d'un événement à l'autre ([#14](https://github.com/dascritch/machincast/issues/14)), par la boucle de diffusion ([#88](https://github.com/dascritch/machincast/issues/88)).
- Le moteur audio GStreamer, avec crossfades ([#15](https://github.com/dascritch/machincast/issues/15)), et la position des fondus par rapport aux silences d'un sonore ([#234](https://github.com/dascritch/machincast/issues/234)).
- Les streams, leur chute et leur reprise, et leur événement de secours ([#16](https://github.com/dascritch/machincast/issues/16)).
- L'airplay et le log ([#17](https://github.com/dascritch/machincast/issues/17)), avec les débuts et fins d'événements et de séquences ([#153](https://github.com/dascritch/machincast/issues/153)).
- L'expiration automatique des sonores ([#18](https://github.com/dascritch/machincast/issues/18)).
- Le masquage des métadonnées, et les sorties : airplay en CSV, playlist `.pls` et page HTML publique ([#19](https://github.com/dascritch/machincast/issues/19)).
- La socket d'état, que suit l'interface ([#20](https://github.com/dascritch/machincast/issues/20)).
- La simulation d'une période de diffusion ([#21](https://github.com/dascritch/machincast/issues/21)).
- La banque « ne pas répéter » ([#63](https://github.com/dascritch/machincast/issues/63)), et les séquences, suites de sonores et de banques réutilisables ([#99](https://github.com/dascritch/machincast/issues/99)).
- La playlist immédiate : le prochain sonore et ceux qui suivent, réservés à l'avance ([#228](https://github.com/dascritch/machincast/issues/228)).
- Un sonore joué sans ses silences au début et à la fin ([#146](https://github.com/dascritch/machincast/issues/146)).
- L'analyse au dernier moment d'un sonore jamais vérifié en entier ([#181](https://github.com/dascritch/machincast/issues/181)).
- Le blanc dans un sonore, noté, et qui peut faire passer au secours ([#122](https://github.com/dascritch/machincast/issues/122)).
- Le nom de MachinCast dans le réglage du son du bureau, sous PipeWire et PulseAudio ([#296](https://github.com/dascritch/machincast/issues/296)).

### Programmation et antenne, depuis l'interface

- L'écran d'accueil : sonore en cours, prochain sonore, airplay ([#23](https://github.com/dascritch/machincast/issues/23), [#144](https://github.com/dascritch/machincast/issues/144)), avec les frises du sonore en cours et du suivant ([#230](https://github.com/dascritch/machincast/issues/230)), les sonores à venir, et un onglet Airplay réglable et exportable ([#244](https://github.com/dascritch/machincast/issues/244)).
- Le VU-mètre de l'antenne, avec ses voyants « Saturation » et « Blanc » ([#24](https://github.com/dascritch/machincast/issues/24), [#191](https://github.com/dascritch/machincast/issues/191)).
- Le pilotage du service de diffusion ([#25](https://github.com/dascritch/machincast/issues/25)).
- L'interruption de l'antenne : sauter le sonore, la séquence ou l'événement ([#104](https://github.com/dascritch/machincast/issues/104)), et avancer l'événement suivant ([#257](https://github.com/dascritch/machincast/issues/257)).
- Le calendrier de la grille ([#36](https://github.com/dascritch/machincast/issues/36)), à la semaine ([#118](https://github.com/dascritch/machincast/issues/118)), aux couleurs des types d'événements ([#293](https://github.com/dascritch/machincast/issues/293)), en onglet permanent ([#307](https://github.com/dascritch/machincast/issues/307)).
- Sauter une session d'un événement récurrent, et la rétablir ([#273](https://github.com/dascritch/machincast/issues/273), [#295](https://github.com/dascritch/machincast/issues/295)).
- Une modification de la grille vaut aussitôt à l'antenne ([#266](https://github.com/dascritch/machincast/issues/266)).
- La garantie d'un fil musical ([#39](https://github.com/dascritch/machincast/issues/39)), et les suggestions au lancement ([#119](https://github.com/dascritch/machincast/issues/119), [#231](https://github.com/dascritch/machincast/issues/231)).
- L'écran des incidents ([#35](https://github.com/dascritch/machincast/issues/35)) et l'écran de simulation ([#37](https://github.com/dascritch/machincast/issues/37)).

### Sonores, banques, séquences, événements et feeds

- Les listes avec recherche ([#26](https://github.com/dascritch/machincast/issues/26)), la sélection multiple ([#114](https://github.com/dascritch/machincast/issues/114)), le tri des durées, des dates et des priorités ([#272](https://github.com/dascritch/machincast/issues/272), [#302](https://github.com/dascritch/machincast/issues/302)), et la recherche globale ([#27](https://github.com/dascritch/machincast/issues/27), [#105](https://github.com/dascritch/machincast/issues/105)).
- Les fiches d'un sonore ([#28](https://github.com/dascritch/machincast/issues/28), [#125](https://github.com/dascritch/machincast/issues/125)), d'une banque ([#31](https://github.com/dascritch/machincast/issues/31), [#143](https://github.com/dascritch/machincast/issues/143)), d'un événement ([#32](https://github.com/dascritch/machincast/issues/32), [#140](https://github.com/dascritch/machincast/issues/140)) et d'une séquence ([#112](https://github.com/dascritch/machincast/issues/112), [#138](https://github.com/dascritch/machincast/issues/138)), avec leurs erreurs de saisie mises en avant ([#270](https://github.com/dascritch/machincast/issues/270)).
- Les feeds, adresses de streams réutilisables ([#34](https://github.com/dascritch/machincast/issues/34), [#252](https://github.com/dascritch/machincast/issues/252)).
- L'ajout de sonores ([#30](https://github.com/dascritch/machincast/issues/30)), et la duplication d'un événement, d'une séquence ou d'une banque ([#130](https://github.com/dascritch/machincast/issues/130)).
- La suppression avec ses références ([#33](https://github.com/dascritch/machincast/issues/33)), différée et restaurable ([#267](https://github.com/dascritch/machincast/issues/267)) ; un fichier sonore n'est jamais supprimé ([#96](https://github.com/dascritch/machincast/issues/96)).
- Les durées minimale et maximale des sonores d'une banque ([#147](https://github.com/dascritch/machincast/issues/147), [#210](https://github.com/dascritch/machincast/issues/210)).
- La pré-écoute sur une sortie distincte ([#29](https://github.com/dascritch/machincast/issues/29), [#116](https://github.com/dascritch/machincast/issues/116)), avec la frise du fichier ([#224](https://github.com/dascritch/machincast/issues/224)), depuis toute ligne de sonore ([#226](https://github.com/dascritch/machincast/issues/226)), et la pré-écoute de l'antenne ([#245](https://github.com/dascritch/machincast/issues/245), [#256](https://github.com/dascritch/machincast/issues/256)).
- Les textes saisis nettoyés à l'enregistrement ([#108](https://github.com/dascritch/machincast/issues/108)).

### L'interface au quotidien

- Le menu général ([#117](https://github.com/dascritch/machincast/issues/117)) et les préférences : crossfades par défaut, périphériques, seuils ([#145](https://github.com/dascritch/machincast/issues/145)).
- Les onglets ouverts à la demande ([#180](https://github.com/dascritch/machincast/issues/180)), leurs raccourcis clavier ([#192](https://github.com/dascritch/machincast/issues/192)), et leur rafraîchissement ([#148](https://github.com/dascritch/machincast/issues/148)).
- Les colonnes des tableaux, ajustées, réordonnables, masquables et retenues ([#207](https://github.com/dascritch/machincast/issues/207)).
- Les emoji qui soulignent l'intention des actions ([#294](https://github.com/dascritch/machincast/issues/294)).
- L'icône de l'application, au choix, et le raccourci de bureau ([#62](https://github.com/dascritch/machincast/issues/62), [#111](https://github.com/dascritch/machincast/issues/111), [#213](https://github.com/dascritch/machincast/issues/213)).

### Indexation des sonores

- La vérification d'un fichier par décodage complet, et sa durée ([#7](https://github.com/dascritch/machincast/issues/7)) ; la lecture de ses tags ([#8](https://github.com/dascritch/machincast/issues/8)) ; son type réel ([#121](https://github.com/dascritch/machincast/issues/121)).
- L'indexation récursive des répertoires de banques ([#9](https://github.com/dascritch/machincast/issues/9)), qui repère les fichiers supprimés, déplacés ou modifiés ([#10](https://github.com/dascritch/machincast/issues/10)), et ajoute ou retire un sonore d'une banque selon sa durée ([#195](https://github.com/dascritch/machincast/issues/195)).
- Le document d'audit des anomalies, en CSV et HTML ([#11](https://github.com/dascritch/machincast/issues/11)), et le journal de l'indexation ([#120](https://github.com/dascritch/machincast/issues/120)).
- Les états d'un sonore ([#66](https://github.com/dascritch/machincast/issues/66)), l'indexation rapide et l'audit complet ([#69](https://github.com/dascritch/machincast/issues/69)), optimisé ([#206](https://github.com/dascritch/machincast/issues/206)).
- L'indexation lancée depuis l'interface ([#38](https://github.com/dascritch/machincast/issues/38)).

### Installation et administration

- Le script d'installation `install.sh` ([#40](https://github.com/dascritch/machincast/issues/40)), qui interrompt les programmes en cours ([#254](https://github.com/dascritch/machincast/issues/254)), et le service de diffusion systemd ([#22](https://github.com/dascritch/machincast/issues/22)).
- La commande `Machin` : appel des programmes, aide et autocomplétion ([#6](https://github.com/dascritch/machincast/issues/6)), et la configuration `machincast.toml` ([#2](https://github.com/dascritch/machincast/issues/2), [#76](https://github.com/dascritch/machincast/issues/76)).
- La base PostgreSQL, et un rôle par programme ([#3](https://github.com/dascritch/machincast/issues/3), [#4](https://github.com/dascritch/machincast/issues/4)).
- La maintenance de la base : sauvegarde, schéma, optimisation ([#127](https://github.com/dascritch/machincast/issues/127)), et le désherbage de ce qui dépasse la durée de péremption ([#268](https://github.com/dascritch/machincast/issues/268), [#269](https://github.com/dascritch/machincast/issues/269)).
- Les informations de chaque version publiée : nouveautés au lancement, version, guide de la release ([#208](https://github.com/dascritch/machincast/issues/208)), et son archive `.tar.gz` ([#41](https://github.com/dascritch/machincast/issues/41)).

### Merci

À Xavier Mouton-Dubosc ([dascritch](https://github.com/dascritch)), *broadcasting manager* de [Radio &lt;FMR&gt; 89.1 Toulouse](https://radio-fmr.net), qui a demandé chacune de ces fonctionnalités, signalé chaque problème et relu chaque changement.
