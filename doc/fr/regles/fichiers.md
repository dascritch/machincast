# Règles — Fichiers

À lire avant d'écrire une ligne qui crée, change, déplace ou efface un fichier.

## Fichiers sonores

**Règle absolue** ([#96](https://github.com/dascritch/machincast/issues/96)) : MachinCast ne supprime jamais un fichier sonore, quels que soient les changements de son entrée dans la table `sounds` (état `missing`, `disabled`, `expired` ou `corrupt`, emplacement ou tags modifiés, ligne effacée).
Il ne le renomme, ne le déplace, ne le remplace et n'y écrit jamais non plus : les fichiers sonores ne sont que lus.
Supprimer un sonore, c'est supprimer sa ligne en base, jamais son fichier ; supprimer une banque, c'est supprimer sa ligne, jamais ses répertoires ni ce qu'ils contiennent ([#33](https://github.com/dascritch/machincast/issues/33)).

**Seule exception** ([#381](https://github.com/dascritch/machincast/issues/381)) : à `install.sh --service`, les répertoires de banque et les fichiers ajoutés qui sont dans un répertoire personnel, que le service de diffusion ne lit jamais, se déplacent vers `/home/machincast` si l'administrateur l'accepte explicitement, à chaque fois (`machincast.personal`).
Chaque ligne qui les déplace porte le commentaire `sonore déplacé avec accord :` (`protection.CONSENT_MARK`).
Rien d'autre ne déplace jamais un sonore.

**Deux créations**, à la demande de l'utilisateur : l'export d'une simulation en son ([#107](https://github.com/dascritch/machincast/issues/107)), et l'enregistrement d'une source en direct ([#733](https://github.com/dascritch/machincast/issues/733)).
C'est toujours un nouveau fichier, jamais à la place d'un fichier existant, jamais dans un répertoire de banque (`protection.bank_holding`).
Il s'écrit sous un nom provisoire, et `protection.create_sound` lui donne le sien une fois fini ; il ne va pas dans la liste des fichiers créés : MachinCast n'y touche plus, comme à tout sonore.
Rien d'autre ne crée un fichier sonore.

Les scénarios de protection vérifient, octet par octet, taille et date de modification comprises, que les fichiers d'une banque restent intacts après chaque changement de leur entrée, l'indexation rapide, l'audit complet, la diffusion et la simulation.

## Droits

MachinCast ne change jamais les droits d'un répertoire personnel (`~`), ni d'une arborescence du système (`/etc`, `/usr`, `/media`, `/mnt`…, `machincast.access.sensitive_tree`) ([#381](https://github.com/dascritch/machincast/issues/381)) ; `install.sh` ne lance jamais `setfacl`, `chmod` ni `chown`.

## Désinstallation

`install.sh` ne retire un répertoire que par `retirer_repertoires` ([#430](https://github.com/dascritch/machincast/issues/430)), qui garde le répertoire d'accueil des sonores, `/home/machincast`, même vide, et tout répertoire qui contient un fichier sonore (`EXTENSIONS_SONORES`, celles de `protection.SOUND_EXTENSIONS`, quelle que soit la casse) ; il dit ceux qu'il garde.

## Fichiers écrits par MachinCast

- Aucun programme ne supprime, ne renomme ni ne remplace de fichier, sauf les fichiers que MachinCast crée lui-même (socket d'état, fichiers temporaires des sorties, fichier de démarrage de `Machin dev`).
	Chacune de ces lignes porte, sur la ligne ou celle du dessus, le commentaire `fichier de MachinCast :` suivi du fichier concerné.
- Un scénario de [`protected_code.feature`](../../../tests/features/protected_code.feature), joué par la CI à chaque PR, refuse, dans `src/`, `bin/Machin` et `install.sh`, toute suppression, tout renommage ou tout remplacement sans cette justification (`machincast.protection.unjustified`) : en Python, `.unlink(`, `.rmdir(`, `.rename(`, `os.remove`, `os.unlink`, `os.rmdir`, `os.removedirs`, `os.rename`, `os.renames`, `os.replace`, `shutil.rmtree` et `shutil.move` ; en bash, `rm`, `rmdir`, `mv`, `unlink` et `shred`.
	`Path.replace` ne se distingue pas de `str.replace` : il est interdit, on écrit `os.replace` avec la justification.
- **Fichiers créés** ([#652](https://github.com/dascritch/machincast/issues/652)) : MachinCast ne modifie, ne remplace ni n'efface que les fichiers de sa liste, `fichiers-machincast.txt`, à côté de la configuration (`machincast.created_files`).
	Un fichier de configuration, de réglages ou de données à sauvegarder s'écrit par `created_files.write_text`, ou par `created_files.check` avant et `created_files.record` après ; il s'efface par `created_files.delete`.
	Les logs et les fichiers d'exécution (sockets, PID, rapports de plantage, fichiers temporaires) n'y vont pas.
	Le cache disque des formes d'onde (`WaveformCache`, [#945](https://github.com/dascritch/machincast/issues/945)) n'est pas dans cette liste : des mesures qui se recalculent, sous `$XDG_CACHE_HOME`, que sa taille borne et qu'il élague lui-même.
	`install.sh` passe par `verifier_le_fichier`, `inscrire` et `desinscrire`.
	Les tests posent leur liste dans leur répertoire (fixture `created_files_list`, variable `MACHINCAST_CREATED_FILES` pour les binaires qu'ils lancent), jamais à côté d'une configuration du dépôt.
- Tout fichier écrit par MachinCast passe d'abord par `machincast.protection.check_writing`, qui lève `ProtectedSoundFile` pour un chemin à l'extension d'un fichier sonore (`SOUND_EXTENSIONS`, celles que l'indexeur enregistre).
	La configuration refuse aussi ces chemins pour `outputs.*` et `player.state_socket`.
