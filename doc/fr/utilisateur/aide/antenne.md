# Aide sur l'onglet Antenne

![L'onglet Antenne, ses éléments numérotés comme ci-dessous](../../captures/aide/antenne.png)

L'onglet Antenne montre ce qui passe et ce qui va passer, en direct.
Les numéros renvoient à l'image ; **Aide → Aide contextuelle**, ou <kbd>F1</kbd>, donne chacune de ces aides en infobulle, sur l'élément lui-même.

1. **Heure**<!-- hour --> : l'heure du poste, à la seconde, en chiffres d'afficheur ; son infobulle donne la date.
2. **Texte public**<!-- public_text --> : le texte du sonore en cours, tel que l'affiche la page publique de la radio ; `—` sans texte, par exemple pour un sonore masqué.
3. **État de la diffusion**<!-- playback_state --> : `En diffusion`, `Blanc à l'antenne` ou `À l'arrêt` ; son liseré est rouge quand le service de diffusion est installé, vert sur un poste d'essai.
4. **Moniteur de l'antenne**<!-- monitor --> : le casque, dans le cartouche de l'état de la diffusion, seulement quand elle tourne ; écoute ce qui sort à l'antenne, dans la fenêtre du moniteur ; pendant l'écoute, il devient **Arrêter le moniteur de l'antenne**.
5. **Événement à l'antenne**<!-- on_air_event --> : son nom et ses heures, ou « permanent » pour un fil musical.
6. **Sonore en cours**<!-- ongoing_frame --> : 🟥 quand il joue, ⛶ sinon ; l'artiste, le titre, l'événement, la séquence et la banque d'où il vient, son horaire et sa frise, ou pour un stream le cartouche du temps qui reste ; le clic droit propose de revenir à son début, de recommencer la séquence ou l'événement, et de copier son emplacement.
7. **Fiche du sonore en cours**<!-- open_ongoing_sound --> : ouvre sa fiche ; les boutons voisins ouvrent celles de son événement, de sa séquence et de sa banque.
8. **VU-mètre**<!-- vu_meter --> : sous le témoin de la fenêtre, ⛶, 🟩 ou 🟥, le niveau réel de l'antenne, canal par canal, avec ses voyants **Saturation** et **Blanc** ; un double-clic ouvre le moniteur de l'antenne. Dessous, avec le plugin **Ajustements du mixage**, **⌤ crossfade** essaie l'enchaînement du sonore en cours et du prochain dans l'onglet [Enchaînements](enchainements.md), avec les réglages de la banque d'où chacun vient, ou les siens.
9. **Prochain sonore**<!-- next_frame --> : celui qui passera ensuite, même tiré au hasard, 🟥 s'il a commencé en fondu, et **Sain** s'il est prêt ; ses dernières secondes, un cartouche en fait le décompte ; un double-clic sur sa frise ouvre sa pré-écoute ; le clic droit propose aussi sa pré-écoute, d'y sauter aussitôt, ou d'avancer l'événement suivant.
10. **Pré-écoute du prochain sonore**<!-- preview_next --> : l'écoute au casque, sans toucher à l'antenne.
11. **Sonores**<!-- sounds_frame --> : un seul tableau, dans l'ordre du temps, le plus vieux en bas : les 5 prochains sonores, le plus lointain en haut, ceux à l'antenne, **Début**, **Fin**, **Durée** et **Incident** en blanc sur rouge, puis les 10 derniers passés ; la colonne **Nom public diffusé** dit ce que les auditeurs lisent ; double-clic vers les fiches, clic droit pour la pré-écoute, l'emplacement et, avec le plugin **Ajustements du mixage**, **⌤ crossfade**, où le sonore de la ligne suit celui de la ligne d'en dessous ; un clic sur le titre replie l'encart.

Une radio sans séquence, ou avec moins de deux événements ou de deux banques, n'a rien à y distinguer : les colonnes, les lignes du sonore en cours et du prochain, et les entrées des menus **Diffusion** et du clic droit qui s'y rapportent sont masquées, dans ce tableau comme dans ceux de l'onglet Airplay, des Incidents et de la Simulation.
Elles reviennent dès qu'il existe une séquence, deux événements ou deux banques.

Pour le stream d'une entrée audio, en cours ou prochain, **Entrée** montre le VU-mètre de l'entrée, à la place de la mémoire tampon ; une entrée introuvable le dit.

Pour aller plus loin : [Antenne](../prise-en-main.md#antenne), [Piloter la diffusion](../antenne.md#piloter-la-diffusion) et [Interrompre l'antenne](../antenne.md#interrompre-lantenne).
