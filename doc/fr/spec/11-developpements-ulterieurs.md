# 11. Développements ultérieurs

| Sujet | Contenu | Raison du report |
| --- | --- | --- |
| Anomalie multi-banques | Signaler comme anomalie non bloquante un sonore présent dans plusieurs banques. | Non bloquant. |
| Traitement du son au départ antenne | Après le mélange : normalisation, compression, limitation ([#647](https://github.com/dascritch/machincast/issues/647)). Le niveau de chaque fichier est déjà normalisé par le plugin `loudness_normalization` ([#43](https://github.com/dascritch/machincast/issues/43)). | Un compresseur de dynamique matériel est déjà branché avant les départs antenne. |
| Déclarations SACEM | ISRC, label, compositeur sur les sonores. | En attente de l'équipe juridique : la radio relève d'une catégorie spécifique avec un accord propre avec la SACEM. |
| Quotas | Propriétés « francophone » et « nouveauté », attribuables au niveau du sonore ou de la banque. La « nouveauté » aura une durée maximale par sonore, comptée à partir de son indexation. | La radio a des accords spécifiques sur les quotas. |
| Séquences imbriquées | Une séquence qui en contient une autre, avec un refus des appels cycliques. | Écarté avec les séquences ([#99](https://github.com/dascritch/machincast/issues/99)) : une séquence ne contient que des sonores et des banques. |
