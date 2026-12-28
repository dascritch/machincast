# Déposer les documents sur un partage Windows

Le plugin « Partage Windows pour Push » ajoute un mode d'envoi à [Push](../../push/doc/push.md), **Partage Windows ou Samba**.
Il dépose chaque document, sous son nom, sur le partage d'un ordinateur Windows, d'un NAS ou d'un serveur Samba.
Les destinations, les publications et leurs templates se règlent dans la fenêtre de Push.

L'administrateur du poste l'active dans les **Paramètres du service…**, onglet « Plugins » ; le cocher coche aussi « Push ».

## Régler la destination

1. Créer la destination, puis choisir **Mode d'envoi** : **Partage Windows ou Samba**.
2. **Adresse** : `smb://serveur/partage/répertoire`. L'écriture de Windows convient aussi : `\\serveur\partage\répertoire`.
3. **Identifiant** et **Mot de passe** d'un compte qui a le droit d'écrire sur ce partage. **Domaine** reste vide, sauf dans un réseau d'entreprise à domaine Windows.
4. **Tester la destination**, puis **Enregistrer**.

Rien n'est à monter sur le poste : MachinCast se connecte lui-même, le temps d'un dépôt.
Un partage déjà monté par l'administrateur se règle plutôt avec [Répertoire pour Push](../../push_filesystem/doc/repertoire.md).

## Quand ça ne marche pas

| L'essai dit | Que faire |
| --- | --- |
| « le serveur refuse le compte » | Vérifier l'identifiant et le mot de passe ; dans une entreprise, le domaine. |
| « partage ou répertoire introuvable » | Vérifier l'adresse. Le répertoire doit exister : MachinCast ne le crée pas. |
| « le compte ne peut pas écrire » | Demander à qui gère le partage de donner le droit d'écrire à ce compte. |
| « Failed to connect » | Le serveur est éteint, ou un pare-feu ferme le port 445. |

Un très vieux NAS, qui ne connaît que la première version du protocole, « SMB 1 », n'est pas compris : elle n'est plus sûre.

## Ce que voit qui lit le partage

Chaque fichier est écrit à côté, puis remplace le précédent d'un coup : qui le lit a l'ancien ou le nouveau, jamais un morceau.
Un fichier sonore (`.mp3`, `.wav`…) n'est jamais écrit : Push refuse d'enregistrer la publication.
