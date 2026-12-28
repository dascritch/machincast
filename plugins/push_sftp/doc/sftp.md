# Déposer les documents sur un serveur, par SFTP

Le plugin « SFTP pour Push » ajoute un mode d'envoi à [Push](../../push/doc/push.md), **SFTP**.
Il dépose chaque document, sous son nom, dans un répertoire du serveur d'un partenaire.
Les destinations, les publications et leurs templates se règlent dans la fenêtre de Push.

L'administrateur du poste l'active dans les **Paramètres du service…**, onglet « Plugins » ; le cocher coche aussi « Push ».

## Régler la destination

Demander au partenaire l'adresse du serveur, son port, l'identifiant du compte, le répertoire où déposer, et l'empreinte du serveur.

1. Créer la destination, puis choisir **Mode d'envoi** : **SFTP**.
2. **Adresse** : `sftp://sftp.partenaire.example/antenne`, serveur puis répertoire. Un autre port que 22 s'écrit après le serveur, `sftp://sftp.partenaire.example:2222/antenne`.
	Un répertoire à l'intérieur de celui du compte s'écrit avec `~` : `sftp://sftp.partenaire.example/~/antenne`.
3. **Identifiant**, et **Mot de passe**, ou une [clé SSH](#avec-une-clé-ssh).
4. **Tester la destination**. La première fois, rien n'est envoyé : l'essai donne l'empreinte que montre le serveur, « SHA256:… ».
5. Comparer cette empreinte avec celle du partenaire, puis la coller dans **Empreinte du serveur**.
6. **Tester la destination** encore : « Envoyé : déposé dans /antenne, sur sftp.partenaire.example ». Puis **Enregistrer**.

L'empreinte prouve que c'est bien le serveur du partenaire, et non un autre qui aurait pris sa place : sans elle, MachinCast n'envoie rien, pas même le mot de passe.
Si l'essai dit un jour « montre une autre empreinte », demander au partenaire s'il a changé de serveur avant de la remplacer.

## Avec une clé SSH

Une clé évite de s'échanger un mot de passe.

1. **Générer une clé SSH** : la clé publique s'affiche.
2. **Enregistrer** la destination.
3. **Copier la clé publique**, et l'envoyer au partenaire, qui l'ajoute au compte.

La clé publique n'est pas un secret.
La clé privée est enregistrée chiffrée, et ne se montre jamais ; générer une nouvelle clé rend l'ancienne inutile.

## Ce que voit le partenaire

Chaque fichier est écrit à côté, puis remplace le précédent d'un coup : qui le lit a l'ancien ou le nouveau, jamais un morceau.
Le répertoire doit exister : MachinCast ne le crée pas.
Un fichier sonore (`.mp3`, `.wav`…) n'est jamais écrit : Push refuse d'enregistrer la publication.
