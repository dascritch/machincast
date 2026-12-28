# language: fr
Fonctionnalité: Déposer les documents de Push dans un stockage S3 (https://github.com/dascritch/machincast/issues/682)
	En tant que technicien radio,
	je veux que « push » dépose ses envois dans un bucket AWS S3 ou compatible,
	afin que nos informations d'antenne arrivent là où nos partenaires les attendent.

	Contexte:
		Étant donné un web en mémoire, le 2026-12-27 à 20:30
		Et la clé des secrets « clé »

	Scénario: Chaque document est un objet, sous l'adresse de la destination
		Étant donné la destination « site », à l'adresse « https://s3.exemple/ma-radio/antenne/ »
		Et l'adresse « https://s3.exemple/ma-radio/antenne/onair.xml » accepte un objet
		Et la publication « emission », vers « site », avec le document « onair.xml » : « {{ event(0).name }} »
		Et l'antenne :
			| quoi  | rang | nom         | début | fin |
			| event | 0    | La matinale |       |     |
		Quand Machin cast annonce un nouvel événement
		Alors l'objet « https://s3.exemple/ma-radio/antenne/onair.xml » est bientôt « La matinale », de type « application/xml »
		Et le log n'a aucun incident

	Plan du scénario: La signature est celle d'Amazon
		Ces signatures viennent de botocore, la bibliothèque d'Amazon, à la même heure et avec la même clé.
		Quand un objet est signé pour « <adresse> », dans la région « <région> », de type « <type> »<public> : « <contenu> »
		Alors sa signature est « <signature> »

		Exemples:
			| adresse                                                                                | région    | type            | public               | contenu            | signature                                                        |
			| https://s3.eu-west-3.amazonaws.com/ma-radio/antenne/onair.xml                          | eu-west-3 | application/xml |                      | <e>La matinale</e> | 180b2e35f41ce217cb1790bbbefbe63536801393a4a85ff448bc78030e877a88 |
			| https://ma-radio.s3.eu-west-3.amazonaws.com/%C3%A9mission%20du%20soir/affiche.jpg      | eu-west-3 | image/jpeg      | , lisible par tous   | image              | 9b20e386e90d6cc3480caa27f7c49964c676faee3790e0291e3fe6ef859095b6 |
			| http://127.0.0.1:9000/ma-radio/onair.xml                                               | us-east-1 | application/xml |                      | rien               | aba7c0bd879468e73f0c6dd2d0d58de43e9808680db931ea05dbaa55165a909b |

	Scénario: Une adresse accentuée s'écrit comme S3 la signe
		Étant donné la destination « site », à l'adresse « https://s3.exemple/ma radio/émission »
		Quand la destination reçoit « onair.xml »
		Alors la demande va à « https://s3.exemple/ma%20radio/%C3%A9mission/onair.xml »

	Scénario: La clé secrète ne part jamais
		Étant donné la destination « site », à l'adresse « https://s3.exemple/ma-radio »
		Quand la destination reçoit « onair.xml »
		Alors aucune demande ne contient la clé secrète

	Scénario: Un objet se rend lisible par tous si la destination le demande
		Étant donné la destination « site », à l'adresse « https://s3.exemple/ma-radio », lisible par tous
		Quand la destination reçoit « onair.xml »
		Alors la demande a l'en-tête « x-amz-acl » valant « public-read »

	Scénario: Un refus du stockage se dit avec son nom
		Étant donné la destination « site », à l'adresse « https://s3.exemple/ma-radio »
		Et l'adresse « https://s3.exemple/ma-radio/onair.xml » refuse par « SignatureDoesNotMatch »
		Quand la destination reçoit « onair.xml »
		Alors l'envoi échoue, en disant « onair.xml: HTTP 403, SignatureDoesNotMatch »

	Scénario: Une adresse qui n'est pas du web se dit
		Étant donné la destination « site », à l'adresse « s3://ma-radio/antenne »
		Quand la destination reçoit « onair.xml »
		Alors l'envoi échoue, en disant « pas l'adresse d'un stockage »

	Scénario: La fenêtre règle le stockage, et l'essai y dépose par Machin cast
		Étant donné l'adresse « https://s3.exemple/ma-radio/machincast_test.json » accepte un objet
		Quand la fenêtre du plugin s'ouvre
		Et je crée la destination « site »
		Et je règle la destination :
			| champ            | valeur                       |
			| Mode d'envoi     | Stockage S3                  |
			| Adresse          | https://s3.exemple/ma-radio  |
			| Clé d'accès      | AKIDEXEMPLE                  |
			| Clé secrète      | secret/exemple               |
		Alors la destination montre les champs « Mode d'envoi, Adresse, Région, Clé d'accès, Clé secrète, Lisible par tous, Tentatives, Attente entre les tentatives »
		Quand je clique sur « Tester la destination »
		Alors le résultat dit bientôt « “site”: Envoyé : déposé dans https://s3.exemple/ma-radio »
		Quand j'enregistre la destination
		Alors « secret/exemple » n'est enregistré que dans les secrets de « site »
