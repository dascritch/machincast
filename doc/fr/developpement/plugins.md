# Écrire un plugin

Un plugin ajoute une fonction à MachinCast sans toucher au cœur, ni rejouer toute sa suite de tests ([#348](https://github.com/dascritch/machincast/issues/348)).
Ce guide décrit le socle ([#585](https://github.com/dascritch/machincast/issues/585)) ; les points d'extension de chaque binaire viennent avec leurs tickets ([#588](https://github.com/dascritch/machincast/issues/588) à [#592](https://github.com/dascritch/machincast/issues/592)).

> **Une refactorisation de l'architecture des plugins s'impose.** Trois choses couplent aujourd'hui les plugins au cœur et à la base : le registre global `plugins.active()`, que le code lit directement ; la connexion PostgreSQL passée dans la charge utile de plusieurs points d'extension, que les plugins quittent un à un pour [leur dépôt](#son-dépôt-en-base) ([#925](https://github.com/dascritch/machincast/issues/925)) ; et des tests de plugins qui exigent une vraie base. Le rapport [Plugins et ports : couplage et testabilité](plugins-et-ports.md) en fait l'analyse et donne le plan de travail détaillé. Ce plan forme la [tranche 7](plan-de-travail-refactorisation.md#tranche-7--découplage-des-plugins) de l'épopée [#738](https://github.com/dascritch/machincast/issues/738).
>
> Ce guide décrit l'architecture actuelle. En attendant la refactorisation, un plugin nouveau ou modifié :
>
> - range sa règle dans un module sans accès à la base, testé sans PostgreSQL, comme `machincast_loudness_normalization.rule` ;
> - [déclare son dépôt](#son-dépôt-en-base), et garde son SQL dans l'adaptateur de ce dépôt ;
> - ne lit la connexion de la charge utile que pour les points de Machin player, qui n'ont pas encore de dépôt ;
> - n'ajoute pas d'appel à `plugins.active()` dans le code d'une fenêtre ;
> - ne charge pas le `src/` d'un autre plugin dans ses tests, sauf celui d'un plugin que son manifest demande.

## Le répertoire d'un plugin

Un plugin est un répertoire de `plugins/`, à la racine du dépôt, dont le nom ne contient que des lettres, des chiffres, `_` et `-` :

```text
plugins/horloge/
	README.md
	manifest.json
	check.py                       facultatif
	install.sh                     son installation, voir plus bas
	src/machincast_horloge/__init__.py
	tests/
	bin/
	doc/                           son guide, <guide>.md et <guide>.en.md
	illustrations/                 facultatif : l'icône et les captures
```

Son paquet Python est `machincast_<nom>`, les `-` du nom en `_` : `src/machincast_horloge/`.
MachinCast l'importe depuis `src/` quand il charge le plugin ; il n'est pas installé dans le venv.

L'onglet « Plugins » des « Paramètres du service… » et `Machin prepare` montrent, une fois le plugin déplié, ses illustrations et un lien vers son guide ([#940](https://github.com/dascritch/machincast/issues/940)) :

- `illustrations/` contient une icône et, pour un plugin qui change l'interface graphique, des captures d'écran, en SVG, PNG ou JPEG.
	Elles se suivent sur une ligne, sous la description, dans l'ordre de leurs noms ; une galerie trop large défile d'un bord à l'autre.
	`icon.svg` passe ainsi avant `screen-event.png`.
	Une image de plus de 100 pixels de haut est réduite à cette hauteur, celle de l'icône ; une capture de 200 pixels de haut reste nette sur un écran à haute densité.
	Une capture montre ce que le plugin ajoute, un champ, un bloc, une entrée de menu, et non toute la fenêtre : à 100 pixels de haut, un écran entier ne se lit pas.
	`screen-event.en.png` remplace `screen-event.png` quand l'interface est en anglais.
	Une icône se lit sur un thème clair comme sur un thème sombre : celles des plugins livrés ont leur propre fond, un carré arrondi.
- Le lien ouvre le guide de `doc/` dans la langue de la session : sur GitHub pour un plugin livré avec MachinCast, le fichier lui-même pour un autre.

Les captures des plugins livrés se refont avec celles du guide de l'antenne, par `Machin dev-screenshots` ([Captures des plugins](poste.md#captures-des-plugins)).

## Le manifest

```json
{
	"name": "horloge",
	"version": "1.2.0",
	"description": "Speaks the time",
	"machincast": ">=0.9,<2",
	"binaries": ["Machin_player"],
	"requires": {
		"plugins": {"aiguille": ">=1.0"},
		"python": ["requests"],
		"programs": ["espeak-ng"],
		"tables": ["sounds"]
	},
	"l10n": {
		"en": {"name": "Speaking clock"},
		"fr": {"name": "Horloge parlante", "description": "Dit l'heure"}
	}
}
```

| Clé | Ce qu'elle dit |
| --- | --- |
| `name` | Le nom du répertoire. |
| `version` | Sa version, au format [PEP 440](https://peps.python.org/pep-0440/) : `1.2.0`. |
| `description` | Sa description courte, en anglais, 200 caractères au plus. |
| `machincast` | Les versions de MachinCast où il fonctionne, un spécificateur PEP 440 ; sans elle, toutes. |
| `binaries` | Les binaires où il s'accroche : `Machin_player`, `Machin_cast`, `Machin_indexer`, `Machin_interface`, `Machin_webserver`. Il n'est chargé que dans ceux-là. |
| `requires` | Tout est facultatif : les plugins demandés et leurs versions, les modules Python importables, les programmes du `PATH`, les tables de la base. |
| `l10n` | Le nom et la description dans chaque langue de MachinCast. Sans nom anglais, l'interface en anglais montre l'identifiant, `name`. Les guides citent le plugin sous ce nom. |
| `virtual_output` | Facultatif, faux par défaut : vrai si le plugin fait quelque chose de l'antenne sans carte son, comme un stream. Activé, il autorise l'entrée « Sortie virtuelle (nom du plugin) » de l'antenne, même avec le service de diffusion ([#822](https://github.com/dascritch/machincast/issues/822)). |
| `virtual` | Facultatif, faux par défaut : vrai pour un plugin virtuel, voir plus bas ([#374](https://github.com/dascritch/machincast/issues/374)). |
| `offers` | Facultatif : les fonctions du cœur que le plugin active, voir plus bas ([#1169](https://github.com/dascritch/machincast/issues/1169)). Une fonction inconnue fait refuser le manifest. |

Une clé inconnue est refusée, avec sa raison, comme dans `machincast.toml`.

## Un plugin virtuel : une fonction du cœur

([#374](https://github.com/dascritch/machincast/issues/374))

Un plugin virtuel est un répertoire de `plugins/` dont le manifest dit `"virtual": true` : il n'a ni `src/` ni `register`.
La fonction reste dans le cœur, qui la masque tant qu'aucun plugin ne l'active : un technicien radio peut ainsi masquer ce dont sa radio n'a pas besoin, pour simplifier l'interface.
La structure de la base ne change pas, et la documentation de la fonction reste liée à la documentation générale.

Le manifest nomme la fonction, et le cœur ne connaît que des fonctions, jamais le plugin qui les active ([#1169](https://github.com/dascritch/machincast/issues/1169)) :

```json
"virtual": true,
"offers": ["feeds"]
```

| Fonction | Ce qu'elle montre | Plugin livré |
| --- | --- | --- |
| `api` | l'onglet « API », et la page « Intranet » des paramètres du service | `api` |
| `crossfades` | l'onglet « Enchaînements » | `crossfades` |
| `feeds` | l'onglet « Feeds » | `feed` |
| `public_titles` | le masquage de l'artiste et du titre et le nom public, dans les fiches ; le format des sonores, dans la fenêtre du plugin | `public_title` |
| `simulation` | l'onglet « Simulation » | `simulation` |
| `web_space` | les pages de l'intranet | `web_space` |

Seul le point d'entrée du binaire lit le registre des plugins. Une fenêtre ou un service reçoit l'ensemble des fonctions offertes en paramètre ([règles d'architecture](../regles/architecture.md), règles 9 et 10) :

```python
# __main__.py, le point d'entrée : seul endroit qui lit plugins.active()
window = MainWindow(ports, …, offered=plugins.active().offered)

# window.py : la fenêtre reçoit l'état, et un test lui donne l'ensemble qu'il veut
if "feeds" in self.offered:
	...  # la fonction est offerte
```

Pour une fonction nouvelle, ajouter son nom à `FUNCTIONS`, dans `machincast/plugins/manifest.py`.

Une fonction ouverte au réseau, comme l'API et les pages de l'intranet, ne s'ouvre que par son plugin : rien ne la rouvre parce qu'elle a déjà servi ([#999](https://github.com/dascritch/machincast/issues/999)).

- Un plugin virtuel est désactivé par défaut ; il s'active comme les autres, dans l'onglet « Plugins » ou dans `[plugins] enabled`.
- La fonction masque ses éléments d'interface tant qu'il n'est pas activé ; ses scénarios sont dans le répertoire du plugin, `plugins/<nom>/tests/`.
- Les points d'extension qu'une fonction du cœur offre pour ces plugins ont un nom générique, pour servir à d'autres plugins.

## Vérifier qu'il est activable

Avant de charger un plugin, chaque binaire vérifie, dans l'ordre :

1. que son manifest est valide ;
2. que la version de MachinCast fait partie des siennes ;
3. que les plugins qu'il demande sont activés, dans les versions qu'il demande ;
4. que ses modules Python et ses programmes sont là ;
5. que ses tables sont en base ;
6. puis son `check.py`, s'il en a un.

`check.py` définit `check(context)`, qui rend la liste des raisons qui l'empêchent d'être activé, vide s'il est activable :

```python
def check(context):
	if not context.configuration.intranet.enabled:
		return ["the intranet is off"]
	return []
```

Un plugin écarté l'est au journal du binaire, avec ses raisons ; le binaire démarre quand même.
Un plugin chargé, avec sa version, ne s'y dit qu'avec `MACHINCAST_LOG_LEVEL=DEBUG` ([#1000](https://github.com/dascritch/machincast/issues/1000)).

Le plugin y écrit aussi, comme le cœur, par `logging.getLogger(__name__)` : une information, un avertissement ou une erreur va aux sorties du binaire et dans son fichier de log, un détail `DEBUG` seulement s'il est demandé ([#1076](https://github.com/dascritch/machincast/issues/1076)).

## L'activer

Dans `machincast.toml`, ou depuis l'onglet « Plugins » des « Paramètres du service… » ([#587](https://github.com/dascritch/machincast/issues/587)) :

```toml
[plugins]
enabled = ["horloge"]

[plugins.horloge]
# Ses réglages, que le plugin lit dans context.settings.
format = "%H:%M"
```

L'activation vaut au démarrage de chaque binaire : relancer la diffusion, l'indexation et l'interface.
Un plugin est chargé après ceux qu'il demande ; des plugins qui se demandent en cercle sont écartés.

## L'enregistrer

Au chargement, MachinCast appelle la fonction `register` du paquet du plugin, avec un objet `machincast.plugins.Plugin` :

```python
def register(plugin):
	plugin.on("player.sound_start", lambda data: annoncer(plugin.context, data))
	plugin.declare("horloge.sonnerie", "rings: hour")
```

- `plugin.context` : la version de MachinCast, le binaire, la configuration, les plugins chargés et leurs versions, ses réglages (`settings`), et ce qui se joue (`playing`, le dernier état publié par Machin player, quand le binaire le connaît, un `State` du [contrat](contrat-player.md)).
- `plugin.on(point, fonction)` : s'abonne à un point d'extension ; la fonction reçoit les données du point.
	Ces données sont une photographie, la même pour chaque abonné, figée jusqu'aux feuilles ([#1155](https://github.com/dascritch/machincast/issues/1155)) : un dictionnaire en lecture seule, des tuples et des `frozenset`.
	Un plugin qui veut les changer en fait une copie, `dict(data)` ; pour les écrire en JSON, `json.dumps(data, default=dict)`.
	Un objet de Qt que donne un point de l'interface, comme un menu, reste l'objet lui-même : le plugin le complète.
- `plugin.declare(point, description)` : déclare un point du plugin, préfixé de son nom, pour les plugins qui le demandent.

Un point est appelé de deux façons (`machincast.plugins.points`) :

- **notifié** : le binaire n'attend pas ; chaque abonné est appelé dans le fil des plugins, dans l'ordre des notifications ;
- **demandé** : le binaire attend la réponse de chaque abonné, par exemple les pages qu'un plugin ajoute.

L'exception d'un abonné est consignée au journal, avec le plugin et le point ; elle n'arrête ni le binaire ni les autres plugins, `sys.exit()` compris.

Machin player attend la réponse à ses points demandés : le plugin répond vite, et juste ([#1155](https://github.com/dascritch/machincast/issues/1155)).

- **Vite** : une réponse prend moins de 50 ms, un pas de la diffusion (`machincast.plugins.points.BUDGET`). Au-delà, le journal nomme le plugin, le point et la durée. Python ne sait pas interrompre un appel : un plugin lent fait attendre l'antenne. Ni réseau, ni attente, ni long calcul dans cette fonction.
- **Juste** : une réponse d'un autre type, ou qui n'a pas de sens, est consignée et laissée (`machincast.player.plugin_answers`) ; la diffusion fait comme si le plugin n'avait pas répondu. `None` veut dire « rien à répondre ».
- **Sans rien garder** : dans Machin player, un module de plugin n'a ni `global`, ni collection qu'une fonction remplit, ni fil, ni processus. Il n'importe pas `machincast.player` : les types du contrat sont dans `machincast.plugins.on_air`. L'état d'un plugin vit dans un objet que construit `register`, ou en base. `python -m harness.architecture` le vérifie ([règle 17](../regles/architecture.md#cœur-audio-et-plugins)).

Un abonnement à un point que personne ne déclare est refusé : c'est une faute de frappe, ou un plugin demandé qui manque.

## Offrir un point à d'autres plugins

([#1138](https://github.com/dascritch/machincast/issues/1138), `push` et `php_implant`)

Un plugin qui veut se laisser compléter déclare un point, et le demande à chaque usage, jamais dans son `register` : les plugins qui le demandent se chargent après lui.
Ce que son point attend est un port, un `Protocol`. L'autre plugin l'importe de son **contrat**, et de lui seul :

- `api` : le port, les types qu'il échange et les fonctions offertes, sans Qt ;
- `api_panel` : la partie Qt, si le point ajoute des champs à une fenêtre.

```python
# plugins/push : le port, et son propre adaptateur, HTTP
plugin.declare("push.transports", "asked at each use of the sending modes, …")
modes = plugin.points.collect("push.transports")

# plugins/php_implant : "requires": {"plugins": {"push": ">=0.3,<1"}}
from machincast_push.api import POINT, Transport

plugin.on(POINT, lambda data: ImplantTransport())
```

- Le contrat est stable : une addition demande une version mineure du plugin, une rupture une version majeure. L'autre plugin demande donc une version avant la majeure suivante, `>=0.3,<1`, et une rupture l'écarte au lieu de le faire échouer.
- Le contrat ne donne ni écran, ni dépôt, ni adaptateur, ni la clé des secrets : la fenêtre prête à l'autre plugin ce qu'il lui faut, par des méthodes (`Editor.tell`, `Editor.keeps_secrets`).
- Un scénario garde la forme exacte du contrat (`plugins/push/tests/features/contract.feature`), et un autre refuse tout autre import entre plugins (`code_rules.feature`).
- Le plugin qui déclare le point ne nomme jamais celui qui y répond : ce que l'autre range chez lui, réglages ou secrets, reste sous les clés de l'autre.
- L'autre peut ne pas être activé : ce qui dépendait de lui est gardé tel quel, et dit pourquoi il ne marche pas.
- Les tests du premier jouent le port avec une doublure, comme `plugins/push/tests/pigeon.py` ; ceux du second peuvent reprendre ses étapes, `plugins/push/tests/push_steps.py`.
- Un mode d'envoi qui se connecte à un service le fait derrière un second port, à lui, et ses scénarios jouent sur une doublure en mémoire, sans réseau ([#1152](https://github.com/dascritch/machincast/issues/1152)) : `machincast_push.api.Web` pour ceux qui parlent HTTP, et sa doublure, `plugins/push/tests/fake_web.py`.

## Être prévenu de ce que joue Machin player

([#589](https://github.com/dascritch/machincast/issues/589), `machincast.player.plugin_points`)

Machin player notifie ses points, sans attendre les plugins : un plugin lent, ou qui échoue, ne retarde ni n'arrête l'antenne.

```python
def register(plugin):
	plugin.on("player.sound_start", lambda data: publier(data["artist"], data["title"]))
```

| Point | Quand | Données |
| --- | --- | --- |
| `player.service_start` | la diffusion démarre | `instant` |
| `player.service_stop` | la diffusion s'arrête | `instant`, `error` (`None` pour un arrêt demandé) |
| `player.grid_reread` | l'interface demande de relire la grille, après un événement ou une session changés ([#303](https://github.com/dascritch/machincast/issues/303)) | `instant` |
| `player.event_start` | un événement prend l'antenne | `instant`, `event`, `name`, `public_name`, `priority`, `start` et `end` de l'occurrence, `playing` (l'événement qu'il fait jouer quand il prête son nom) |
| `player.event_stop` | il la quitte | celles de son début, à l'`instant` de sa fin |
| `player.sequence_start` | une séquence commence | `instant`, `sequence`, `name`, `public_name`, `event`, `event_name` |
| `player.sequence_stop` | elle finit | celles de son début, à l'`instant` de sa fin |
| `player.sound_start` | un sonore commence | `instant`, `play`, `sound`, `artist`, `title`, `location`, `stream`, `duration`, `start_position`, `event`, `lender`, `sequence`, `bank`, `public_text` (ce que la page publique affiche, masquage appliqué, [#123](https://github.com/dascritch/machincast/issues/123)) |
| `player.sound_stop` | il finit | celles de son début, `instant`, `start`, `played`, `end_position`, `cut`, `error` |

Les heures sont en ISO 8601, avec leur décalage ; les durées et les positions dans le fichier en secondes, `None` pour un stream.
En simulation, aucun de ces points n'est appelé.

Dans Machin player, `plugin.context.playing` est le dernier état publié, un `State` du [contrat](contrat-player.md), tel que la socket d'état le donne ([spécification, § 5.4](../spec/5-binaire-lecture.md#54-socket-détat)) : le sonore en cours, le prochain, les sonores à venir et l'événement suivant ([#123](https://github.com/dascritch/machincast/issues/123)).
Un plugin prévenu d'un changement le lit un instant plus tard : Machin player publie son nouvel état au pas suivant.

## Suivre l'antenne hors de Machin player

Un plugin qui envoie l'antenne ailleurs, vers un relais ou un partenaire, n'a rien à faire dans Machin player : sa panne arrêterait la diffusion.
Il s'accroche à `Machin_cast` ([#1120](https://github.com/dascritch/machincast/issues/1120)), un programme à part qui suit l'antenne par la socket d'état :

```python
def register(plugin: Plugin) -> None:
	if plugin.context.executable == "Machin_cast":
		plugin.on("cast.sound_start", lambda data: publier(data["sound"].public_text))
```

Ses points sont décrits au [§ 14.25](../spec/14-plugins/14.25-points-extension-cast.md) de la spécification. Leurs données sont des types figés, `Event` et `Sound` de `machincast.plugins.cast`, et non des messages du [contrat](contrat-player.md).
Sa fenêtre n'envoie rien elle-même : elle donne un ordre, que le plugin suit dans `Machin_cast`, au point « cast.order » ([#1153](https://github.com/dascritch/machincast/issues/1153)).
Un essai se fait ainsi par le compte et avec les droits des envois :

```python
# Dans Machin_cast : le plugin lit l'ordre, un texte JSON, le suit, et rend un dictionnaire.
def suivre(data):
	return {"success": publier(json.loads(data["content"])["title"])}


plugin.on("cast.order", suivre)

# Dans Machin_interface, hors du fil principal : la fenêtre commande, et attend la réponse.
answer = cast_orders.ask(configuration.player.state_socket, "horloge", {"title": "Essai"})
```

Un plugin qui agit sur la diffusion, son gain, ses effets ou le choix d'un sonore, reste dans Machin player.

## Ses paramètres et ses secrets en base

([#123](https://github.com/dascritch/machincast/issues/123), `machincast.shared.parameters`)

Un plugin qui parle à d'autres services range ses réglages dans la table `parameters` du cœur, sous sa portée, son nom, une ligne par chose qu'il règle : les réglages en clair, un objet JSON, et les secrets, chiffrés avec la clé `parameters.key` de `machincast.toml`, que le plugin lit dans `plugin.context.configuration.parameters.key`.
Machin player les lit ; Machin interface les écrit ; l'installation, Machin player et Machin interface, à leur démarrage, importent ceux de `machincast.toml` plus récents que la base.

```python
from machincast.shared import parameters

with connection.transaction():
	destination = parameters.read(connection, "push_destination", "rds", cle)
	parameters.write(connection, ("push_destination", "rds"), {"url": "https://…"}, {"token": "…"}, cle)
```

`write` remplace les réglages en clair et ne change que les secrets donnés, `None` en retirant un ; sans clé, il refuse un secret (`MissingSecretKey`) ; une clé qui ne déchiffre pas les secrets en base lève `WrongSecretKey`.
Un secret ne se déchiffre que là où il sert, au moment où il sert ([#1153](https://github.com/dascritch/machincast/issues/1153)) : sans clé (`None`), `read` et `read_scope` rendent les réglages seuls, et `kept` dit quels secrets sont enregistrés, sans leurs valeurs ; c'est ce que lit une fenêtre.
Le plugin déclare `"tables": ["parameters"]` dans son manifest.

## Écouter l'antenne

([#386](https://github.com/dascritch/machincast/issues/386))

`machincast.antenna_port.monitor_source(audio, presentation)` rend l'élément GStreamer qui capte le port de monitoring de la carte de l'antenne, en stéréo, comme le VU-mètre de Machin interface, sans Qt : sous PipeWire, par le PipeWire du service quand il tourne ; sous PulseAudio, sur son « .monitor » ; le signal de test sur la sortie factice.
Il lève `machincast.antenna_port.Unavailable` sans port de monitoring : en ALSA, ou sans carte d'antenne.
`presentation` est ce que le serveur audio montre du flux, `machincast.audio.STREAMING` pour le plugin « streaming », qui envoie l'antenne à des relais Icecast.

## Régler le gain d'un sonore

([#643](https://github.com/dascritch/machincast/issues/643), `machincast.player.plugin_points.sound_gain`)

Le point du cœur « player.sound_gain » est demandé par Machin player avant de jouer un fichier, jamais un stream ; la simulation le demande aussi, pour son export en son ([#107](https://github.com/dascritch/machincast/issues/107)).
Le plugin reçoit un `machincast.plugins.on_air.SoundToPlay`, figé ([#1155](https://github.com/dascritch/machincast/issues/1155)) : `sound`, `bank` (ou `None`), `event`, `stream`, `properties`, celles du sonore, dont `loudness`, la sonie intégrée et la crête mesurées par l'audit complet ([#642](https://github.com/dascritch/machincast/issues/642)), et `bank_properties`, celles de la banque.
Le plugin répond un gain en dB : il s'applique à la voie du sonore, après la mesure des blancs et avant son enveloppe de volume (ses fondus) ; le premier nombre répondu l'emporte, borné entre −60 et +20 dB.
Sans plugin, sans réponse, ou une réponse qui n'est pas un nombre : le sonore joue tel quel.

```python
CIBLE = -23.0


def gain(sonore):
	mesure = sonore.properties.get("loudness") or {}
	sonie = mesure.get("integrated")
	if sonie is None:
		return None
	return CIBLE - sonie


def register(plugin):
	plugin.on("player.sound_gain", gain)
```

## Insérer un effet dans la voie d'un sonore

([#644](https://github.com/dascritch/machincast/issues/644), `machincast.player.plugin_points.sound_effects`)

Le point du cœur « player.sound_effects » est demandé par Machin player avant de jouer un sonore, fichier ou stream ; la simulation le demande aussi, pour son export en son ([#107](https://github.com/dascritch/machincast/issues/107)).
Le plugin reçoit le même `SoundToPlay` que « player.sound_gain » ; `stream` y est vrai pour un stream.
Le plugin répond une description d'éléments GStreamer, comme pour `gst-launch-1.0`, par exemple un compresseur ou un limiteur : elle est insérée dans la voie du sonore, après son gain et avant son enveloppe de volume (ses fondus).
Les réponses de plusieurs plugins s'enchaînent, dans leur ordre de chargement ; une description invalide est consignée dans le journal, et le sonore joue sans elle.

Un greffon LV2 installé sur le poste devient un élément de GStreamer, grâce à `gstreamer1.0-plugins-bad` : `gst-inspect-1.0 lv2` les liste, sous des noms comme `lv2-http---calf-sourceforge-net-plugins-Compressor`.
GStreamer n'a pas d'hôte VST.

```python
def register(plugin):
	plugin.on(
		"player.sound_effects",
		lambda data: "audiodynamic mode=compressor characteristics=soft-knee threshold=0.5 ratio=0.25",
	)
```

## Faire passer un sonore avant le prochain

([#640](https://github.com/dascritch/machincast/issues/640), `machincast.player.rundown`)

Le point du cœur « player.before_choice » est demandé avant chaque sonore choisi dans la liste de l'événement actif, dans Machin player, dans la prévision des sonores à venir comme à l'antenne, et dans la simulation de Machin interface.
Ni la suite d'une séquence, ni un sonore inséré à la main, ni le stream d'un feed qui coupe l'antenne ne le demandent.
Le plugin reçoit un `machincast.plugins.on_air.Candidate`, figé ([#1155](https://github.com/dascritch/machincast/issues/1155)) :

- `instant`, le début prévu du candidat, et `forecast`, vrai pendant la prévision des sonores à venir ;
- `event`, l'identifiant de l'événement actif, `priority`, sa priorité, et `event_properties`, ses propriétés, où le plugin retrouve ce que sa case a rangé sous sa clé ;
- `sound`, le candidat, `bank`, la banque qui l'a fourni (ou `None`), `sequence`, sa séquence (ou `None`), et `duration`, sa durée (`timedelta`, ou `None`) ;
- `banks`, les banques que le plugin suit, par leur nom interne : pour chacune, `identifier`, et `last_play`, le début du dernier passage qu'elle a fourni, passages prévus compris, ou `None`.

Un plugin suit une banque en la nommant à son enregistrement, par `plugin.watch_banks`.
Le cœur la cherche à chaque choix : une banque créée ou renommée en cours de diffusion est suivie, une banque absente ou supprimée n'est pas dans `banks`.

Le plugin répond l'identifiant d'une banque : l'un de ses sonores jouables passe avant le candidat, comme un sonore inséré, sans faire avancer la liste ; le candidat est choisi de nouveau au tour suivant.
`None`, ou une banque sans sonore jouable, laisse passer le candidat ; la première banque qui fournit un sonore l'emporte.

```python
STATION = "Station ID"
"""Le nom interne de la banque des station ID."""


def avant(candidat):
	station = candidat.banks.get(STATION)
	if station is None:
		return None
	if (station.last_play is None) or (candidat.instant - station.last_play > timedelta(minutes=15)):
		return station.identifier
	return None


def register(plugin):
	plugin.watch_banks([STATION])
	plugin.on("player.before_choice", avant)
```

## Être prévenu de ce que trouve Machin indexer

([#590](https://github.com/dascritch/machincast/issues/590), `machincast.indexer.plugin_points`)

| Point | Quand | Données |
| --- | --- | --- |
| `indexer.sound_spotted` | le parcours enregistre un nouveau fichier, en aperçu | `sound`, `location`, `bank`, `bank_name` |
| `indexer.sound_detailed` | la vérification a écrit ce qu'elle a trouvé d'un sonore | `sound`, `location`, `previous_state`, `state`, `duration`, `artist`, `title`, `metadata`, `file_type`, `detected_start`, `detected_end`, `audited`, `problem`, `loudness` (`integrated` et `peak`, ou `None` sans mesure, [#642](https://github.com/dascritch/machincast/issues/642)) |

Ils sont notifiés : l'erreur d'un plugin est consignée, et n'arrête ni le parcours ni la vérification.
Pour compléter le sonore, le plugin ouvre sa propre connexion : celle de l'indexation ne quitte pas son fil.

## Être prévenu d'un incident grave

([#592](https://github.com/dascritch/machincast/issues/592), `machincast.plugins.incidents`)

Le point `log_incident` est notifié dans chaque binaire, pour une entrée du log de niveau « incident » et pour toute erreur de son journal (ERROR ou CRITICAL) :

```python
def register(plugin):
	plugin.on("log_incident", lambda data: envoyer_un_courriel(data["executable"], data["kind"], data["message"]))
```

Ses données : `executable`, `instant`, `level` (`incident`, `error` ou `critical`), `kind`, `message`, `references` (`sound`, `bank` et `event`, ou `None`) et `origin`.
Ce que le journal consigne pendant l'appel d'un abonné de `log_incident`, son échec compris, n'est pas un incident : un plugin qui ne parvient pas à prévenir ne se prévient pas lui-même en boucle.

## Faire jouer une occurrence par un autre événement

([#608](https://github.com/dascritch/machincast/issues/608))

Le point du cœur « grid.substitutions » est demandé à chaque lecture de la grille, dans chaque binaire.
Le plugin y répond une `machincast.shared.grid.Substitution` :

```python
from machincast.shared.grid import Substitution


def register(plugin):
	plugin.on("grid.substitutions", lambda data: Substitution(cachés, jouant))
```

- `hidden(event)` : les identifiants des événements que cet événement fait jouer ; hors grille, ils ne jouent plus que par lui ;
- `playing(event, day)` : l'identifiant de l'événement qui joue son occurrence qui commence ce jour, ou `None` pour qu'il la joue lui-même ;
- `occurs(event, day)`, facultatif : pour un événement qui revient, `False` s'il ne joue pas ce jour, l'un de ses jours de la semaine, `True` s'il y joue, `None` si le plugin ne l'espace pas ([#661](https://github.com/dascritch/machincast/issues/661)) ; un jour qu'il ne joue pas n'a pas de session, et son créneau revient à ce qui est en dessous.

- `replaying(event, day)`, facultatif : la session passée d'un autre événement que rejoue son occurrence qui commence ce jour, une rediffusion, `Replay(événement, jour où cette session a commencé)`, ou `None` ([#691](https://github.com/dascritch/machincast/issues/691)), avec `sounds=True` pour en rejouer les mêmes sonores, dans le même ordre, plutôt que la liste ([#692](https://github.com/dascritch/machincast/issues/692)) ; elle est jouée par ce qui l'a jouée, l'émission qu'un créneau en alternance y a fait jouer, sur le créneau de l'occurrence, et l'événement joué en garde la session, `Event.replaying`.

Ils lisent l'événement, ses `properties` comprises : c'est là qu'un plugin range ses choix.
Il y désigne un autre événement par son identifiant, un nombre : pour la prochaine diffusion, l'onglet Événements ne lit, parmi les événements finis depuis deux jours, que ceux qui sont désignés ainsi ([#1009](https://github.com/dascritch/machincast/issues/1009)).
Ces `properties` sont figées ([#1155](https://github.com/dascritch/machincast/issues/1155)) : une liste JSON y est un tuple.
Appelés à chaque lecture de la grille, ils ne lisent pas la base.
La diffusion les attend : ils répondent en moins de 50 ms, comme les [points de Machin player](#lenregistrer).
Une erreur, ou une réponse d'un autre type, est consignée, une fois par sorte d'erreur, et ne substitue rien.
`Machin player` garde la grille en mémoire tant qu'aucun événement, ni aucune session sautée, n'a changé ([#1014](https://github.com/dascritch/machincast/issues/1014)) : un choix rangé ailleurs que dans les `properties` d'un événement n'y serait pas vu.

## Colorer un événement

([#635](https://github.com/dascritch/machincast/issues/635), `machincast.shared.colours`)

Le point du cœur « grid.event_colour » est demandé quand un binaire colore un événement : le calendrier de Machin interface (ses blocs, et les cases de ses priorités), celui de Machin webserver (sa grille et son JSON) et les tableaux d'airplay, de l'onglet Antenne et de l'onglet Airplay.
Ses données : `event`, l'identifiant de l'événement, ou `None` pour la couleur d'une priorité, et `priority`, sa priorité, ou `None` quand l'appelant ne la connaît pas, dans un tableau d'airplay.
Le plugin répond une couleur `#rrggbb`, ou `None` pour laisser celle du cœur ; la première couleur valide l'emporte, une autre réponse est ignorée.

```python
def register(plugin):
	plugin.on("grid.event_colour", lambda data: {"show": "#8fd19e"}.get(data["priority"]))
```

- Dans le calendrier de l'interface, le nom d'un bloc s'écrit en noir ou en blanc, le plus contrasté sur ce qu'il y a sous lui (`readable_text`, contraste de WCAG 2) ; une case de priorité colorée par un plugin perd le nom de sa couleur dans son infobulle.
- Dans l'intranet, la couleur passe par les attributs du SVG (`fill`, `stroke`) et la classe `colore`, sans style écrit dans la page ; `texte-clair` met le texte en blanc sur un fond trop sombre ; le JSON du calendrier la donne en `colour`.
- Dans un tableau d'airplay, la couleur d'un événement est un trait épais à gauche de sa cellule (`EventStripe`) ; seul l'événement y est connu, sans sa priorité.

Le point est demandé à chaque dessin : le plugin répond de mémoire, sans lire la base à chaque fois.

## Donner sa couleur à une banque

([#1312](https://github.com/dascritch/machincast/issues/1312), `machincast.shared.colours`)

Le point du cœur « interface.bank_colour » est demandé par Machin interface quand elle dessine la cellule d'une banque, dans un tableau, ou la frise d'un sonore dans l'onglet Antenne, avec `bank`, le nom interne de la banque, et `timeline`, vrai pour la frise.
Le plugin répond une couleur « #rrggbb », ou None pour n'en donner aucune :

```python
def register(plugin):
	plugin.on("interface.bank_colour", lambda data: {"Jingles": "#5b8def"}.get(data["bank"]))
```

- Il est demandé à chaque dessin : le plugin répond de mémoire, comme `color_the_banks`.
- Le texte de la cellule passe au noir ou au blanc, le plus contrasté des deux.
- Une teinte de la forme d'onde (« interface.wave_tint ») l'emporte sur la couleur de la frise.

## Donner les métadonnées d'un événement

([#649](https://github.com/dascritch/machincast/issues/649), `machincast.shared.metadata`)

Le point du cœur « grid.event_metadata » est demandé quand un binaire publie un événement : les publications du plugin « push », à l'antenne comme pour la grille, et les plannings exportés du plugin « calendrier ».
Ses données : `event`, l'identifiant de l'événement, ou `None` pour les champs eux-mêmes.
Le plugin répond un objet : la valeur de chaque champ par son nom, en texte, sans les champs sans valeur ; pour `None`, chaque champ, avec la valeur de la radio, vide sans elle.
Le premier plugin qui donne un champ l'emporte ; une réponse qui n'est pas un objet, ou une valeur qui n'est pas un texte, est ignorée.
`event_metadata(événement)` et `fields()` les rassemblent, dans un objet où un champ absent est vide (`Values`), pour qu'un modèle du push l'écrive sans erreur.

```python
def register(plugin):
	plugin.on("grid.event_metadata", lambda data: {"podcast": "https://radio.example/podcasts"})
```

Le point est demandé à chaque publication : le plugin répond de mémoire, sans lire la base à chaque fois.

## Sa section dans une fiche

([#611](https://github.com/dascritch/machincast/issues/611), [#591](https://github.com/dascritch/machincast/issues/591))

Le point du cœur « interface.<genre>_card » est demandé à l'ouverture d'une fiche, dans Machin interface, avec `card`, la fiche, `repository`, [le dépôt du plugin](#son-dépôt-en-base) sur sa connexion, et `parent` : « interface.event_card », « interface.bank_card », « interface.sequence_card », « interface.sound_card » et « interface.feed_card ».
Le plugin y répond une `machincast.interface.card.CardSection`, un `QWidget`, montrée au-dessus des boutons de la fiche, ou à côté de la liste de lecture dans celle d'un événement :

- `read(identifier)` lit l'élément, ou celui que la fiche copie, dans une transaction ; `None` pour un nouvel élément ;
- `write(identifier)` s'écrit dans la transaction de l'enregistrement de l'élément, et lève `machincast.interface.card.Refusal(message, *champs)` pour le refuser : la fiche le signale, et rien n'est écrit ;
- son signal `changed` rend la fiche modifiée ;
- dans la fiche d'un événement seulement, `replaces_items(True)` cache la liste de lecture, qu'elle remplace, `replaces_items(False)` la rend, `grid_widget()` rend ce qu'elle place sous les jours de la récurrence, au-dessus de l'explication des dates, par exemple la case qui la montre ; `None` par défaut ; `grid_replacement()` rend ce qui peut prendre la place de l'encadré de la grille, que `replaces_grid(True)` cache, et `replaces_grid(False)` rend ; `days_changed(jours)` reçoit les jours de la récurrence cochés, de 0 (lundi) à 6, à chaque changement ([#609](https://github.com/dascritch/machincast/issues/609)) ; `start_changed(jour)` le jour du début, ou `None` sans début ; `modified_grid(texte)` dit que la section a changé la grille aussitôt, sans attendre l'enregistrement, par exemple une session annulée : la barre d'état l'annonce, et Machin player relit la grille ; une section qui remplace la liste de lecture la dispense de l'avertissement d'une liste vide ([#661](https://github.com/dascritch/machincast/issues/661)) ; `replaces_settings(True)` fixe les réglages de l'événement : la fiche cache les lignes de son formulaire, sauf le nom interne, sa liste et les sections des autres plugins, qui ne s'écrivent plus, et `replaces_settings(False)` les rend ([#693](https://github.com/dascritch/machincast/issues/693)).
- dans toutes les fiches, son signal `opens(genre, identifiant, nom)` ouvre la fiche d'un élément ;
- dans toutes les fiches, `warning()` rend son avertissement, montré en haut de la fiche, sur le liseré orange, sous celui de la fiche elle-même, chacun sur sa ligne : il ne refuse rien ; vide par défaut, il est relu après chaque lecture de l'élément, et à chaque signal `warned` de la section ([#433](https://github.com/dascritch/machincast/issues/433)).

Une section qui n'a rien à montrer à côté de la liste de lecture d'un événement se cache (`hide()`), pour ne pas la décaler par rapport au formulaire et aux autres fiches : celle des émissions en alternance ne se montre que cochée, quand elle remplace la liste ; celles de « Genre » et de « Station ID régulier » placent leur champ dans le formulaire de la fiche, sous « Secours d'un stream tombé », et restent cachées.

## Suivre et vérifier les fiches

([#591](https://github.com/dascritch/machincast/issues/591))

Pour chaque genre d'élément, `event`, `bank`, `sequence`, `sound` et `feed`, trois points du cœur :

| Point | Comment | Données |
| --- | --- | --- |
| `interface.load_<genre>` | notifié, quand la fiche a lu l'élément | `category`, `identifier` (`None` pour un nouvel élément), `copy` |
| `interface.presave_<genre>` | demandé, quand la fiche est écrite, avant que l'enregistrement ne soit validé | `category`, `identifier`, `row` (sa ligne, en JSON, telle qu'écrite), `card`, `repository` |
| `interface.save_<genre>` | notifié, une fois l'élément enregistré | `category`, `identifier`, `row` |

À `interface.presave_<genre>`, une chaîne non vide refuse l'enregistrement : la fiche la signale, et rien n'est écrit.

```python
def register(plugin):
	plugin.on("interface.presave_bank", lambda data: refuser_sans_majuscule(data["row"]["internal_name"]))
```

Les points notifiés sont appelés dans le fil des plugins : ils ne touchent pas à l'écran, et ouvrent leur propre connexion pour lire la base.

## Ses menus

([#591](https://github.com/dascritch/machincast/issues/591))

- « interface.menu » est demandé à l'ouverture de la fenêtre, avec `window`, `repository` et `parent` : le plugin répond un `QMenu`, une `QAction`, ou une liste d'entre eux, placés dans la barre de menus avant « Aide ».
- « interface.events_list » est demandé à chaque lecture de l'onglet Événements, avec `repository` : le plugin répond, par identifiant d'événement, une `machincast.interface.lists.EventNote`, la récurrence à montrer à la place des jours (`recurrence`), et s'il joue le créneau à la place de la liste de lecture, qui, vide, n'est alors pas une anomalie (`replaces_items`) ([#661](https://github.com/dascritch/machincast/issues/661)).
	L'onglet Événements le demande hors du fil de l'interface, avec la connexion de sa recherche ([#1009](https://github.com/dascritch/machincast/issues/1009)) : le plugin ne touche pas à l'écran, et répond vite, un long calcul en Python arrêtant l'interface même d'un autre fil.
	Pour la semaine type, `share` dit la part de la largeur de son créneau que prend le bloc d'un événement quand il y est seul, 0.5 pour la moitié, et `slots_share` la même part pour une émission, par créneau où elle joue ([#856](https://github.com/dascritch/machincast/issues/856)) ; le cœur ne décide pas quand en laisser, c'est au plugin.
- « interface.list_columns » est demandé à la construction d'une liste, avec `category`, son genre : le plugin répond une `machincast.interface.lists.ListColumn`, ou une liste d'entre elles, les colonnes qu'il ajoute après celles de la liste, chacune avec son titre (`title`) et ses valeurs (`values`, appelé avec le dépôt du plugin, dans une transaction, à chaque lecture de la liste, qui rend le texte de chaque élément par identifiant) ([#711](https://github.com/dascritch/machincast/issues/711)).
	`values` est appelé hors du fil de l'interface, comme « interface.events_list » ; la liste se filtre et se trie par ses textes ([#1009](https://github.com/dascritch/machincast/issues/1009)).
- « interface.grid_check » est demandé à chaque lecture de la fenêtre « Vérifier la grille », du menu « Maintenance », avec `repository` et `now` : le plugin répond une liste de `machincast.interface.grid_check.Remnant`, les restes périmés qu'il garde pour la grille à venir, chacun avec son texte (`label`) et ce qui le retire (`remove`, appelé sans argument, dans la transaction de la fenêtre : il se sert du dépôt donné, construit sur la même connexion), après confirmation ([#703](https://github.com/dascritch/machincast/issues/703)).
- « interface.context_menu » est demandé au clic droit sur une ligne d'une liste, des sonores d'une banque ou des résultats d'une recherche ([#1097](https://github.com/dascritch/machincast/issues/1097)), hors d'un choix d'éléments, avec `menu`, `category`, `identifiers` (la sélection, ou la ligne cliquée), `clicked`, `parent` et `announce(texte)`, qui écrit dans la barre d'état : le plugin ajoute ses entrées au menu.
- « interface.sound_criteria » est demandé à chaque ouverture de l'entonnoir d'un tableau qui montre des sonores, airplay, simulation, recherche, liste ou choix de sonores, sans données : le plugin répond un `machincast.interface.sound_criteria.Criterion`, un filtre que règle une petite fenêtre, d'une phrase ([#827](https://github.com/dascritch/machincast/issues/827)). Il donne la colonne du filtre (`column`), son entrée dans l'entonnoir (`entry`), le titre de la fenêtre (`title`), le début de la phrase (`before`), ses comparaisons par leur texte (`operators`, des `machincast.interface.filters.Operator` ; une seule ne se choisit pas), le champ (`field`, qui rend un widget et de quoi lire sa valeur et le texte à en montrer), et la fin de la phrase (`after`). Il est demandé dans le fil de l'interface : il répond vite, et ne lit la base qu'à l'ouverture de sa fenêtre, comme le plugin `tags`.
- « interface.launched » est demandé une fois la fenêtre de Machin interface montrée, avec `parent`, cette fenêtre : le plugin peut y ouvrir sa propre fenêtre pour finir son réglage, comme le plugin `streaming`, qui ouvre la fiche d'une première destination s'il n'en existe aucune ([#372](https://github.com/dascritch/machincast/issues/372)).
- « interface.on_air_outputs » est demandé à la construction du bloc des cartes son, dans la page « Audio » des Paramètres du service et l'assistant Machin prepare, avec `parent` : le plugin répond une liste de `machincast.interface.sound_cards.OnAirOutput`, les sorties de l'antenne qu'il fait, comme un stream, chacune une ligne en lecture seule sous la carte de l'antenne et son niveau, avec son intitulé (`caption`), son texte (`text`) et son infobulle (`tooltip`), cachées avec la ligne de l'antenne ([#386](https://github.com/dascritch/machincast/issues/386)).
- « interface.banners » est demandé toutes les secondes, sans données, pour le bandeau au-dessus des onglets (`machincast.interface.plugin_banners`) : le plugin répond une liste de messages, une ligne chacun, pour ce qui ne peut pas attendre l'ouverture de sa fenêtre, comme un stream en échec : un texte, ou un `Banner(texte, ((libellé, fonction), …))`, qui porte des boutons ([#828](https://github.com/dascritch/machincast/issues/828)), et répond les mêmes fonctions tant que le message reste ; le bandeau disparaît quand aucun plugin n'a rien à dire. Il répond vite, sans réseau, comme « interface.plugin_notice » ([#822](https://github.com/dascritch/machincast/issues/822)).
- « interface.cut_menu » est demandé à chaque construction du sous-menu « Couper » de l'antenne, dans le menu « Diffusion » comme au clic droit sur un sonore de l'onglet Antenne, avec `menu`, `repository`, `parent`, `modified_grid()`, qui fait relire la grille à Machin player, `announce(texte)`, qui écrit dans la barre d'état, et `preview(sonore)`, qui ouvre la pré-écoute d'un sonore : le plugin ajoute ses entrées au menu ([#473](https://github.com/dascritch/machincast/issues/473)).
- Le menu « Plugins » ouvre sa fenêtre et ses réglages (ci-dessous) ; « interface.plugin_notice » est demandé à chaque ouverture de ce menu, sans données : le plugin répond un court texte, ce qui demande d'agir dans sa fenêtre, que son entrée montre après son nom, avec l'icône d'avertissement, ou `None` ou un texte vide quand il n'a rien à signaler ([#781](https://github.com/dascritch/machincast/issues/781)). Il est demandé dans le fil de l'interface, à chaque ouverture du menu : il répond vite, sans réseau.

## Ajouter un format aux exports de tableau

([#391](https://github.com/dascritch/machincast/issues/391), `machincast.plugins.tables`)

Le point du cœur « interface.table_formats » est demandé par Machin interface, sans donnée, à chaque export : « Exporter ce tableau… », l'onglet Airplay, l'onglet Simulation, et le planning du plugin « Calendrier » en CSV.
Le plugin répond un `machincast.plugins.tables.TableFormat`, proposé après le CSV dans le sélecteur de fichier :

```python
from machincast.plugins.tables import POINT, TableFormat


def register(plugin):
	plugin.on(POINT, lambda data: TableFormat("Tableau Markdown", ".md", ecrire))


def ecrire(table):
	"""Rend le contenu du fichier, en octets."""
	lignes = [" | ".join(table.titles)]
	for ligne in table.rows:
		lignes.append(" | ".join(str(cellule.value) for cellule in ligne))
	return "\n".join(lignes).encode()
```

- `table.name`, `table.titles` et `table.rows` sont figés ; une cellule a sa valeur, `value`, un texte, une date avec son fuseau, une durée ou `None`, et sa couleur, `colour`, `#rrggbb` ou `None`.
- Le cœur choisit le nom du fichier, y ajoute l'extension, refuse un fichier sonore ou un fichier qui n'est pas de MachinCast, et écrit les octets rendus.
- Une exception du plugin est consignée, et l'export annonce sa raison, sans rien écrire.
- Un plugin qui a plusieurs formats s'abonne une fois pour chacun, comme [`spreadsheets`](../../../plugins/spreadsheets/README.md).

## Teinter la forme d'onde d'un fichier

([#807](https://github.com/dascritch/machincast/issues/807), `machincast.interface.wave_tint`)

Le point du cœur « interface.wave_tint » est demandé par Machin interface, sans donnée, à la construction de chaque forme d'onde, dans la pré-écoute, la fiche d'un sonore, l'onglet Antenne et l'onglet Enchaînements.
Le plugin répond une `machincast.interface.wave_tint.WaveTint` :

```python
from machincast.interface.wave_tint import WaveTint


def register(plugin):
	plugin.on("interface.wave_tint", lambda data: WaveTint(((0.0, 250.0), (250.0, 4000.0)), couleur))


def couleur(niveaux, texte):
	"""niveaux : celui de chaque bande ; texte : la couleur du dessin sans plugin. Rend une QColor."""
	return texte
```

- `bands` : les bandes de fréquences dont le plugin veut le niveau, en hertz, de la borne basse comprise à la borne haute exclue ; au plus 24 kHz.
- `colour(niveaux, texte)` : la couleur d'une colonne de la frise, d'après le niveau moyen de chaque bande, dans l'ordre des bandes, des mesures qui y tombent, et la couleur du texte, celle du dessin sans plugin.
	La frise la dessine aux opacités de ses deux courbes, crêtes et niveau moyen : le plugin donne la teinte, non la luminosité.
	Elle est appelée dans le fil de l'interface, une fois par colonne, puis gardée : elle répond vite, sans réseau ; son échec est consigné, et la forme d'onde redevient grise.
- Le niveau d'une bande est mesuré par FFT, à 62,5 Hz par bande : une bande plus étroite est sans effet.
- La première réponse valide l'emporte ; sans réponse, la forme d'onde est grise.

## Les points d'entrée d'un nouveau plugin

À la création de chaque plugin, la liste des points d'entrée qu'il propose est revue avec le responsable du projet ([#348](https://github.com/dascritch/machincast/issues/348)) : menu général, menu contextuel, section d'une fiche, vérification avant l'enregistrement, points de Machin player, de Machin indexer ou de Machin webserver, `log_incident`, et les points qu'il déclare pour d'autres plugins (`plugin.declare`).
Un besoin qu'aucun point ne couvre est un ticket du cœur, qui ajoute son point à `points.CORE`, décrit.

## Ses réglages dans l'interface

Le menu « Plugins » de Machin interface ouvre la fenêtre de chaque plugin activé, avec son nom, sa version et sa description ([#587](https://github.com/dascritch/machincast/issues/587)).
La fenêtre n'a pas de bouton « Fermer » : la croix et Échap la ferment, et un plugin qui enregistre la ferme à la fin de son enregistrement par `self.window().close()`, et son bouton « Enregistrer » est grisé tant qu'un champ n'a pas changé ([#959](https://github.com/dascritch/machincast/issues/959)).
Un plugin qui s'accroche à `Machin_interface` y ajoute ses réglages en répondant au point demandé `interface.plugin_window` un `QWidget`, dont le parent est la fenêtre (`data["parent"]`) :

```python
from PySide6.QtWidgets import QCheckBox


def register(plugin):
	plugin.on("interface.plugin_window", lambda data: QCheckBox("Sonner les heures", data["parent"]))
```

Seul le plugin de la fenêtre est demandé (`Points.collect_from`) ; ses réglages s'enregistrent où il le décide, dans sa section `[plugins.<nom>]` ou ses tables.
Un plugin virtuel n'a pas de code pour y répondre : la fenêtre principale ajoute elle-même ses réglages, par `PluginWindow.offer_settings`, comme le format des sonores de « public_title » ([#170](https://github.com/dascritch/machincast/issues/170)).

## Ses gabarits dans l'intranet

Les pages de Machin webserver viennent de gabarits Jinja2, dans `src/machincast/webserver/templates/` ([#597](https://github.com/dascritch/machincast/issues/597)).
Un plugin qui s'accroche à `Machin_webserver` en surcharge un en fournissant, dans son `templates/`, un fichier du même nom ; le premier plugin, dans l'ordre de `[plugins] enabled`, l'emporte.
Pour ajouter à l'original plutôt que le remplacer, le gabarit l'étend sous le nom `machincast/<nom>` :

```jinja
{# plugins/horloge/templates/documentation.html.jinja #}
{% extends "machincast/documentation.html.jinja" %}
{% block main %}{{ super() }}<p>{{ _("Next event") }}</p>{% endblock %}
```

L'échappement est automatique ; une variable absente est une erreur. Une page du plugin rend ses propres gabarits par `tools.render("horloge.html.jinja", nom=…)`.

La grille horaire du calendrier vient aussi de ces gabarits ([#736](https://github.com/dascritch/machincast/issues/736)) : `hour_grid.html.jinja`, la semaine, `hour_grid_document.html.jinja`, le document autonome que reprennent les plugins « calendar » et « push », `hcalendar.html.jinja` et `vcalendar.html.jinja`, l'hCalendar, et `metadata.html.jinja`, une valeur de métadonnées ; un plugin les surcharge de même.
Hors de l'intranet, dans l'interface ou Machin player, un plugin rend ses propres gabarits, ceux de son paquet, par `machincast.templating.Templates` :

```python
from machincast import templating
from machincast_horloge.texts import t

TEMPLATES = templating.Templates("machincast_horloge", gettext=t)
TEMPLATES.render("cadran.html.jinja", nom="Matinale")  # machincast_horloge/templates/cadran.html.jinja
```

Ses textes s'y écrivent `_("…")`, que `t` traduit.
Une traduction y est sûre : Jinja2 l'écrit telle quelle, sans échapper son apostrophe ; les valeurs qu'elle reçoit par `.format(…)` sont échappées.
Les plugins « calendar » (`days.html.jinja`) et « cartwall » (`section.html.jinja`, sa section de l'accueil de l'intranet) le font ainsi.

## Ses pages dans l'intranet

Un plugin qui s'accroche à `Machin_webserver` y ajoute ses pages, ses routes d'API et ses fichiers statiques ([#588](https://github.com/dascritch/machincast/issues/588)), en répondant au point demandé `intranet.extensions` une `machincast.webserver.extensions.Extension` :

```python
from dataclasses import dataclass
from pathlib import Path

from machincast.shared.protocol import player_pb2 as contract
from machincast.webserver.extensions import Endpoint, Extension, HomeSection, Page, dto_schema

STATIC = Path(__file__).parent / "static"


async def cadran(tools, request):
	return f'<p id="horloge">{tools.session.user}</p>'


async def cadran_accueil(tools, request):
	return '<section id="horloge"><h2>Horloge</h2></section>'


async def sonner(tools, request):
	answer = await tools.ask(contract.Request(insert=contract.Insert(sequence_id=12)))
	return 200, {"outcome": answer.outcome.value, "reason": answer.reason}


@dataclass(frozen=True)
class SonnerDTO:
	outcome: str
	reason: str | None


def register(plugin):
	plugin.on(
		"intranet.extensions",
		lambda data: Extension(
			pages=(Page("", "Horloge", cadran, navigation="Horloge", assets=("horloge.css", "horloge.js")),),
			endpoints=(
				Endpoint(
					"POST",
					"sonner",
					sonner,
					role="actions",
					summary="Fait sonner l'horloge",
					responses={"200": dto_schema(SonnerDTO)},
				),
			),
			static=STATIC,
			home=(HomeSection(cadran_accueil, assets=("horloge.css",)),),
		),
	)
```

- Une page est servie en GET sous `/plugins/<nom>/<chemin>`, dans le gabarit de l'intranet ; avec un libellé (`navigation`), elle entre au bandeau.
- Une section de l'accueil (`HomeSection`) s'ajoute sous l'antenne en direct, sans page ni entrée au bandeau, pour un compte du rôle demandé ; vide, elle n'ajoute rien.
- Une route d'API est servie sous `/api/v1/plugins/<nom>/<chemin>`, en GET ou en POST, et rend un statut et une valeur JSON.
	Le schéma OpenAPI de l'API, `/api/v1/openapi.json`, la décrit avec son plugin, son rôle et son résumé, `summary` ([#602](https://github.com/dascritch/machincast/issues/602)).
	Elle déclare le schéma de chacune de ses réponses dans `responses`, par code de statut, déduit d'un DTO du plugin par `dto_schema` ([#1176](https://github.com/dascritch/machincast/issues/1176)) : un schéma fermé, construit sur la même définition que la réponse.
	Sans schéma déclaré, la réponse garde un schéma vide dans le document.
- Le rôle demandé (`role`) est `consult`, par défaut, ou `actions` ; sans session, une page mène à la connexion et une route répond 401 ; un rôle insuffisant reçoit 403.
- Les fichiers statiques sont ceux d'un seul répertoire (`static`), servis sous `/plugins/<nom>/static/`, aux types `.css`, `.js`, `.svg`, `.png`, `.woff2` et `.json`.
	L'intranet refuse les styles et les scripts écrits dans la page : ils vont dans ces fichiers, que la page charge par `assets`.
- Avec le service, `Machin_webserver` n'a **aucun accès au réseau** ([#1183](https://github.com/dascritch/machincast/issues/1183)) : une page ou une route n'appelle donc aucun site.
	Ce qui vient d'ailleurs se demande dans un autre binaire, comme `Machin_cast`, qui le range en base.
- `tools` donne la session (`tools.session.user`, `tools.session.role`), [le dépôt du plugin](#son-dépôt-en-base), ouvert au rôle `machincast_webserver` dans un fil à part (`await tools.repository(open_genres, fonction)`, avec ce que rend `plugin.repository`), le dernier état de l'antenne (`await tools.state()`), l'agenda (`await tools.agenda(date)`) et le rendu des gabarits (`tools.render(...)`) ; l'état et les demandes sont des messages du [contrat](contrat-player.md).
	Les demandes à Machin player se font au nom du compte par `await tools.ask(demande)`.
	Une route qui laisse son appelant renvoyer une demande sans qu'elle soit rejouée met dans `demande.id` l'identifiant qu'il donne, nouveau à chaque demande : Machin player retient sa réponse une minute, et refuse un identifiant déjà pris par une autre ([#1174](https://github.com/dascritch/machincast/issues/1174)).
	Elle est réservée aux sessions du rôle `actions` : une session `consult` reçoit un refus sans rien envoyer sur la socket, même depuis une route GET déclarée `consult` ([#1175](https://github.com/dascritch/machincast/issues/1175)).
	La réponse porte une issue, `answer.outcome` : `done`, `refused` avec `answer.reason`, ou `unknown` quand Machin player n'a pas répondu après l'envoi ([#1173](https://github.com/dascritch/machincast/issues/1173)).
	Un plugin n'ouvre ni la base ni la socket de Machin player lui-même.

Détails : [spécification, § 14.3](../spec/14-plugins/14.3-pages-et-routes-intranet.md).

### Le style d'une page

Une page ou une section a le style de l'intranet sans rien charger de plus ([#727](https://github.com/dascritch/machincast/issues/727)). Les éléments courants prennent les classes de [Pure](https://github.com/pure-css/pure), que l'intranet met aux couleurs de l'interface, en thème clair comme en thème sombre :

| Élément | Comment l'écrire |
| --- | --- |
| Bouton, ou lien qui en a l'aspect | `class="pure-button"` ; celui qui valide la page, `class="pure-button pure-button-primary"` ; grisé, `disabled`, sa raison dans `title` |
| Formulaire | `class="pure-form pure-form-stacked"`, chaque champ dans son `<label>` |
| Tableau | `class="pure-table pure-table-striped"`, ses titres de colonnes dans un `<thead>` |
| Menu | `class="pure-menu"`, sa liste `pure-menu-list`, chaque entrée `pure-menu-item` et son lien `pure-menu-link` |
| Partie d'une page | une `<section>` qui commence par un `<h2>` |
| Message d'erreur | `role="alert"` |
| Texte secondaire | `class="discret"` |

```html
<section id="horloge">
	<h2>Horloge</h2>
	<p class="discret">Elle sonne toutes les heures.</p>
	<button type="button" class="pure-button">Sonner maintenant</button>
</section>
```

La feuille de style du plugin ne garde que ce qui lui est propre. Elle prend ses couleurs aux variables de l'intranet, sans quoi la page se lit mal dans un des deux thèmes :

| Variables | Ce qu'elles colorent |
| --- | --- |
| `--fond` | la page |
| `--vue`, `--vue-alternee` | un tableau, une liste ou un champ ; une ligne sur deux |
| `--bouton`, `--selection` | un bouton ; ce qui est choisi, enfoncé ou survolé |
| `--texte`, `--discret`, `--lien`, `--alerte` | un texte, un texte secondaire, un lien, une erreur |
| `--cadre`, `--accent` | un trait ou un contour ; le contour de ce qui est actif |

## Ses propriétés, dans la colonne properties

([#607](https://github.com/dascritch/machincast/issues/607))

Les éléments, `events`, `banks`, `sounds`, `sequences` et `feeds`, comme `api_users` et `api_sessions`, ont une colonne `properties`, un objet JSON.
Un plugin y range ce qui lui est propre sous la clé de son nom, `{"horloge": {…}}`, sans toucher aux autres clés : `properties = properties || jsonb_build_object('horloge', %s::jsonb)`.
C'est le premier choix, avant une table du plugin, dont la création se demande d'abord au mainteneur.

## Son dépôt en base

([#925](https://github.com/dascritch/machincast/issues/925))

Un plugin ne reçoit pas la connexion à la base.
Il déclare un port, avec les seules opérations dont il a besoin, et dit une fois comment construire son adaptateur ; le cœur le lui donne sous la clé `repository`, dans les points qui touchent à la base :

```python
def register(plugin):
	plugin.repository(PostgresGenres)
	plugin.on("interface.event_card", lambda data: GenreSection(data["repository"], data["parent"]))
```

`PostgresGenres(connection)` est construit à chaque appel, sur la connexion du moment : celle de la fiche, dont l'enregistrement est la transaction, ou celle de la lecture d'une liste, hors du fil de l'interface.
Le dépôt n'ouvre donc pas de transaction, et laisse passer les erreurs de PostgreSQL à la fiche.

Hors d'une fiche ou d'une liste, pour la fenêtre du plugin ou ce qu'il garde en mémoire et relit de temps en temps, il ouvre son dépôt lui-même : `plugin.repository` rend de quoi le faire, un `Opener` (`machincast.plugins.repository`), sur sa propre connexion, au rôle du binaire.

```python
open_genres = plugin.repository(PostgresGenres)

try:
	with open_genres() as genres:
		genres.save(kept, colours)
except Unreachable as error:
	message.setText(str(error))
```

Ce qui est écrit est validé à la sortie du `with`, ou annulé sur une erreur.
Une erreur de PostgreSQL y devient `Unreachable`, du même module : ni la fenêtre ni ses tests n'importent `psycopg`.

Le plugin `color_the_shows` en donne le modèle ([#913](https://github.com/dascritch/machincast/issues/913)) :

| Fichier | Ce qu'il contient |
| --- | --- |
| `genres_repository.py` | le port, un `Protocol` ; ni `psycopg` ni Qt |
| `genres_postgres.py` | l'adaptateur, seul à écrire du SQL |
| `tests/genre_doubles.py` | la doublure en mémoire, que reçoivent les scénarios des règles et des écrans |
| `tests/contrat/` | la suite de contrat, jouée sur la doublure et sur PostgreSQL par le job « Contrat de l'ordonnanceur » de la CI |

Les noms des fichiers de `tests/` sont propres au plugin, `genre_doubles.py` et non `doubles.py` : la CI joue les suites de contrat de tous les plugins ensemble.

Un plugin qui ne déclare pas de dépôt ne reçoit rien de la base : ni `repository`, ni connexion.
Les trois points auxquels Machin player attend une réponse, `player.before_choice`, `player.sound_gain` et `player.sound_effects`, donnent des valeurs, jamais un dépôt ([#1155](https://github.com/dascritch/machincast/issues/1155)) : un plugin qui a besoin d'autre chose ouvre le sien, sur sa propre connexion.

## Ses tables et son install.sh

([#586](https://github.com/dascritch/machincast/issues/586), `machincast.plugins.schema`)

Les tables d'un plugin viennent de ses migrations, dans `migrations/`, au format de celles du cœur ([règles de la base](../regles/base-de-donnees.md#migrations)) : `<nom>.NNNN.<sujet>.sql` et son annulation `<nom>.NNNN.<sujet>.rollback.sql`.
Préfixés du nom du plugin, leurs identifiants ne croisent jamais ceux du cœur ni ceux d'un autre plugin.

```sql
-- plugins/horloge/migrations/horloge.0001.sonneries.sql
CREATE TABLE horloge__sonneries (
	id bigserial PRIMARY KEY,
	sound_id bigint REFERENCES sounds (id) ON DELETE CASCADE,
	ring text NOT NULL
);
GRANT SELECT ON horloge__sonneries TO machincast_player;
```

- Une table d'un plugin peut désigner celles du cœur ; jamais l'inverse : le cœur ignore ses plugins.
	Une clé étrangère vers le cœur cascade (`ON DELETE CASCADE`) ou se met à `NULL`, pour que la suppression d'un élément du cœur ne dépende jamais d'un plugin.
- Ses `GRANT` ne donnent qu'aux rôles des binaires où il s'accroche (`machincast_player` pour `Machin_player`…) : l'installation refuse un plugin qui donne à un autre.
- Quand le plugin **quitte un binaire**, la migration qui donnait à son rôle reste, et une nouvelle migration lui retire tous ses droits ([#1124](https://github.com/dascritch/machincast/issues/1124)) :

	```sql
	-- plugins/horloge/migrations/horloge.0002.depart.sql
	REVOKE SELECT ON horloge__sonneries FROM machincast_player;
	```

	Tant qu'il lui en reste un, l'installation refuse le plugin, et nomme la migration, le rôle et chaque droit.
	Un droit donné sur des colonnes se retire avec les mêmes : `GRANT UPDATE (ring, sound_id)`, puis `REVOKE UPDATE (ring, sound_id)`.
- Quand il **s'accroche à un binaire de plus**, une nouvelle migration donne à son rôle les seuls droits dont ce binaire a besoin. Elle ne touche pas à ceux des autres.
- Chaque table, vue, séquence ou type qu'il crée commence par son nom suivi de `__` : `horloge__sonneries`, `cartwall__buttons` ; un tiret du nom devient `_` (`mini-horloge` : `mini_horloge__`). L'installation refuse une migration qui crée une table sans ce préfixe : elle ne croise jamais celles du cœur ni d'un autre plugin.

Ses tables ne sont créées que par son `install.sh` : un plugin qui a des migrations sans `install.sh` est refusé ([#587](https://github.com/dascritch/machincast/issues/587)).
- À la validation des « Paramètres du service… » qui l'activent, Machin interface lance son `install.sh`, avec `--backups` et `--config`, sans terminal.
- `./install.sh`, celui de MachinCast, relance celui de chaque plugin activé, avec `--config` (et `--simulation` en simulation), pour ses mises à jour.
Inutile de déclarer ses propres tables dans `requires.tables` : tant que ses migrations ne sont pas appliquées, chaque binaire l'écarte, et dit comment l'installer.

Son `install.sh` lance l'installation commune, avec le Python du venv de MachinCast, `MACHINCAST_PYTHON` quand l'interface le lance ; il peut faire d'autres préparatifs avant :

```bash
#!/usr/bin/env bash
# Installe ou met à jour le plugin (sans option), le désinstalle (--remove), ou dit ce qui serait fait (--simulation).
set -euo pipefail
plugin="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${MACHINCAST_PYTHON:-${plugin}/../../.venv/bin/python}" -m machincast.plugins.installation "${plugin}" "$@"
```

- Sans option, il applique les migrations qui manquent, sur la base de production, après une sauvegarde (`pg_dump`, comme `Machin maintenance-db`) ; rien s'il n'y a rien à faire.
- `--remove` annule ses migrations, après une sauvegarde : ses tables partent, aucune table du cœur ni d'un autre plugin n'est touchée.
- `--simulation` dit ce qui serait fait, sans rien faire.
- Des migrations mal nommées, sans annulation, ou qui donnent au mauvais rôle, refusent l'installation (code 2), sans sauvegarde ni changement ; une sauvegarde ou une base en échec, code 1.

`Machin maintenance-db` ne touche pas aux tables des plugins : seul leur `install.sh` les crée, les met à jour ou les retire.

## Le tester

Les tests d'un plugin sont dans son `tests/`, à part de ceux de MachinCast.
`bin/Machin dev-test` les lance après ceux du cœur, un `mypy --strict` et un `pytest` par plugin ; `bin/Machin dev-test --scenarios plugins` ne lance que ceux-là, avec les scénarios du socle.
