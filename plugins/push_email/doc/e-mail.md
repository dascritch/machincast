# Envoyer les documents par e-mail

Le plugin « E-mail pour Push » ajoute un mode d'envoi à [Push](../../push/doc/push.md), **E-mail**.
Tous les documents d'une publication font un seul e-mail : la grille aux programmateurs à chaque changement, ou l'émission qui commence à une équipe.
Les destinations, les publications et leurs templates se règlent dans la fenêtre de Push.

L'administrateur du poste l'active dans les **Paramètres du service…**, onglet « Plugins » ; le cocher coche aussi « Push ».

## Régler la destination

1. Créer la destination, puis choisir **Mode d'envoi** : **E-mail**.
2. **Serveur d'envoi (SMTP)**, **Port** et **Chiffrement** : ceux que donne l'hébergeur des adresses, le plus souvent 587 et STARTTLS, ou 465 et TLS.
3. **Identifiant** et **Mot de passe** du compte qui envoie. Certains hébergeurs demandent un « mot de passe d'application », à créer chez eux.
4. **Expéditeur** : l'adresse de la radio, `Radio <antenne@radio.example>`.
5. **Destinataires** : une adresse, ou plusieurs, séparées de virgules. Ils ne se voient pas les uns les autres.
6. **Contact pour se désinscrire** : une personne de la radio, avec son adresse ou son numéro. Rien ne part sans lui ([Désinscrire une personne](#désinscrire-une-personne)).
7. **Objet**, si la publication n'en donne pas.
8. **Tester la destination** : l'essai part vraiment, à tous les destinataires. Puis **Enregistrer**.

## Écrire l'e-mail

| Document | Dans l'e-mail |
| --- | --- |
| `subject.txt` | L'objet, d'après un template : `À l'antenne : {{ event(0).name }}`. |
| Un autre `.txt` | Le texte. |
| Le premier `.html` | La version mise en forme, que montrent la plupart des messageries. |
| Une image, un calendrier `.ics`, tout autre fichier | Une pièce jointe. |

Sans aucun texte, l'e-mail renvoie à ses pièces jointes.

## Désinscrire une personne

Le RGPD permet à une personne de s'opposer à ces envois.
Chaque e-mail finit donc par une phrase qui lui dit à qui s'adresser : « Pour ne plus recevoir ces messages, s'adresser à Claire Martin, claire@radio.example. »
Tous les destinataires voient ce contact : choisir une adresse que quelqu'un lit.

Pour désinscrire une personne, retirer son adresse du champ **Destinataires**, puis **Enregistrer** : elle ne reçoit pas l'e-mail suivant.

## Quand il part

Un e-mail part quand le contenu de la publication change, jamais au démarrage de la diffusion ([Envoyer un message](../../push/doc/push.md#envoyer-un-message)).
⚠ Une publication qui utilise `title(0)` enverrait un e-mail à chaque morceau : s'en tenir à l'émission, `event(0)`, ou à la grille.

Un destinataire que le serveur refuse n'arrête pas les autres : l'essai le nomme, avec la raison.
