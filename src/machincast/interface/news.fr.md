<!--
Les nouveautés de chaque version publiée de MachinCast, pour l'équipe de l'antenne
(https://github.com/dascritch/machincast/issues/208), en français : l'interface les montre dans une session française,
au premier lancement qui découvre la version, et dans Aide → Version. Leur traduction anglaise, news.md, se montre dans
toute autre langue (https://github.com/dascritch/machincast/issues/369). Une section par version, la plus récente
d'abord, titrée « ## <version> — <AAAA-MM-JJ> », la même que dans RELEASE.fr.md et news.md. Ce qui précède la première
section n'est pas montré. Procédure : doc/fr/developpement/release.md.
-->

## 0.9.4 — 2026-12-21

- **Les fondus** se corrigent : un sonore trop fort à son bord ne se fond plus, la position du fondu se règle dans sa fiche, et l'onglet Antenne montre, pendant un crossfade, le sonore sortant à gauche et l'entrant à droite.
- **Les formes d'onde** ne figent plus l'interface, même pour un sonore de plus d'une heure : elles se dessinent en tâche de fond et se gardent d'une ouverture à l'autre.
- **L'onglet Antenne** montre les bornes jouées, les fondus et le gain appliqué du sonore en cours et du suivant, ses décomptes se rafraîchissent au dixième de seconde, et « Régénérer les prochains titres » est dans le menu Diffusion.
- **La fiche d'un sonore** déplace sur sa frise les curseurs de lecture et de fondu.
- **La grille** commence son jour à 0 h, 2 h, 4 h ou 6 h, sa semaine le dimanche ou le lundi, et une vue « Semaine type » montre toutes les récurrences ; le calendrier de l'intranet se lit sur un téléphone.
- **La normalisation du niveau** a ses préréglages, et enregistre ses réglages sans figer l'interface.
- **La fenêtre d'un plugin** n'a plus de bouton « Fermer » : « Enregistrer » ne s'allume qu'après un changement.
- **La prise en main** se lance à la fin d'une installation neuve, et ne recrée plus ce qui existe déjà.
- **Ctrl+Q** ferme l'interface, et Ctrl+W l'onglet ou la fenêtre en cours.

## 0.9.3 — 2026-12-14

- **L'onglet Antenne** rassemble en un seul tableau ce qui vient de passer, ce qui passe et ce qui va passer ; le statut de diffusion se colore, et le moniteur de l'antenne montre la forme d'onde du direct.
- **Les menus du direct** sont regroupés, avec des icônes ; la recherche insère un sonore juste après celui en cours, et chaque onglet a son aide.
- **Les entrées audio du studio** se jouent à l'antenne comme un feed, avec leur VU-mètre et leur pré-écoute.
- **Les plugins** ajoutent des fonctions, activées une par une : émissions en alternance, rediffusions, imprévu vers un feed, stream vers un relais, calendrier à imprimer, couleurs des émissions, cartouchier, normalisation du niveau, station ID…
- **L'intranet** montre l'antenne en direct et le calendrier, depuis un navigateur du réseau de la radio, après une connexion validée au pupitre.
- **L'onglet Événements** donne la prochaine diffusion de chaque émission, et le calendrier décale une session ; l'airplay s'exporte entre deux moments du passé.
- **Maintenance** montre l'espace disque, les éléments supprimés à rétablir, et vérifie la grille.

## 0.9.1 — 2026-11-23

- **MachinCast parle votre langue** : français ou anglais, selon la session.
- **L'onglet Antenne** montre si la diffusion tourne, et le menu Diffusion permet de revenir au début du sonore, de recommencer l'événement, ou de couper l'antenne par le secours ou un feed.
- **Un « imprévu »** passe avant tout le reste de la grille, et chaque événement choisit ce qu'il fait à la fin de sa liste.
- **Une banque peut suivre l'ordre du nom des fichiers**, de A à Z ou de Z à A : la rotation se prépare en nommant les fichiers.
- **Les onglets** se retrouvent au lancement, se déplacent, et répondent à Ctrl+W (fermer), Ctrl+S (enregistrer), Ctrl+Entrée (enregistrer et fermer) et Ctrl+Maj+T (rouvrir).
- **Les listes** se filtrent, s'exportent en CSV et s'alternent en couleurs ; la pré-écoute a sa propre fenêtre.
- **La fiche d'un sonore** règle son début et sa fin sur la frise, et propose sa vérification complète.
- **Aide → Votre installation** ouvre le document de votre équipe, à compléter, et **Maintenance → Exporter la base…** en fait une sauvegarde.

## 0.9.0 — 2026-10-28

Bienvenue dans la première version publiée de MachinCast !

- **L'antenne tourne seule** : fil musical, émissions, spéciaux et streams s'enchaînent selon la grille, avec leurs crossfades. Un stream qui tombe laisse la place à son secours, puis reprend l'antenne.
- **L'accueil suit l'antenne** : sonore en cours et prochain, avec leur frise, sonores à venir, airplay, et le VU-mètre de la sortie. Un clic droit saute un sonore ou avance l'événement suivant.
- **La grille se programme ici** : événements, séquences, banques, sonores et feeds, chacun avec sa fiche, et le calendrier de la semaine, où une session se saute pour les vacances.
- **Pré-écouter** un sonore, ou l'antenne, au casque, sans rien changer à la diffusion.
- **Les incidents** de la diffusion se lisent dans leur onglet ; un sonore qui ne donne plus de son peut être remplacé aussitôt (Préférences, page Audio).
- **Aide → Documentation** ouvre le guide de l'antenne de cette version, et **Aide → Version** redonne ces nouveautés.
