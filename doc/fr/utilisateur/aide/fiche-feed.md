# Aide sur la fiche d'un feed

![La fiche d'un feed, ses éléments numérotés comme ci-dessous](../../captures/aide/fiche-feed.png)

Un feed est une adresse de flux réutilisable, que plusieurs streams peuvent suivre.
Les numéros renvoient à l'image ; **Aide → Aide contextuelle**, ou <kbd>F1</kbd>, donne chacune de ces aides en infobulle, sur l'élément lui-même.

1. **Nom** (`name`) : obligatoire.
2. **Adresse** (`url`) : obligatoire ; une nouvelle adresse vaut aussitôt pour tous les streams qui suivent le feed.
3. **Mémoire tampon** (`buffer`) : de 2 à 10 secondes ; courte, le stream démarre vite, longue, il tient mieux un réseau irrégulier.
4. **Authentification** (`authentication_group`) : aucune, un compte et son mot de passe, ou un en-tête HTTP à jeton ; le secret est chiffré en base, le champ vide le garde, et l'œil le révèle, avec le mot de passe de la session si le service est installé ([#804](https://github.com/dascritch/machincast/issues/804)).
5. **Adresses de secours** (`fallback_group`) : d'autres adresses du flux, essayées dans l'ordre quand celle du feed ne donne aucun son ; « + » et « − » en ajoutent et en retirent, les flèches changent l'ordre ([#805](https://github.com/dascritch/machincast/issues/805)).
6. **Pré-écoute…** (`preview`) : écoute le flux tel que réglé ici, même non enregistré, sur la sortie de pré-écoute, jamais à l'antenne ; la pré-écoute montre le remplissage de sa mémoire tampon, et dit pourquoi une connexion échoue ([#803](https://github.com/dascritch/machincast/issues/803)).
7. **Streams qui le suivent** (`streams`) : un double-clic ouvre leur fiche.
8. **❌ Supprimer…** (`delete`) : un feed qu'un stream suit ne se supprime pas ; la fiche nomme ces streams.
9. **Annuler** (`cancel`) : revient à ce qui est en base ; <kbd>Ctrl</kbd>+<kbd>Échap</kbd> annule et ferme l'onglet.
10. **Enregistrer** (`save`) : enregistre la fiche en base, <kbd>Ctrl</kbd>+<kbd>S</kbd> ; <kbd>Ctrl</kbd>+<kbd>Entrée</kbd> enregistre et ferme l'onglet. Un liseré vert le signale tant que la fiche a des modifications à enregistrer.

Le feed d'une **entrée audio** des Paramètres du service ([#623](https://github.com/dascritch/machincast/issues/623)) montre l'entrée à la place de l'adresse, sans mémoire tampon : son nom se change dans **Fichier → Paramètres du service…**, page **Audio**. Une entrée retirée de ces paramètres garde son feed, et la fiche le signale en haut.

Pour aller plus loin : [Feeds](../sonores.md#feeds) et [Streams](../antenne.md#streams).
