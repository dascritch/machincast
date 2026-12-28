# Déposer les documents sur un site, par un implant PHP

Le plugin « Implant PHP pour Push » ajoute un mode d'envoi à [Push](../../push/doc/push.md), **Implant PHP**.
Les destinations, les publications et leurs templates se règlent dans la fenêtre de Push.

L'administrateur du poste l'active dans les **Paramètres du service…**, onglet « Plugins » ; le cocher coche aussi « Push ».

## Poser l'implant

Sans adresse d'envoi chez le partenaire, MachinCast dépose lui-même les fichiers sur un site web, par un petit script PHP à y placer, l'implant : le partenaire, ou un appareil, n'a plus qu'à lire les fichiers, par exemple `https://radio.example/direct/onair.xml`.

1. Créer la destination, puis choisir **Mode d'envoi** : **Implant PHP**.
2. **Générer l'implant PHP…**, puis choisir où l'écrire sur le poste : le script `implant_machincast_XXXX.php` y est écrit, et la destination enregistrée avec sa clé ; une fenêtre dit où il est écrit, ou pourquoi il ne l'est pas (aucune destination choisie, pas de clé des secrets, répertoire où l'on ne peut pas écrire).
3. Copier ce script sur le serveur web, dans le répertoire où les fichiers doivent aller : il n'écrit que là, et seulement des fichiers de 4 à 16 lettres, chiffres ou `_`, avec l'extension `xml`, `json`, `html`, `svg`, `csv`, `jpg` ou `ics`. Il demande PHP 7.2 au moins, avec sodium, présent par défaut.
4. **Adresse** : celle du script sur le serveur, nom du script compris, `https://radio.example/direct/implant_machincast_XXXX.php` ; **Copier le nom du script** le met dans le presse-papiers, à coller à la fin de l'adresse. Puis **Enregistrer**, et **Tester la destination**.
	Une réponse « HTTP 404 » vient le plus souvent d'une adresse qui s'arrête au répertoire, `https://radio.example/direct/` : la fenêtre le dit, avec le nom du script à y ajouter.

Tous les documents d'une publication partent dans un seul envoi à l'implant.
Le script ne reconnaît que sa destination : MachinCast signe chaque envoi d'une clé que lui seul garde, chiffrée en base, et y joint un jeton de 8 caractères ; le script refuse tout le reste, une autre méthode que POST, un autre jeton, une signature fausse ou de plus de 5 minutes, un nom de fichier non permis.
Générer de nouveau l'implant change la clé et le jeton : l'ancien script n'accepte plus rien, et le nouveau le remplace sur le serveur.
L'ancien script peut être retiré du serveur dès que la destination est enregistrée : plus rien ne l'appelle.

Push refuse d'enregistrer une publication dont un document a un nom de fichier que l'implant refuserait.

## Garder l'implant à jour

L'implant porte un numéro de version, qui change quand son script change : une faille corrigée, une autre façon de signer les envois.
Après une mise à jour de MachinCast, une destination dont l'implant est plus ancien que celui du plugin le signale :

- le menu **Plugins** le dit à côté de l'entrée de Push, avec l'icône d'avertissement : « Push… — implant PHP à regénérer : site web » ;
- dans l'onglet **Destinations**, la note de l'implant dit sa version, celle du plugin, et ce qu'apportent les versions venues depuis ; le bouton devient **Regénérer l'implant PHP…**.

Regénérer l'implant, puis remplacer l'ancien script par le nouveau sur le serveur, en corrigeant l'**Adresse** avec le nouveau nom du script ; **Tester la destination** confirme : « Envoyé : HTTP 200, implant PHP version 2 ».
Si le serveur a gardé l'ancien script, le test le dit : « L'implant PHP posé sur le serveur est de la version 1, et le plugin en est à la version 2 : regénérez-le, puis remplacez-le sur le serveur web. »
L'implant ne donne sa version qu'à un envoi de MachinCast qu'il a reconnu ; un implant d'avant cette version ne la donne pas, et compte comme la version 1.
