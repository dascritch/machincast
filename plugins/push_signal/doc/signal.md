# Envoyer un message Signal

Le plugin « Signal pour Push » ajoute un mode d'envoi à [Push](../../push/doc/push.md), **Signal**.
Il envoie un message à des personnes, ou à un groupe : l'émission qui commence, ou un changement de la grille.
Les destinations, les publications et leurs templates se règlent dans la fenêtre de Push.

L'administrateur du poste l'active dans les **Paramètres du service…**, onglet « Plugins » ; le cocher coche aussi « Push ».

## Installer la passerelle

Signal n'offre pas de porte aux programmes.
Les messages passent donc par une passerelle, `signal-cli-rest-api`, un logiciel libre qui n'est pas de Signal, et que l'administrateur installe sur le poste ou à côté :

```bash
sudo apt install docker.io
sudo docker run --detach --name signal --restart always --publish 127.0.0.1:8080:8080 \
	--volume /srv/signal:/home/.local/share/signal-cli --env MODE=native bbernhard/signal-cli-rest-api
```

Il lui faut un numéro qui n'est pas celui d'un téléphone de l'équipe, ou d'être un appareil de plus d'un compte qui existe.
Pour un appareil de plus : ouvrir `http://127.0.0.1:8080/v1/qrcodelink?device_name=machincast` sur le poste, puis, sur le téléphone du compte, Signal, **Paramètres**, **Appareils associés**, et scanner le code.

⚠ La passerelle ne demande aucun mot de passe : qui la joint écrit à la place de la radio.
`127.0.0.1` la réserve au poste ; ne jamais l'ouvrir au réseau.

## Régler la destination

1. Créer la destination, puis choisir **Mode d'envoi** : **Signal**.
2. **Adresse** : celle de la passerelle, `http://127.0.0.1:8080` si le champ est vide.
3. **Numéro qui envoie** : celui de la passerelle, avec son pays, `+33639981234`.
4. **Destinataires** : des numéros, ou des groupes, séparés de virgules. Un groupe s'écrit `group.…`, tel que le donne `http://127.0.0.1:8080/v1/groups/+33639981234`.
5. **Contact pour se désinscrire** : une personne de la radio, avec son adresse ou son numéro. Rien ne part sans lui ([Désinscrire une personne](#désinscrire-une-personne)).
6. **Tester la destination** : l'essai part vraiment, à tous les destinataires. Puis **Enregistrer**.

## Désinscrire une personne

Le RGPD permet à une personne de s'opposer à ces envois.
Son premier message finit donc par une phrase qui lui dit à qui s'adresser : « Pour ne plus recevoir ces messages, s'adresser à Claire Martin, claire@radio.example. »
Elle revient ensuite une fois par mois, et au premier message qui suit un changement de contact ou un redémarrage de la diffusion.
Tous les destinataires voient ce contact : choisir une adresse, ou un numéro, que quelqu'un suit.

Pour désinscrire une personne, retirer son numéro du champ **Destinataires**, puis **Enregistrer** : elle ne reçoit pas le message suivant.
Dans un groupe, c'est à la personne qui l'administre, dans Signal, de l'en retirer.

## Ce qui part

Les documents en `.txt` font le texte, les autres, images et calendriers compris, des pièces jointes.
Un message part quand le contenu change, jamais au démarrage de la diffusion ([Envoyer un message](../../push/doc/push.md#envoyer-un-message)).

Un destinataire qui n'est pas sur Signal n'arrête pas les autres : l'essai le nomme, avec la raison.
