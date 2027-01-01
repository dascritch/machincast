# language: fr
Fonctionnalité: Mettre en forme ce que lisent les auditeurs
	En tant que technicien radio,
	je veux ajuster le format des informations publiques,
	afin de suivre le style demandé par la direction d'antenne.

	https://github.com/dascritch/machincast/issues/170. Le nom public d'un événement, d'une séquence ou d'une banque est un
	texte fixe, qui remplace un artiste et un titre masqués, ou un format, qui cite {artiste} ou {titre} et les met en forme
	quand ils ne sont pas masqués. La même règle vaut sur toutes les sorties publiques (machincast.shared.public_text).

	Plan du scénario: Un format met en forme l'artiste et le titre, un texte fixe les remplace quand ils sont masqués
		Étant donné le sonore « Café de Minuit », de « Les Gaufres Électriques », <masquage>
		Et le nom public <evenement> pour l'événement, <sequence> pour la séquence et <banque> pour la banque
		Alors les auditeurs lisent « <texte> »

		Exemples:
			| masquage | evenement            | sequence  | banque                           | texte                                              |
			| affiché  | vide                 | vide      | ♪ {artiste} - {titre} - Ma Radio    | ♪ Les Gaufres Électriques - Café de Minuit - Ma Radio |
			| affiché  | vide                 | vide      | {title} by {artist}              | Café de Minuit by Les Gaufres Électriques          |
			| affiché  | La Nuit              | vide      | ♪ {titre}                        | ♪ Café de Minuit                                   |
			| affiché  | La Nuit : {titre}    | S {titre} | ♪ {titre}                        | La Nuit : Café de Minuit                           |
			| affiché  | La Nuit              | vide      | Pubs                             | Les Gaufres Électriques – Café de Minuit           |
			| affiché  | vide                 | vide      | vide                             | Les Gaufres Électriques – Café de Minuit           |
			| masqué   | vide                 | vide      | ♪ {artiste} - {titre}            | Radio Thune                                        |
			| masqué   | La Nuit : {titre}    | vide      | Pubs                             | Pubs                                               |
			| masqué   | La Nuit              | vide      | ♪ {titre}                        | La Nuit                                            |

	Plan du scénario: Le format général sert quand aucun nom public n'a de format qui convienne
		Étant donné le sonore « Café de Minuit », de « Les Gaufres Électriques », <masquage>
		Et le nom public <evenement> pour l'événement, vide pour la séquence et <banque> pour la banque
		Et le format général « ♪ {titre}, de {artiste} »
		Alors les auditeurs lisent « <texte> »

		Exemples:
			| masquage | evenement         | banque              | texte                                        |
			| affiché  | vide              | vide                | ♪ Café de Minuit, de Les Gaufres Électriques |
			| affiché  | La Nuit           | Pubs                | ♪ Café de Minuit, de Les Gaufres Électriques |
			| affiché  | vide              | {titre} !           | Café de Minuit !                             |
			| affiché  | La Nuit : {titre} | vide                | La Nuit : Café de Minuit                     |
			| masqué   | vide              | vide                | Radio Thune                                  |
			| masqué   | La Nuit : {titre} | Pubs                | Pubs                                         |

	Scénario: Le format général ne sert que si le sonore a tout ce qu'il cite
		Étant donné un sonore affiché, d'artiste vide et de titre Indicatif
		Et le nom public vide pour l'événement, vide pour la séquence et vide pour la banque
		Et le format général « ♪ {titre}, de {artiste} »
		Alors les auditeurs lisent « Indicatif »

	Plan du scénario: Un format ne sert que si tout ce qu'il cite est connu
		Étant donné un sonore affiché, d'artiste <artiste> et de titre <titre>
		Et le nom public <evenement> pour l'événement, vide pour la séquence et <banque> pour la banque
		Alors les auditeurs lisent « <texte> »

		Exemples:
			| artiste | titre   | evenement             | banque     | texte        |
			| vide    | Indicatif | ♪ {artiste} - {titre} | vide       | Indicatif    |
			| vide    | Indicatif | ♪ {artiste} - {titre} | ♪ {titre}  | ♪ Indicatif  |
			| vide    | vide    | ♪ {titre}             | vide       | Radio Thune  |
			| vide    | vide    | ♪ {titre}             | Pubs       | Pubs         |

	Plan du scénario: Ce qui n'est pas un champ connu reste tel quel
		Étant donné un sonore affiché, d'artiste <artiste> et de titre Café
		Et le nom public vide pour l'événement, vide pour la séquence et <banque> pour la banque
		Alors les auditeurs lisent « <texte> »

		Exemples:
			| artiste | banque                      | texte                  |
			| Duo     | {titre} {annee} {} { 100 %s | Café {annee} {} { 100 %s |
			| {titre} | {artiste} : {titre}         | {titre} : Café         |
			| A\1B    | {artiste}                   | A\1B                   |
