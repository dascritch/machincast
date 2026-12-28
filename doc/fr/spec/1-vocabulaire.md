# 1. Vocabulaire

| Terme | Sens |
| --- | --- |
| **Sonore** | Un fichier audio ou un stream. Unité de base de la diffusion. |
| **Banque** | Un ensemble ordonné de sonores, alimenté par un ou plusieurs répertoires indexés et/ou à la main. Quand une banque est jouée, un seul de ses sonores est tiré. |
| **Événement** | Une plage horaire, éventuellement récurrente, avec une priorité et une liste de lecture de banques, de sonores et/ou de séquences. |
| **Séquence** | Une suite ordonnée de sonores et/ou de banques, réutilisable dans un ou plusieurs événements, par exemple un passage publicitaire ([#99](https://github.com/dascritch/machincast/issues/99)). Elle se joue en entier, dans l'ordre, comme un seul sonore. |
| **Fil musical** | Priorité la plus basse. Le fil musical tourne quand aucun événement de priorité supérieure n'est actif. |
| **Airplay** | L'historique de ce qui a effectivement été diffusé. |
| **Playlist** | Uniquement la liste générée à la volée par le binaire lecture et exportée en .pls, .csv ou .html. **La playlist n'existe pas en base.** Dans les écrans et les menus, on parle de « banque », jamais de « playlist ». |
| **Feed** | Une URL de stream enregistrée pour être réutilisée par plusieurs sonores. Appelé « marque-page de stream » jusqu'à [#252](https://github.com/dascritch/machincast/issues/252) (table `marques_pages_streams`). |
| **Silence** | Un passage d'un fichier sous le seuil de silence, à son début ou à sa fin : l'audit complet le mesure, la diffusion peut le retirer, et les fondus se placent autour ([#146](https://github.com/dascritch/machincast/issues/146)). Appelé « blanc » jusqu'à [#291](https://github.com/dascritch/machincast/issues/291) (section `[blancs]`, colonne `detection_blancs`). |
| **Blanc** | L'absence de tout son à l'antenne : rien à diffuser (alerte `blanc`, état `blanc` de la socket), un sonore qui ne donne plus de son pendant qu'il joue (incident `blanc dans un sonore`, section `[dead_air]`, [#122](https://github.com/dascritch/machincast/issues/122)), la carte de l'antenne muette pendant qu'un sonore joue (incident `blanc entendu à l'antenne`, [#1133](https://github.com/dascritch/machincast/issues/1133)), ou le voyant « Blanc » allumé par un son trop faible trop longtemps. Appelé « silence » jusqu'à [#291](https://github.com/dascritch/machincast/issues/291). |
