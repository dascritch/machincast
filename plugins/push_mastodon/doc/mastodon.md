# Publier sur Mastodon

Le plugin « Mastodon pour Push » ajoute un mode d'envoi à [Push](../../push/doc/push.md), **Mastodon**.
Il publie un message sur le compte de la radio, par exemple à chaque émission qui commence.
Les destinations, les publications et leurs templates se règlent dans la fenêtre de Push.

L'administrateur du poste l'active dans les **Paramètres du service…**, onglet « Plugins » ; le cocher coche aussi « Push ».

## Régler la destination

1. Sur le serveur du compte, connecté : **Préférences**, **Développement**, **Nouvelle application**. La nommer « MachinCast », ne garder que les droits `write:statuses`, `write:media` et `read:accounts`, enregistrer, puis ouvrir l'application et copier son **jeton d'accès**.
2. Créer la destination, puis choisir **Mode d'envoi** : **Mastodon**.
3. **Adresse** : celle du serveur du compte, `https://mastodon.example`.
4. **Jeton d'accès** : celui de l'étape 1.
5. **Visibilité** : **Publique** ; **Publique discrète**, visible sur le compte et chez ses abonnés, sans aller dans les fils publics ; ou **Abonnés seulement**.
6. **Au plus un message par** : 30 minutes par défaut. Un changement qui vient plus tôt n'est pas publié ; 0 publie tout.
7. **Tester la destination** : l'essai vérifie le compte, et **ne publie rien**. Puis **Enregistrer**.

Beaucoup de serveurs ont des règles pour les comptes qui publient tout seuls : les lire, cocher **Ceci est un compte automatisé** dans le profil s'il ne fait que ça, et préférer alors **Publique discrète**.

## Écrire le message

Dans la publication, **➕ Ajouter un document…**, **Émission à l'antenne, en message**, puis adapter le texte, par exemple :

```text
{% if event(0).name != "Nuit" %}📻 En ce moment : {{ event(0).name }}
https://radio.example/direct #radio{% endif %}
```

- La longueur est celle du serveur, 500 caractères le plus souvent : un message plus long est coupé après un mot, avec « … ».
- Jusqu'à 4 images, `.jpg`, `.png` ou `.webp`. Pour les personnes qui ne les voient pas, un document du même nom, `affiche.txt` pour `affiche.jpg`, en donne la description.
- Un template qui ne rend rien ne publie rien : ici, « Nuit » n'est pas annoncée.

## Quand il part

Un message part quand le texte change, jamais au démarrage de la diffusion ([Envoyer un message](../../push/doc/push.md#envoyer-un-message)).
⚠ Le bouton **Refaire l'envoi** de la publication, lui, publie vraiment ; **Tester l'envoi** ne publie rien.
