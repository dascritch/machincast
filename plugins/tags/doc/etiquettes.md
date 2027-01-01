# Étiquettes

Le plugin « Étiquettes » décrit les sonores avec vos propres mots : « rockabilly », « calme », « 120bpm »…
Chaque étiquette a un type, que vous nommez aussi : « Genre », « Ambiance », « Tempo »…

## Poser des étiquettes à un sonore

1. Ouvrir la fiche du sonore, un fichier ou un stream.
2. Dans l'encart **Étiquettes**, sous « Métadonnées », taper quelques lettres dans **Ajouter une étiquette…**
	Les étiquettes qui existent se proposent, avec leur type, sans tenir compte des majuscules ni des accents.
	Taper le nom d'un type propose toutes les siennes.
3. En choisir une, ou taper son nom entier puis Entrée.
4. Enregistrer la fiche.

Chaque étiquette du sonore se lit dans sa pilule, avec son type : « Ambiance : festif ».
Son **×** la retire.
Rien ne change avant l'enregistrement de la fiche, et **Annuler les modifications** les rend telles qu'elles étaient.

Replié, l'encart montre encore les étiquettes, après son titre.

## Étiqueter plusieurs sonores à la fois

Dans la liste des sonores, la fiche d'une banque ou une recherche, choisir les sonores (Ctrl ou Maj pour plusieurs), puis un clic droit sur l'un d'eux :

- **Ajouter une étiquette…** ouvre la même saisie, pour tous ces sonores.
	Choisir l'étiquette l'ajoute aussitôt à ceux qui ne l'ont pas.
- **Retirer une étiquette** montre celles que ces sonores portent, chacune avec leur nombre : « Ambiance : festif (12) ».
	En choisir une la retire de ces sonores, après confirmation s'il y en a plusieurs.

La barre d'état dit combien de sonores ont changé.
Ces deux actions s'enregistrent aussitôt, sans passer par une fiche.

Dans une recherche, elles valent pour les seuls sonores parmi les résultats choisis.
Dans une banque, un fichier qui vient d'y être déposé ne peut recevoir d'étiquette qu'une fois la banque enregistrée.

## Chercher par étiquette

L'entonnoir, au bout du champ de l'onglet Recherche (Ctrl+F), propose **Étiquette…**.
Une petite fenêtre demande laquelle, d'une phrase : « Seulement les sonores Ambiance : festif ».

- **Seulement** ne montre que les sonores qui la portent ; **Cacher**, tous les autres.
- **Sans étiquette** montre ceux qui n'en ont aucune, pour finir d'étiqueter une discothèque.
- Une seconde étiquette s'ajoute à la première : seuls restent les sonores qui portent les deux.

Le texte tapé restreint encore ; il n'est pas nécessaire.
Choisir ensuite les sonores trouvés pour les copier dans une banque, ou leur ajouter une étiquette d'un clic droit.

Le même entonnoir est dans la liste des sonores, le choix de sonores à ajouter à une banque, l'airplay et la simulation ([Filtrer un tableau](../../../doc/fr/utilisateur/listes.md#filtrer-un-tableau)).
Une étiquette renommée garde son ancien nom dans une vue enregistrée, qui la trouve toujours.

## Créer une étiquette

Un nom que rien ne propose est nouveau : la fiche demande son type.
Le choisir dans la liste, ou en écrire un autre, puis cliquer sur **Créer**.
Si le nom n'est que le début d'une étiquette qui existe, comme « cal » pour « calme », Entrée demande aussi son type.

L'étiquette, et son type s'il est nouveau, ne sont créés qu'à l'enregistrement de la fiche.
Un nom tapé mais pas ajouté refuse l'enregistrement, pour ne pas se perdre : l'ajouter, ou l'effacer.

« Calme » et « calme » sont la même étiquette.

Une étiquette retirée de son dernier sonore se propose encore, jusqu'à ce qu'elle soit supprimée.

## Gérer les types et les étiquettes

Menu **Plugins → Étiquettes…** : la fenêtre montre chaque type, puis ses étiquettes, avec le nombre de sonores de chacune.
Chaque changement s'enregistre aussitôt.

- **Renommer** : double-cliquer sur un nom, ou le choisir puis cliquer sur **Renommer**, l'écrire, puis Entrée.
	Le nom d'une autre étiquette du même type propose de **réunir** les deux : l'une disparaît, et ses sonores reçoivent l'autre.
- **Supprimer…** : l'étiquette quitte tous ses sonores, après une confirmation qui dit combien la portent.
	Un type se supprime une fois ses étiquettes supprimées.
- **Une seule par sonore** : cochée pour un type, un sonore n'en porte qu'une étiquette, et en poser une autre la remplace.
	Tant que des sonores en portent plusieurs, la fenêtre le refuse et dit combien.

Un type grisé est réservé à un autre plugin, que dit son infobulle : ses étiquettes se lisent dans les fiches, mais seul ce plugin les change.

## Reprendre le genre écrit dans les fichiers

Beaucoup de fichiers disent déjà leur genre.
Menu **Plugins → Étiquettes…**, cocher **Poser en étiquette le genre écrit dans chaque fichier lu** : le type « Genre » est créé s'il manque, et chaque fichier lu ensuite par Machin indexer y reçoit son étiquette.

- L'option est décochée au départ, et vaut dès qu'elle est cochée, sans rien relancer.
- Un sonore déjà indexé ne la reçoit que si son fichier est relu : s'il change, ou par un audit complet qui relit tout, `Machin indexer --full-audit --force`.
- Le genre est repris tel qu'il est écrit : « Rock/Pop » fait une seule étiquette.
	S'il a été corrigé dans la fiche du sonore, c'est le genre corrigé qui est repris.
- **Une étiquette retirée à la main ne revient pas.**
	Seul un autre genre dans le fichier en pose une nouvelle, à la place de la précédente.
- Si le type n'accepte qu'une étiquette par sonore, celle que vous avez choisie reste.
- Le type peut être renommé : il reçoit toujours le genre des fichiers.
- Une étiquette renommée ou réunie à une autre garde ses sonores, mais le prochain fichier qui porte l'ancien nom la recrée.

Le fichier n'est jamais modifié.

Désactivé, le plugin ne montre plus les étiquettes ; elles reviennent telles quelles s'il est réactivé.
