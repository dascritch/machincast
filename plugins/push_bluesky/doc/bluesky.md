# Publier sur Bluesky

Le plugin « Bluesky pour Push » ajoute un mode d'envoi à [Push](../../push/doc/push.md), **Bluesky**.
Il publie un message sur le compte de la radio, par exemple à chaque émission qui commence.
Les destinations, les publications et leurs templates se règlent dans la fenêtre de Push.

L'administrateur du poste l'active dans les **Paramètres du service…**, onglet « Plugins » ; le cocher coche aussi « Push ».

## Régler la destination

1. Dans Bluesky, connecté au compte de la radio : **Paramètres**, **Confidentialité et sécurité**, **Mots de passe d'application**, puis en créer un. Il se retire là-bas à tout moment, sans changer celui du compte.
2. Créer la destination, puis choisir **Mode d'envoi** : **Bluesky**.
3. **Compte** : son nom, `radio.bsky.social`. **Adresse** reste vide, sauf pour un compte hébergé ailleurs que chez Bluesky.
4. **Mot de passe d'application** : celui de l'étape 1, jamais celui du compte.
5. **Au plus un message par** : 30 minutes par défaut. Un changement qui vient plus tôt n'est pas publié ; 0 publie tout.
6. **Tester la destination** : l'essai vérifie le compte, et **ne publie rien**. Puis **Enregistrer**.

## Écrire le message

Dans la publication, **➕ Ajouter un document…**, **Émission à l'antenne, en message**, puis adapter le texte, par exemple :

```text
{% if event(0).name != "Nuit" %}📻 En ce moment : {{ event(0).name }}
https://radio.example/direct #radio{% endif %}
```

- Les adresses et les mots-dièse sont cliquables.
- 300 caractères au plus : un message plus long est coupé après un mot, avec « … ».
- Jusqu'à 4 images, `.jpg`, `.png` ou `.webp`, de 2 Mo au plus chacune. Pour les personnes qui ne les voient pas, un document du même nom, `affiche.txt` pour `affiche.jpg`, en donne la description.
- Un template qui ne rend rien ne publie rien : ici, « Nuit » n'est pas annoncée.

## Quand il part

Un message part quand le texte change, jamais au démarrage de la diffusion ([Envoyer un message](../../push/doc/push.md#envoyer-un-message)).
⚠ Le bouton **Refaire l'envoi** de la publication, lui, publie vraiment ; **Tester l'envoi** ne publie rien.
