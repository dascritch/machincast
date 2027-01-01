# Écrire dans un canal Slack

Le plugin « Slack pour Push » ajoute un mode d'envoi à [Push](../../push/doc/push.md), **Slack**.
Il écrit dans un canal de l'équipe : un incident de diffusion, l'émission qui commence, ou un changement de la grille.
Les destinations, les publications et leurs templates se règlent dans la fenêtre de Push.

L'administrateur du poste l'active dans les **Paramètres du service…**, onglet « Plugins » ; le cocher coche aussi « Push ».

## Créer le webhook

Un webhook est une adresse par laquelle un programme écrit dans un canal, et dans celui-là seulement.
Une personne qui peut ajouter une application à l'espace Slack de la radio le crée :

1. Ouvrir <https://api.slack.com/apps>, et créer une application : **Create New App**, lui donner un nom, `MachinCast` par exemple, et choisir l'espace de la radio.
2. Dans ses réglages, **Incoming Webhooks**, puis activer **Activate Incoming Webhooks**.
3. **Add New Webhook to Workspace**, choisir le canal, puis **Authorize**. Pour un canal privé, il faut déjà en être membre.
4. Copier l'adresse, sous **Webhook URLs for Your Workspace** : `https://hooks.slack.com/services/…`.

⚠ Cette adresse est un secret : qui l'a écrit dans le canal à la place de la radio.
Ne pas la mettre dans un e-mail, ni dans une page publique.

Pour écrire dans deux canaux, créer deux webhooks, et une destination pour chacun.

## Régler la destination

![La destination, dans la fenêtre de Push](../illustrations/screen-destination.png)

1. Créer la destination, puis choisir **Mode d'envoi** : **Slack**.
2. **Adresse du webhook** : celle que Slack a donnée. Elle est enregistrée chiffrée, et masquée.
3. **Tester la destination** : « Essai de MachinCast : ses messages arriveront dans ce canal. » y arrive vraiment. Puis **Enregistrer**.

Le nom et l'image qui signent les messages sont ceux de l'application, dans Slack.

Pour être prévenu d'un incident, suivre [Être prévenu d'un incident](../../push/doc/push.md#être-prévenu-dun-incident), avec cette destination.
Le message n'a pas d'objet : n'ajouter que le document **Incidents, le texte du message**.

## Ce qui part

Les documents en `.txt` font le texte, tel qu'il est écrit : ni gras, ni italique, ni mention d'une personne ou du canal.
Une image ou une pièce jointe ne part pas : la publication ne s'enregistre pas, et dit quel document est en cause.
Un message part quand le contenu change, jamais au démarrage de la diffusion ([Envoyer un message](../../push/doc/push.md#envoyer-un-message)).

## Si rien n'arrive

**Tester la destination** dit pourquoi :

| Ce que dit l'essai | Que faire |
| --- | --- |
| ce webhook n'existe plus | Il a été supprimé, ou Slack l'a retiré parce que l'adresse était publique : en créer un autre, et changer l'**Adresse du webhook**. |
| le canal est archivé | Le rouvrir dans Slack, ou créer un webhook vers un autre canal. |
| un administrateur de Slack l'interdit | Demander à cette personne d'autoriser l'application. |
| cette adresse ne répond pas comme un webhook | C'est l'adresse d'une page, et non celle du webhook : la recopier de Slack. |

## Une autre messagerie que Slack

Le mode d'envoi ne demande à l'adresse que de recevoir `{"text": "…"}` et de répondre `ok`, comme Slack.
Mattermost, par exemple, annonce [des webhooks entrants compatibles](https://developers.mattermost.com/integrate/webhooks/incoming/) : donner son adresse à la place de celle de Slack.
Il met le texte en forme : un nom de fichier peut y perdre ses `_`.
