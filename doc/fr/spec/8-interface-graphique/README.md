# 8. Interface graphique

Python, PySide6 (Qt 6.10.2, version de Kubuntu 26.04 LTS).

**Style du bureau** ([#728](https://github.com/dascritch/machincast/issues/728), `machincast.interface.desktop_style`) : sous KDE (`XDG_CURRENT_DESKTOP`), l'interface se dessine par les greffons de Qt du système, le style (Breeze, ou celui que choisit le compte) et le thème de Plasma, `plasma-integration` : menus, survols, espacements, police, icônes et sélecteur de fichiers sont ceux des applications de KDE.
Le Qt de PySide6, installé par pip, ne les cherche pas dans le système : `desktop_style.install` ajoute leur répertoire aux siens (`/usr/lib/<architecture>-linux-gnu/qt6/plugins`), en dernier, avant la création de l'application.
Ils se lient à l'ABI interne de Qt, qui change à chaque correctif : ils ne servent qu'à la version exacte du Qt de PySide6, que `pyproject.toml` fixe à celle de Kubuntu : le système doit avoir `libQt6Core.so.6.10.2`.
À une autre version, ils empêcheraient l'interface de s'ouvrir : elle garde alors Fusion, le style de Qt, et le journal le dit (« Style de KDE non chargé : le système n'a pas Qt 6.10.2 »).
Les autres bureaux gardent Fusion ; `QT_STYLE_OVERRIDE=Fusion` le force sous KDE.
**Une seule interface ouverte** ([#1111](https://github.com/dascritch/machincast/issues/1111), `machincast.interface.only_window`), par compte, par écran et par fichier de configuration, un lien valant sa cible.
L'écran est `WAYLAND_DISPLAY`, sinon `DISPLAY` : une session Wayland et une connexion `ssh -X` d'un autre poste ont chacune leur interface.
L'option `interface.single_instance`, « Instance unique de l'interface (évite de l'ouvrir deux fois) » dans les préférences, page « Interface », est cochée par défaut ; décochée, chaque lancement ouvre sa fenêtre.
Connectée à la base, l'interface prend, avant d'ouvrir sa fenêtre, l'adresse d'une socket Unix abstraite, que le noyau n'accorde qu'une fois, sans fichier, et rend dès que le programme s'arrête, même tué.
Un second lancement trouve l'adresse prise : la première ramène sa fenêtre, même réduite, et le second se termine avec le code 0.
Il l'attend 15 secondes, le temps qu'elle finisse de s'ouvrir ; sans réponse, il ouvre sa propre fenêtre, et le journal le dit.
Sous Wayland, il lui confie le jeton d'activation que le bureau lui a donné (`XDG_ACTIVATION_TOKEN`), sans lequel une fenêtre ne passe pas devant : elle demande alors l'attention dans la barre des tâches.
**Arrêt par un signal** ([#1117](https://github.com/dascritch/machincast/issues/1117), `machincast.interface.stop_signals`) : `Ctrl-C` dans son terminal, ou SIGTERM, ferme l'interface comme sa croix.
Une fiche modifiée pose sa question, et peut refuser ; une boîte de dialogue ouverte attend d'abord sa réponse, et le journal le dit.
**Base de données inaccessible** ([#1230](https://github.com/dascritch/machincast/issues/1230), `machincast.interface.lost_database`) : presque tous les écrans partagent une connexion, ouverte au lancement.
Coupée, un cadre au liseré rouge, celui d'une fiche refusée (`machincast.interface.error_frame`), dit « Base de données inaccessible. » au-dessus des onglets, en quelques secondes, et le journal le dit une fois.
Le contenu de chaque onglet est grisé, le bandeau des connexions à distance et les menus aussi, avec leurs raccourcis (`MainWindow._needing_database`) ; restent « Onglets », « Quitter » et « Aide ».
On circule entre les onglets ouverts, qui gardent ce qu'ils montraient, saisie d'une fiche comprise : plus rien ne se relit, ni au changement d'onglet, ni par F5.
L'onglet Antenne suit toujours la diffusion, par la socket d'état.
Une fenêtre à part déjà ouverte, comme la pré-écoute, garde ses propres messages.
**Retour de la base** ([#1229](https://github.com/dascritch/machincast/issues/1229)) : un fil à part tente une connexion neuve toutes les 2 secondes, sans figer l'écran.
Ouverte, avec le rôle de l'interface, elle remplace la perdue pour tous les adaptateurs, la grille et les dépôts des plugins, sections de fiches déjà ouvertes comprises (`machincast.interface.database_link_postgres`).
Le cadre rouge disparaît, ce que la panne avait grisé ne l'est plus, l'onglet affiché se relit, sauf une fiche modifiée, et la barre d'état annonce « Base de données retrouvée. ».
Un enregistrement coupé en route n'est jamais rejoué : la fiche l'a refusé, et l'utilisateur recommence.
**Survol** (`machincast.interface.row_hover`) : dans un tableau qui se choisit par lignes, le survol teinte la ligne entière, et non la seule cellule sous la souris ; Fusion n'en dessine aucun.
**Hauteur des tableaux** ([#1032](https://github.com/dascritch/machincast/issues/1032), `machincast.interface.table_height`) : un tableau, un arbre ou une liste montre toujours au moins 5 lignes entières, en plus de ses titres et de sa barre de défilement, selon le style et la police.
Seul le tableau des sonores de l'onglet Antenne se tasse davantage (§ 8.1) : l'onglet Airplay les montre tous.
Dans un écran qui défile (fiches, préférences, paramètres du service, fenêtre d'un plugin, « Espace disque » et « Vérifier la grille », onglets « API » et « Simulation »), une poignée sous chaque tableau (`table_height.Handle`) change sa hauteur, et la page s'allonge d'autant ; un double-clic rend la hauteur d'origine.
La hauteur choisie est gardée pour le compte, dans `vues.ini`, groupe `hauteurs`, sous le nom de l'écran et du tableau ; elle ne descend ni sous 5 lignes, ni sous la place que la page laisse au tableau.
Un tableau seul dans son onglet ou sa fenêtre en suit la taille, sans poignée.
**Blocs titrés** (`machincast.interface.sections`, qu'appelle `forms.align`), dépliables ou non, sous tout style : sans cadre ; leur titre, à gauche, en gras ([#996](https://github.com/dascritch/machincast/issues/996)), à la taille des autres textes, puis un trait jusqu'au bord, comme les sections des applications de KDE ; Breeze centrerait ce titre, et le grossirait.
Celui qui a le focus est souligné, dans la couleur de mise en évidence du thème.
Un bloc dépliable a devant son titre la flèche du style, vers le bas déplié, vers la droite replié ; replié, son résumé suit son titre, en maigre, et se coupe par « … », sans élargir l'écran, s'il est plus long que le bloc.
Sur l'onglet Antenne, des lignes verticales séparent « Sonore en cours », « Antenne » et « Prochain sonore », et leurs titres n'ont pas de trait (propriété `untraced` de l'écran .ui).
Ailleurs, un trait vertical sépare deux colonnes tant qu'elles sont côte à côte ([#996](https://github.com/dascritch/machincast/issues/996), `scrolling.separate`) : fiches d'un événement, d'un sonore, d'une banque et d'une séquence, réglages par défaut des préférences, fenêtre du plugin « Push ».
Il disparaît dans une fenêtre trop étroite, où elles passent l'une sous l'autre.
Les autres encarts gardent le titre de leur style.
**Formulaires** (`machincast.interface.forms`) : un intitulé est à la hauteur du texte de son champ, même plus haut que lui ou suivi d'un bouton ; des cases à cocher en intitulés s'alignent à gauche, l'une sous l'autre.
Les intitulés du sonore en cours et du prochain sonore s'alignent aussi à gauche ; ailleurs, le style les place, à droite sous KDE.
**Onglets** (`machincast.interface.tab_widget`) : le titre de l'onglet ouvert n'est souligné que si la barre d'onglets a reçu le focus du clavier.

**Conformation des textes** ([#108](https://github.com/dascritch/machincast/issues/108), `machincast.conformation.conform`) : les noms (interne et public) des événements, séquences, banques et feeds, l'artiste, le titre et les métadonnées musicales des sonores saisis dans une fiche sont conformés à l'enregistrement : tout espace Unicode (tabulation, retour à la ligne, espace insécable, espace fine…) devient une espace simple, les espaces de début et de fin sont retirées et jamais deux ne se suivent ; les caractères de contrôle, les sélecteurs de variante, les caractères spéciaux (U+FFF0 à U+FFFF), les caractères à usage privé, les caractères non attribués et les espaces sans largeur (U+200B, U+FEFF) sont supprimés.
Rien d'autre n'est changé : accents, écritures non latines et emoji restent tels quels.
Les chemins et les adresses ne le sont jamais.
Une fiche compare des textes conformés : un texte relu tel qu'en base, non conforme, n'est pas une modification.

**Intention des actions** ([#294](https://github.com/dascritch/machincast/issues/294), `machincast.interface.intents`) : un bouton, une entrée de menu, général ou contextuel, ou la réponse d'une question commence par ➕ quand il ajoute des lignes à un tableau (« ➕ Ajouter des sonores… », « ➕ Ajouter à des banques… », « ➕ Ajouter » du choix), par ➖ quand il en retire (« ➖ Retirer l'élément », « ➖ Retirer de banques… », « ➖ Retirer quand même »), par ❌ quand il supprime une fiche, ou le confirme (« ❌ Supprimer… », « ❌ Supprimer »).
L'emoji est dans le texte, suivi d'une espace : sa couleur est celle de la police d'emoji du poste, sans teinte propre, Qt ne colorant pas une partie du texte d'un bouton.
Les titres des fenêtres et des questions n'en ont pas (`Action.title`, `without_intent`).

## Pages de ce chapitre

- [8.1 Écran par défaut](8.1-ecran-par-defaut.md)
- [8.2 Recherche et navigation](8.2-recherche-et-navigation.md)
- [8.3 Écran de détails d'un sonore](8.3-ecran-sonore.md)
- [8.4 Écran de détails d'une banque](8.4-ecran-banque.md)
- [8.5 Écran de détails d'un événement](8.5-ecran-evenement.md)
- [8.6 Écran des incidents](8.6-ecran-incidents.md)
- [8.7 Écran de simulation](8.7-ecran-simulation.md)
- [8.8 Ajout d'un sonore](8.8-ajout-sonore.md)
- [8.9 Suppression](8.9-suppression.md)
- [8.10 Fil musical garanti](8.10-fil-musical-garanti.md)
- [8.11 Menu](8.11-menu.md)
- [8.12 Écran de détails d'une séquence](8.12-ecran-sequence.md)
- [8.13 Feeds de streams](8.13-feeds.md)
- [8.14 Duplication](8.14-duplication.md)
- [8.15 Onglet API](8.15-onglet-api.md)
- [8.16 Onglet Enchaînements](8.16-onglet-enchainements.md)
