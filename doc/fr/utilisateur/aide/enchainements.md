# Aide sur les enchaînements

![Les enchaînements, leurs éléments numérotés comme ci-dessous](../../captures/aide/enchainements.png)

Cet onglet montre et fait entendre comment un sonore en suit un autre à l'antenne, sans rien jouer à l'antenne.
Un réglage changé s'y essaie ; il ne vaut à l'antenne qu'une fois enregistré.
Il se montre avec le plugin **Ajustements du mixage**, dont la fenêtre l'ouvre aussi.
Les numéros renvoient à l'image ; **Aide → Aide contextuelle**, ou <kbd>F1</kbd>, donne chacune de ces aides en infobulle, sur l'élément lui-même.

1. **Sonore sortant**<!-- outgoing --> : celui qui finit. Sa piste montre les secondes de l'enchaînement, avec son fondu, ses silences détectés et ses curseurs ; un clic dessus écoute à partir de là. Le crochet rouge est la fin de la lecture, le curseur bleu le début du fondu. Un curseur se glisse : posé, il change le réglage, et l'enchaînement se replace. Ce qui ne se joue pas est voilé, et porte à droite le temps avant la fin.
2. **Sonore entrant**<!-- incoming --> : celui qui commence, sur le même temps, à l'instant exact où l'antenne le ferait démarrer. Le crochet rouge est le début de la lecture, le curseur bleu la fin du fondu. À gauche, le temps avant son démarrage.
3. **Choisir un sonore…**<!-- choose --> : prend un fichier dans la liste des sonores, avec sa recherche. Un stream ne s'essaie pas : il n'a ni début ni fin.
4. **Fiche du sonore**<!-- card --> : l'ouvre dans un autre onglet.
5. **Réglages**<!-- settings --> : les fondus à essayer, ceux du sonore, ceux de chacune des banques qui le contiennent, ou ceux par défaut. Avec ceux par défaut, la piste montre aussi, à côté du son joué, deux seuils des paramètres du service à la hauteur de la forme d'onde : le **seuil de silence**, en rouge, sous lequel le début et la fin d'un fichier sont un silence, et le **seuil de crête**, en bleu, au-dessus duquel un fondu ne recouvre pas le son.
6. **Bilan**<!-- message --> : la durée pendant laquelle les deux sonores se superposent, ou pourquoi ils se jouent bout à bout ; et si un fondu est raccourci, ce qui lui rendrait sa durée.
7. **Écouter l'enchaînement**<!-- listen --> : le joue sur la sortie de pré-écoute, jamais sur l'antenne, et arrête la fenêtre de pré-écoute. La tête de lecture avance sur les deux pistes. Cette sortie se change dans la fenêtre de pré-écoute.
8. **Avant, après**<!-- before --> : de 2 à 5 secondes à écouter avant le premier fondu, et après le dernier.
9. **Permuter les deux sonores**<!-- swap --> : le sortant devient l'entrant, chacun avec ses réglages.
10. **Mixette**<!-- mixer --> : ce que l'antenne fera, sans rien à y régler. Chaque fader donne le volume d'un sonore, le cross-fader lequel des deux domine, et les VU-mètres le niveau du sortant, du mélange et de l'entrant.
11. **Réglages de chaque sonore**<!-- fields --> : ceux du tableau **Paramètres fins de lecture** de la pré-écoute, pour la fin du sortant et le début de l'entrant. **Auto** coché, la durée du fondu est celle de la banque ou des paramètres du service ; la changer le décoche. Changer **Lecture** coche **Toujours jouer sans les silences**. Seuls se montrent les réglages qui valent pour ce qui est choisi : la lecture, le point et la position, propres à chaque sonore, avec **Réglages du sonore**, comme les curseurs des pistes, qui ne se glissent qu'alors ; le fade et sa durée pour une banque ; et **Recul du fade**, commun à tous les sonores, avec **Réglages par défaut**.
12. **Enregistrer pour le sonore, pour la banque, ou par défaut**<!-- save --> : garde les réglages montrés, pour ce qui est choisi au-dessus. Il est grisé quand rien n'a changé.
13. **Revenir aux réglages enregistrés**<!-- revert --> : oublie les changements.

Une banque ne garde que la durée du crossfade, et pour tous ses sonores : une question le confirme d'abord.
Si elle imposait son crossfade, elle l'impose encore ; sinon, il vaut pour les sonores qui n'en ont pas, et les autres gardent le leur.
**Enregistrer par défaut** garde la durée du crossfade et le recul des fondus. La durée vaut pour tous les sonores qui n'en règlent pas eux-mêmes, sauf si leur banque leur en donne un. La question dit combien ils sont.
La diffusion les prend dès le sonore suivant, sans redémarrer, et aucun mot de passe n'est demandé.
Un changement qui n'est pas enregistré est oublié dès qu'on choisit un autre sonore ou d'autres réglages, qu'on permute les deux sonores ou qu'on ferme l'onglet.

La place des deux sonores ne se règle pas ici : elle vient de leurs fondus, comme à l'antenne.
Un sonore joué sans ses silences fait par défaut ses fondus dans ces silences : le fade-in se termine au début détecté, le fade-out commence à la fin détectée.
Un fondu n'y dure donc pas plus que le silence, et un sonore qui n'en a pas perd le sien.
**Recul du fade** le garde entier pour tous les sonores : il recule alors dans le son, `toujours`, ou `sauf édition manuelle` de la lecture, du point ou de la position du fondu.
Pour un seul sonore, choisissez la position « commence » pour un fade-in, « se termine » pour un fade-out, ou glissez le crochet rouge : le fondu se place alors dans la lecture.

Pour aller plus loin : [Enchaînements](../antenne.md#enchaînements).
