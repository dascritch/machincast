# L'API et l'espace web

Le plugin « API » offre l'onglet « API » des comptes et la page « Intranet » des paramètres du service, pour ouvrir une API et un espace web privatif ([#374](https://github.com/dascritch/machincast/issues/374)).

- Les comptes : [L'onglet API](../../../doc/fr/utilisateur/aide/api.md).

Sans le plugin, l'intranet et son API restent fermés, même allumés à la page « Intranet » : Machin webserver ne démarre pas.
L'onglet et la page sont alors masqués, sauf si un compte existe ou si l'intranet est allumé : ils restent dans l'interface pour gérer ces comptes ou éteindre l'intranet.
Avec le plugin seul, seules la connexion et l'API s'ouvrent ; les pages demandent aussi le plugin [« Espace web »](../../web_space/doc/web-space.md).
Pour l'activer, cochez « API » dans l'onglet « Plugins » des « Paramètres du service… ».
