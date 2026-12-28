# Publier les documents dans un répertoire

Le plugin « Répertoire pour Push » ajoute un mode d'envoi à [Push](../../push/doc/push.md), **Répertoire du poste**.
Il écrit chaque document, sous son nom, dans un répertoire du poste : celui d'un serveur web installé là, ou un partage réseau.
Les destinations, les publications et leurs templates se règlent dans la fenêtre de Push.

L'administrateur du poste l'active dans les **Paramètres du service…**, onglet « Plugins » ; le cocher coche aussi « Push ».

## Essayer sans rien publier

Laisser **Répertoire** vide : les documents s'écrivent dans `/tmp/machincast-push-machincast/<destination>`, pour les regarder.
Rien ne part ailleurs.

## Publier

1. Créer la destination, puis choisir **Mode d'envoi** : **Répertoire du poste**.
2. **Choisir le répertoire…**, ou taper son chemin. Il doit exister : MachinCast ne le crée pas.
3. Pour un partage réseau, cocher **Seulement si un partage réseau y est monté**. Sans cela, un partage tombé laisserait les documents s'écrire sur le disque du poste, sans que personne ne les voie.
4. **Tester la destination**, puis **Enregistrer**.

C'est le service de diffusion qui écrit, sous le compte `machincast`, et non la personne devant l'écran.
S'il n'en a pas le droit, l'essai le dit : « le compte « machincast » ne peut pas y écrire ».
MachinCast ne change jamais les droits d'un répertoire : l'administrateur les donne, par exemple ainsi :

```bash
sudo setfacl --modify u:machincast:rwx /srv/www/antenne
sudo -u machincast test -w /srv/www/antenne && echo "le service peut y écrire"
```

## Un partage NFS

L'administrateur le monte, dans `/etc/fstab`, puis `sudo mount /mnt/partage` :

```text
serveur.radio:/export/antenne  /mnt/partage  nfs  soft,timeo=50,retrans=2,_netdev,nofail  0  0
```

`soft` compte : sans lui, un serveur éteint bloque l'envoi jusqu'à son retour, au lieu d'échouer.
Un partage Windows (`cifs`) se monte de même.

## Ce que MachinCast n'écrit pas

- Un fichier déjà là, qu'il n'a pas créé, n'est jamais remplacé : l'envoi échoue, et rien n'est écrit. Choisir un autre nom de document, ou retirer le fichier.
- Un fichier sonore (`.mp3`, `.wav`…) n'est jamais écrit : Push refuse d'enregistrer la publication.

Chaque fichier est remplacé d'un coup : qui le lit a l'ancien ou le nouveau, jamais un morceau.
