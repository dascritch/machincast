# language: fr
Fonctionnalité: Documentation d'installation et definition of done
	En tant qu'administrateur du poste de diffusion,
	je veux un INSTALL.md fidèle à install.sh et aux commandes réelles de MachinCast,
	afin d'installer et de mettre à jour un poste sans connaître le code.

	INSTALL.md n'est pas exécuté par ces scénarios : ils vérifient que ce qu'il cite existe et reste cohérent
	avec install.sh (https://github.com/dascritch/machincast/issues/71).

	# ─── Documentation par langue (https://github.com/dascritch/machincast/issues/355) ───

	Scénario: Les documents de premier niveau sont en anglais, avec leur source française, et doc est rangé par langue
		Alors chaque document de premier niveau est en anglais, avec sa source française, et chacun mène à l'autre
		Et doc ne contient que des répertoires de langue, dont la source française doc/fr
		Et chaque lien relatif des documents de premier niveau et de doc/fr mène à un fichier du dépôt
		Et les ancres citées par les documents de premier niveau et de doc/fr mènent toutes à un titre du fichier visé

	Scénario: doc/en traduit toutes les pages de doc/fr, et chaque plugin a son guide et son README en anglais
		https://github.com/dascritch/machincast/issues/764 : les guides humains, la spécification, l'architecture, les
		règles et le guide du développement, sous les mêmes noms de pages ; un plugin, son README.en.md et un
		<guide>.en.md à côté de chaque guide de son répertoire doc/.
		Alors doc/en a les mêmes pages que doc/fr, et rien d'autre
		Et chaque guide et chaque README d'un plugin a sa version anglaise, « .en.md », à côté de lui
		Et chaque lien relatif des documents de premier niveau et de doc/en mène à un fichier du dépôt
		Et les ancres citées par les documents de premier niveau et de doc/en mènent toutes à un titre du fichier visé
		Et chaque document en anglais mène aux pages anglaises, jamais aux pages françaises de doc/fr ni des plugins

	# ─── INSTALL.md ────────────────────────────────────────────

	Plan du scénario: <readme> mène à <install>
		Alors <readme> contient un lien vers <install>

		Exemples:
			| readme       | install       |
			| README.md    | INSTALL.md    |
			| README.fr.md | INSTALL.fr.md |

	Plan du scénario: <install> est fidèle à install.sh et aux commandes de MachinCast
		INSTALL.md, en anglais, et INSTALL.fr.md, sa source française, citent les mêmes commandes.

		Alors la première commande apt de <install> installe les paquets d'install.sh
		Et chaque paquet apt d'install.sh figure dans un tableau de <install>
		Et <install> et install.sh accordent les quatre rôles par le même GRANT
		Et aucune commande createuser de <install> ne donne de droit particulier
		Et chaque option d'install.sh citée dans <install> figure dans son aide
		Et chaque commande Machin citée dans <install> appelle un binaire et des options qui existent
		Et chaque étape de machincast.installation citée dans <install> existe
		Et chaque lien relatif de <install> mène à un fichier du dépôt
		Et chaque ancre citée par <install> mène à un titre du fichier visé

		Exemples:
			| install       |
			| INSTALL.md    |
			| INSTALL.fr.md |

	# ─── Agents de code ────────────────────────────────────────

	Scénario: AGENTS.md, qu'un agent charge à chaque session, reste court et mène à chaque règle
		https://github.com/dascritch/machincast/issues/988 : le texte d'une règle est dans doc/fr/regles, que l'agent ouvre pour
		le code concerné ; AGENTS.md n'en garde qu'une ligne et un lien. Ce dont l'oubli abîmerait un poste ou une radio y est
		toujours dit. La page à lire avant toute modification n'a que ce qui sert à tout ticket
		(https://github.com/dascritch/machincast/issues/994).
		Alors AGENTS.md ne dépasse pas 6 Ko
		Et doc/fr/regles/developpement.md ne dépasse pas 12 Ko
		Et AGENTS.md mène à chaque page de doc/fr/regles
		Et un impératif de AGENTS.md, avec un lien vers sa règle, dit ce qui ne se touche pas :
			| base de production                 |
			| fichier sonore                     |
			| fichiers-machincast.txt            |
			| droits d'un répertoire personnel   |

	Scénario: AGENTS.md dit ce qu'un agent n'ouvre pas pour écrire du code
		https://github.com/dascritch/machincast/issues/989 : la documentation des humains, sa traduction et les catalogues sont les
		plus gros fichiers du dépôt, et ne disent rien d'une règle que le code devrait suivre.
		Alors AGENTS.md écarte de la lecture, par des noms qui existent dans le dépôt :
			| INSTALL*.md              |
			| prise-en-main.md         |
			| commandes.md             |
			| src/machincast/locale/   |
			| doc/en/                  |

	Scénario: La base de test se prépare à la main sans droit particulier sur le serveur
		https://github.com/dascritch/machincast/issues/988 : ces commandes étaient dans AGENTS.md.
		Alors doc/fr/developpement/poste.md et install.sh accordent les quatre rôles par le même GRANT
		Et aucune commande createuser de doc/fr/developpement/poste.md ne donne de droit particulier

	Scénario: Ce qu'un agent garde sur un poste n'entre pas dans un commit
		https://github.com/dascritch/machincast/issues/991 : la page des agents en donne la liste, et git les ignore.
		Alors git ignore chaque fichier du dépôt que doc/fr/developpement/agent.md dit propre au poste

	# ─── Guide de l'antenne ────────────────────────────────────

	Scénario: Le guide de l'antenne et les guides des plugins se lisent sans connaître GitHub ni la configuration
		https://github.com/dascritch/machincast/issues/975 : ces pages s'adressent à l'équipe de l'antenne, sans détail
		technique ; les tickets et les clés de configuration sont dans les autres guides.
		Alors aucune page du guide de l'antenne ni aucun guide de plugin ne cite un ticket ou une PR
		Et aucune page du guide de l'antenne ni aucun guide de plugin ne cite une clé de configuration

	Scénario: L'interface, le guide de l'antenne et le guide de chaque plugin lui donnent le même nom, en français comme en anglais
		https://github.com/dascritch/machincast/issues/975 : l'onglet « Plugins » des paramètres du service montre le nom que
		donne le manifest dans la langue de la session ; un guide qui en donne un autre envoie cocher une case introuvable.
		Alors le manifest de chaque plugin lui donne un nom en français et en anglais
		Et le guide de l'antenne présente chaque plugin sous ce nom
		Et le guide de chaque plugin le cite sous ce nom

	Plan du scénario: Les guides en anglais emploient le mot de l'interface pour « <interface> »
		https://github.com/dascritch/machincast/issues/975 : une traduction du guide et une traduction de l'interface qui
		choisissent chacune leur mot font chercher dans l'interface ce qui n'y est pas.
		Alors l'interface en anglais dit « <interface> », jamais « <écarté> »
		Et aucun guide en anglais, de l'antenne, d'administration ni d'un plugin, ne dit « <écarté> »

		Exemples:
			| interface         | écarté           |
			| computer          | machine          |
			| computer          | workstation      |
			| broadcast service | playout          |
			| required          | mandatory        |
			| unticked          | unchecked        |
			| hiding            | masking          |
			| expiry duration   | retention period |

	# ─── Dépannage ─────────────────────────────────────────────

	Scénario: La commande du dépannage efface les fondus de tous les sonores, et rien d'autre
		https://github.com/dascritch/machincast/issues/1222 : elle s'écrit dans la base de production, et doit suivre son schéma.
		Étant donné un sonore aux fondus, aux points et aux positions réglés à la main, et un autre sans fondu réglé
		Quand je joue la commande du dépannage qui efface les fondus
		Alors le premier sonore n'a plus aucun fondu réglé, et garde ses silences, son titre et sa règle de crête
		Et le second sonore n'a pas été modifié

	# ─── Spécification ─────────────────────────────────────────

	Scénario: La spécification se lit page par page, depuis son sommaire
		https://github.com/dascritch/machincast/issues/987 : d'un seul tenant, elle coûtait environ 140 000 tokens à un agent
		qui n'y cherchait qu'une règle. Chaque chapitre a sa page, et chaque sous-section de l'interface graphique et des
		plugins, les deux plus longs, que liste le README.md de leur chapitre. Le numéro d'un renvoi, « § 8.3 », commence le
		nom de sa page et son titre. Le sommaire, spec.md, garde le titre de chaque chapitre, que visent les adresses déjà
		publiées, dont celle de Machin --help.
		Alors le sommaire de la spécification mène à chaque chapitre, et celui d'un chapitre divisé à chacune de ses pages
		Et le titre de chaque page de la spécification porte le numéro de son nom
		Et le sommaire de la spécification a le titre de chaque chapitre
		Et aucune page de la spécification ne dépasse 64 Ko
		Et chaque ligne de prose des pages de la spécification ne porte qu'une phrase
		Et aucune ligne des pages de la spécification ne dépasse 2000 caractères

	# ─── Definition of done ────────────────────────────────────

	Scénario: Un ticket n'est terminé qu'avec sa documentation pour les humains
		Alors les règles de développement ont une section « Definition of done » qui exige la documentation humaine
		Et les impératifs de AGENTS.md renvoient à la definition of done
		Et le modèle de description de PR comporte la case « documentation humaine à jour »

	Scénario: Les informations des versions publiées concordent : nouveautés, RELEASE.md, README.md, leurs sources françaises, et pyproject.toml
		https://github.com/dascritch/machincast/issues/208 : chaque version publiée a sa section, « ## <version> — <date> »,
		la plus récente d'abord, dans les nouveautés de l'interface, en anglais et en français
		(https://github.com/dascritch/machincast/issues/369), et dans RELEASE.md, aux mêmes dates ; README.md donne la
		dernière, « **Version <version>**, publiée le <date> », et pyproject.toml n'a pas de version plus ancienne. Tant
		qu'aucune version n'est publiée, il n'y a rien à faire concorder.
		Alors les nouveautés de l'interface ont une section par version, de la plus récente à la plus ancienne
		Et RELEASE.md a les mêmes versions, aux mêmes dates, dans le même ordre
		Et RELEASE.fr.md a les mêmes versions, aux mêmes dates, dans le même ordre
		Et src/machincast/interface/news.fr.md a les mêmes versions, aux mêmes dates, dans le même ordre
		Et README.md donne la dernière version publiée et sa date
		Et README.fr.md donne la dernière version publiée et sa date
		Et la version de pyproject.toml n'est pas plus ancienne que la dernière publiée

	Scénario: L'archive d'une release contient de quoi installer MachinCast, sous un répertoire au numéro de la version
		https://github.com/dascritch/machincast/issues/41 : l'archive se fait par git archive, comme le décrit
		doc/fr/developpement/release.md ; elle est faite ici du commit en cours.
		Quand je fais l'archive de la version de pyproject.toml
		Alors l'archive a pour répertoire « machincast-<version> »
		Et l'archive contient « install.sh », exécutable
		Et l'archive contient « pyproject.toml », « bin/Machin », « src/machincast/migrations/0001.initial-schema.sql », « src/machincast/interface/news.md », « src/machincast/interface/news.fr.md », « machincast.exemple.toml »
		Et l'archive contient « README.md », « INSTALL.md », « RELEASE.md », « TROUBLESHOOTING.md », « LICENSE », « doc/fr/utilisateur/README.md », « doc/fr/administration/README.md »
		Et l'archive contient « README.fr.md », « INSTALL.fr.md », « RELEASE.fr.md », « TROUBLESHOOTING.fr.md », « CONTRIBUTING.md », « CONTRIBUTING.fr.md »

	Plan du scénario: <document> s'écrit une phrase par ligne, pour des diffs lisibles
		https://github.com/dascritch/machincast/issues/445 : une ligne de prose de la spécification ou d'une règle de
		développement ne porte qu'une phrase, pour qu'un diff ne montre que la phrase changée ; un saut de ligne simple ne
		change pas le rendu. Un titre, une ligne de tableau ou un bloc de code restent d'un seul tenant.
		Alors chaque ligne de prose de « <document> » ne porte qu'une phrase
		Et aucune ligne de « <document> » ne dépasse 2000 caractères

		Exemples:
			| document                          |
			| doc/fr/spec.md                    |
			| doc/fr/regles/base-de-donnees.md  |
			| doc/fr/regles/binaire-lecture.md  |
			| doc/fr/regles/code.md             |
			| doc/fr/regles/developpement.md    |
			| doc/fr/regles/documentation.md    |
			| doc/fr/regles/fichiers.md         |
			| doc/fr/regles/indexation.md       |
			| doc/fr/regles/interface.md        |
			| doc/fr/regles/messages.md         |
			| doc/fr/regles/tests.md            |
			| doc/en/spec.md                       |
			| doc/en/regles/base-de-donnees.md     |
			| doc/en/regles/binaire-lecture.md     |
			| doc/en/regles/code.md                |
			| doc/en/regles/developpement.md       |
			| doc/en/regles/documentation.md       |
			| doc/en/regles/fichiers.md            |
			| doc/en/regles/indexation.md          |
			| doc/en/regles/interface.md           |
			| doc/en/regles/messages.md            |
			| doc/en/regles/tests.md               |
			| doc/fr/regles/wrapper.md          |
