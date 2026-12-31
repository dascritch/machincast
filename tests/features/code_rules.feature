# language: fr
Fonctionnalité: Règles d'écriture du code
	En tant que mainteneur,
	je veux que chaque PR soit vérifiée sur les règles d'écriture du code,
	afin qu'un écart soit vu avant la fusion.

	https://github.com/dascritch/machincast/issues/1017 : ces scénarios ne font que lire le code. La CI les joue à chaque
	PR, sans Qt, ni GStreamer, ni PostgreSQL ; un scénario qui demande l'un d'eux va dans base.feature.

	Scénario: Le code source ne lit l'heure et le hasard qu'à travers les modules dédiés
		Alors aucun fichier de src/ ne lit l'heure ni le hasard en dehors de machincast.clock et machincast.randomness

	Scénario: Le code source n'affiche rien par print : les messages passent par logging
		Alors aucun fichier de src/ n'appelle print

	Scénario: Le code source ne dessine qu'avec un QPainter ouvert par with, qui se ferme même sur une exception
		https://github.com/dascritch/machincast/issues/413 : une exception dans un paintEvent laissait son QPainter
		ouvert ; sous Wayland, le dessin suivant de la fenêtre plantait l'interface (SIGSEGV dans Qt).

		Alors aucun fichier de src/ ne crée de QPainter hors d'un bloc with

	Scénario: Un bouton « Annuler » dit toujours ce qu'il annule
		https://github.com/dascritch/machincast/issues/822, https://github.com/dascritch/machincast/issues/983 : « Annuler
		la suppression », jamais « Annuler » seul ; les saisies passent par dialogs.ask_text, qui demande ce mot.

		Alors aucun fichier de src/ ni des plugins n'a de bouton « Annuler » seul

	Scénario: Les chaînes Python ne sont jamais composées avec la notation %
		Alors aucun fichier Python du dépôt ne compose une chaîne ou un message de journal avec la notation %

	# Revue de https://github.com/dascritch/machincast/pull/100, https://github.com/dascritch/machincast/issues/103 :
	# chaque opérande d'un enchaînement de and ou de or est entre parenthèses. https://github.com/dascritch/machincast/issues/340 : ni expression
	# conditionnelle, ni elif, ni compréhension, ni continue.

	Plan du scénario: Le style des conditions se vérifie sur un extrait de code
		Quand je vérifie le style de l'extrait « <code> »
		Alors l'extrait est <verdict>

		Exemples:
			| code                                                  | verdict                                                         |
			| if (a) and (b): pass                                  | accepté                                                         |
			| if (actif is not None) and (f(actif)): pass           | accepté                                                         |
			| if a and (b): pass                                    | refusé : opérande sans parenthèses dans une condition enchaînée |
			| if (a) and f(b): pass                                 | refusé : opérande sans parenthèses dans une condition enchaînée |
			| x = ((a) or (b)) and (c)                              | accepté                                                         |
			| x = (a or b) and (c)                                  | refusé : opérande sans parenthèses dans une condition enchaînée |
			| x = (name) or ("")                                    | accepté                                                         |
			| x = name or ""                                        | refusé : opérande sans parenthèses dans une condition enchaînée |
			| f(a and b)                                            | refusé : opérande sans parenthèses dans une condition enchaînée |
			| assert (a) or (b)                                     | accepté                                                         |
			| y = a if b else c                                     | refusé : expression conditionnelle                              |
			| y = None if v is None else int(str(v))                | refusé : expression conditionnelle                              |
			| y = c\nif b: y = a                                    | accepté                                                         |
			| if a: pass\nelif b: pass                              | refusé : elif                                                   |
			| if a: pass\nelse:\n    if b: pass                     | accepté                                                         |
			| match a:\n    case 1: pass\n    case _: pass          | accepté                                                         |
			| y = [v for v in w]                                    | accepté                                                         |
			| y = {v for v in w}                                    | accepté                                                         |
			| y = {v: 1 for v in w}                                 | accepté                                                         |
			| y = [v for v in w if v]                               | accepté                                                         |
			| y = any(v for v in w)                                 | accepté                                                         |
			| y = [v for v in w if v if v]                          | refusé : compréhension trop complexe : imbriquée, à plusieurs for ou à plusieurs if |
			| y = [a for v in w for a in v]                         | refusé : compréhension trop complexe : imbriquée, à plusieurs for ou à plusieurs if |
			| y = [[a for a in v] for v in w]                       | refusé : compréhension trop complexe : imbriquée, à plusieurs for ou à plusieurs if |
			| y = any(v for v in w if v)                            | refusé : any() ou all() sur un générateur qui filtre            |
			| for v in w: y.append(v)                               | accepté                                                         |
			| for v in w:\n    if v: continue                       | refusé : continue                                               |
			| for v in w:\n    if v: break                          | accepté                                                         |

	Scénario: Tout le code Python du dépôt suit le style des conditions
		Alors aucun fichier Python de src/ ni de tests/ n'enfreint le style des conditions

	Scénario: Les variables des scripts bash s'écrivent avec accolades
		Alors aucun script bash du dépôt n'écrit une variable sans accolades

	Scénario: Chaque dépendance déclarée a sa version exacte dans constraints.txt
		Alors chaque dépendance de pyproject.toml, de développement comprise, a une version exacte dans constraints.txt
		Et install.sh passe constraints.txt à pip

	Scénario: Un « # noqa » sans effet est refusé, et la couverture suit les sous-processus
		Alors la configuration de ruff active la règle RUF100
		Et la configuration de coverage mesure les sous-processus

	Scénario: Une fonction trop complexe est refusée
		Alors la configuration de ruff active la règle C901, avec une complexité d'au plus 15

	Scénario: Un booléen se passe par son nom
		Alors la configuration de ruff active les règles FBT001 et FBT002 sur le code de src

	Scénario: L'interface ne dépend ni de la diffusion ni du moteur audio
		Alors l'interface n'importe ni la diffusion, ni son moteur, ni ses plans
		Et le paquet partagé n'importe ni Qt, ni GStreamer, ni le player, ni l'interface

	Scénario: Un plugin ne connaît d'un autre plugin que son contrat
		https://github.com/dascritch/machincast/issues/1138 : ses modules api et api_panel, celui-ci pour les champs Qt ; ni ses écrans, ni ses dépôts,
		ni ses adaptateurs. Son manifest le demande, à une version majeure près.
		Alors chaque plugin n'importe d'un autre que ses modules « api, api_panel »
		Et il demande cet autre plugin dans son manifest, avant sa version majeure suivante

	Scénario: Les écrans de l'interface reçoivent le son par un port
		https://github.com/dascritch/machincast/issues/1015 : un écran testé n'ouvre aucun élément de GStreamer.
		Alors dans l'interface, seuls les adaptateurs du son importent GStreamer

	Scénario: Les classes Qt de l'interface n'écrivent aucune requête
		Alors aucun module de l'interface qui importe Qt n'exécute de requête

	Scénario: Les requêtes SQL d'un binaire sont toutes dans son module de requêtes
		https://github.com/dascritch/machincast/issues/583 : player/queries.py, indexer/queries.py,
		intranet/queries.py, le paquet interface/queries/, admin_queries.py pour les programmes d'administration et
		shared/queries.py ; database.open_connection endosse le rôle. Ailleurs, ni execute, ni chaîne SQL.
		Alors aucune requête SQL n'est écrite ni exécutée hors des modules de requêtes

	Plan du scénario: Une jointure implicite se reconnaît
		https://github.com/dascritch/machincast/issues/780 : une jointure s'écrit JOIN … ON, ou CROSS JOIN. NATURAL et USING
		joignent sur le nom des colonnes : une colonne ajoutée plus tard change la requête sans qu'on y ait touché. La
		virgule entre deux tables perd sa condition dans WHERE.
		Alors la requête « <requête> » <verdict>

		Exemples:
			| requête                                                         | verdict                                |
			| SELECT 1 FROM sounds NATURAL JOIN feeds                         | a pour jointure implicite « NATURAL »  |
			| SELECT 1 FROM sounds NATURAL LEFT OUTER JOIN feeds              | a pour jointure implicite « NATURAL »  |
			| SELECT 1 FROM sounds JOIN feeds USING (id)                      | a pour jointure implicite « USING »    |
			| SELECT 1 FROM sounds s LEFT JOIN feeds AS f USING ( id, name )  | a pour jointure implicite « USING »    |
			| SELECT 1 FROM sounds s JOIN (SELECT id FROM feeds) f USING (id) | a pour jointure implicite « USING »    |
			| SELECT 1 FROM sounds, feeds WHERE feeds.id = sounds.feed_id     | a pour jointure implicite « virgule »  |
			| SELECT 1 FROM sounds s, feeds f WHERE f.id = s.feed_id          | a pour jointure implicite « virgule »  |
			| SELECT 1 FROM sounds s JOIN feeds f ON f.id = s.feed_id         | n'a que des jointures explicites       |
			| SELECT 1 FROM sounds s CROSS JOIN feeds f                       | n'a que des jointures explicites       |
			| SELECT extract(epoch FROM duration), title FROM sounds          | n'a que des jointures explicites       |
			| DELETE FROM bank_sounds b USING sounds s WHERE b.sound_id = s.id | n'a que des jointures explicites      |
			| ALTER TABLE banks ALTER COLUMN mode TYPE m USING mode::text::m  | n'a que des jointures explicites       |
			| REVOKE SELECT ON sounds FROM machincast_player, public;         | n'a que des jointures explicites       |

	Scénario: Toutes les jointures du dépôt sont explicites
		Alors aucune requête de src/, de plugins/, de tests/ ni de harness/ n'a de jointure implicite

	Plan du scénario: Une projection « * » se reconnaît
		https://github.com/dascritch/machincast/issues/1176 : une requête liste ses colonnes, toujours, sous
		toutes ses formes : table, vue, relation dérivée, alias. `count(*)` reste une fonction.
		Quand je vérifie la projection de la requête « <requête> »
		Alors la requête « <requête> » <verdict>

		Exemples:
			| requête                                  | verdict                     |
			| SELECT * FROM sounds                     | a une projection « * »      |
			| SELECT DISTINCT * FROM sounds            | a une projection « * »      |
			| SELECT s.* FROM sounds s                 | a une projection « alias.* » |
			| SELECT id, elements.* FROM sons elements | a une projection « alias.* » |
			| SELECT id, * FROM sounds                 | a une projection « * »      |
			| SELECT id, title FROM sounds             | n'a aucune projection       |
			| SELECT count(*) FROM sounds              | n'a aucune projection       |
			| SELECT count(*), count(*) FROM sounds    | n'a aucune projection       |

	Scénario: Aucune requête du dépôt ne projette « * »
		Alors aucune requête de src/, de plugins/, de tests/ ni de harness/ n'a de projection « * »

	Scénario: Une fonction publique longue est documentée, sans affectation à soi-même ni subprocess sans check
		Alors la configuration de ruff active les règles PLW0127 et PLW1510 sur le code de src
		Et chaque fonction publique de plus de 15 lignes a une docstring

	Scénario: Un test n'attend jamais une durée fixe sans la nommer
		Alors aucun test n'appelle qtbot.wait ni time.sleep hors d'une boucle d'attente, sauf par tests/waiting.py

	Scénario: Un fichier d'étapes partagées reste lisible
		Alors aucun fichier d'étapes partagées de tests/ ne dépasse 1500 lignes

	Scénario: Chaque module qui lit un son par playbin3 est surveillé contre les démarrages bloqués, ou dit pourquoi il s'en passe
		https://github.com/dascritch/machincast/issues/1212 : playbin3 se bloque parfois au démarrage, et la relance ajoutée
		à la pré-écoute avait manqué à l'antenne. Un nouveau module s'ajoute ici, et à blocked_start.feature.
		Alors les seuls modules de src/ et de plugins/ qui emploient playbin3 sont :
			| module                                                      | démarrage bloqué                               |
			| src/machincast/interface/playback_gstreamer.py              | blocked_start.feature : la pré-écoute          |
			| src/machincast/player/engine.py                             | blocked_start.feature : l'antenne              |
			| plugins/breaking_feed/src/machincast_breaking_feed/probe.py | dispensé : ne lit que des streams et des entrées audio |

	Plan du scénario: L'emploi de playbin3 se reconnaît
		Quand je cherche playbin3 dans le code « <code> »
		Alors ce code <verdict>

		Exemples:
			| code                                      | verdict             |
			| from machincast.audio import PLAYER       | emploie playbin3    |
			| audio.PLAYER                              | emploie playbin3    |
			| Gst.ElementFactory.make("playbin3", None) | emploie playbin3    |
			| Gst.parse_launch("playbin uri=file:///a") | emploie playbin3    |
			| from machincast.audio import create_output | n'emploie pas playbin3 |
			| erreur = "sans playbin3"                  | n'emploie pas playbin3 |
