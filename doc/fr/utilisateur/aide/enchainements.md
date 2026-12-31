# Aide sur les enchaînements

![Les enchaînements, leurs éléments numérotés comme ci-dessous](../../captures/aide/enchainements.png)

Cet onglet montre et fait entendre comment un sonore en suit un autre à l'antenne, sans rien jouer à l'antenne.
Un réglage changé s'y essaie ; il ne vaut à l'antenne qu'une fois enregistré.
Il se montre avec le plugin **Ajustements du mixage**, dont la fenêtre l'ouvre aussi.
Les numéros renvoient à l'image ; **Aide → Aide contextuelle**, ou <kbd>F1</kbd>, donne chacune de ces aides en infobulle, sur l'élément lui-même.

1. **Sonore sortant**<!-- outgoing --> : celui qui finit. Sa piste montre les secondes de l'enchaînement, avec son fondu, ses silences détectés et ses curseurs ; un clic dessus écoute à partir de là. Un curseur se glisse : posé, il change le réglage, et l'enchaînement se replace.
2. **Sonore entrant**<!-- incoming --> : celui qui commence, sur le même temps, à l'instant exact où l'antenne le ferait démarrer.
3. **Choisir un sonore…**<!-- choose --> : prend un fichier dans la liste des sonores, avec sa recherche. Un stream ne s'essaie pas : il n'a ni début ni fin.
4. **400 Hz, 1 kHz**<!-- tone --> : un son de référence, à la place du sonore, pour n'entendre que l'autre et ses fondus.
5. **Réglages**<!-- settings --> : les fondus à essayer, ceux du sonore, ceux de chacune des banques qui le contiennent, ou ceux par défaut.
6. **Bilan**<!-- message --> : la durée pendant laquelle les deux sonores se superposent, ou pourquoi ils se jouent bout à bout.
7. **Écouter l'enchaînement**<!-- listen --> : le joue sur la sortie de pré-écoute, jamais sur l'antenne, et arrête la fenêtre de pré-écoute. La tête de lecture avance sur les deux pistes. Cette sortie se change dans la fenêtre de pré-écoute.
8. **Avant, après**<!-- before --> : de 2 à 5 secondes à écouter avant le premier fondu, et après le dernier.
9. **Permuter les deux sonores**<!-- swap --> : le sortant devient l'entrant, chacun avec ses réglages.
10. **Mixette**<!-- mixer --> : ce que l'antenne fera, sans rien à y régler. Chaque fader donne le volume d'un sonore, le cross-fader lequel des deux domine, et les VU-mètres le niveau du sortant, du mélange et de l'entrant.
11. **Réglages de chaque sonore**<!-- fields --> : ceux du tableau **Paramètres fins de lecture** de la pré-écoute, pour la fin du sortant et le début de l'entrant. **Auto** décoché, la durée, le point et la position du fondu se règlent.
12. **Enregistrer pour…**<!-- save --> : garde les réglages montrés, pour ce sonore, pour une de ses banques, ou par défaut.
13. **Revenir aux réglages enregistrés**<!-- revert --> : oublie les changements.

Une banque ne garde que la durée du crossfade, et pour tous ses sonores : une question le confirme d'abord.
Si elle imposait son crossfade, elle l'impose encore ; sinon, il vaut pour les sonores qui n'en ont pas, et les autres gardent le leur.
**Par défaut** ne garde aussi que la durée du crossfade : elle vaut pour tous les sonores qui n'en règlent pas eux-mêmes, sauf si leur banque leur en donne un. La question dit combien ils sont.
La diffusion la prend dès le sonore suivant, sans redémarrer, et aucun mot de passe n'est demandé.
Un changement qui n'est pas enregistré est oublié dès qu'on choisit un autre sonore ou d'autres réglages, qu'on permute les deux sonores ou qu'on ferme l'onglet.

La place des deux sonores ne se règle pas ici : elle vient de leurs fondus, comme à l'antenne.
Un fondu qui tombe hors de son fichier ne s'entend pas : un sonore joué sans ses silences, mais qui n'en a pas au début, perd ainsi son crossfade de début, parce qu'il se termine au début détecté.

Pour aller plus loin : [Enchaînements](../antenne.md#enchaînements).
