# Suivre l'antenne depuis un autre poste

[Guide de l'antenne](README.md) › Suivre l'antenne depuis un autre poste

- [Avant de commencer](#avant-de-commencer)
- [Se connecter](#se-connecter)
- [L'accueil](#laccueil)
- [Le calendrier](#le-calendrier)
- [La documentation](#la-documentation)

L'**intranet** montre l'antenne et le calendrier dans un navigateur, sur un ordinateur, une tablette ou un téléphone du réseau de la radio. Il ne modifie ni la grille, ni les sonores : seul le [cartouchier](../../../plugins/cartwall/doc/cartouchier.md), un plugin, y ajoute des boutons qui agissent sur l'antenne. Ses pages ressemblent à l'interface du studio, en clair ou en sombre selon le thème de l'appareil.

## Avant de commencer

L'intranet est **éteint par défaut**. Les autres postes n'y accèdent que si le service de diffusion est installé sur le poste d'antenne. L'administrateur du poste :

1. active les plugins **API** et **Espace web**, dans **Fichier → Paramètres du service…**, page **Plugins** ;
2. l'allume, page **Intranet**, qui donne aussi l'adresse à ouvrir sur les autres postes ([Serveur intranet](../administration/commandes.md#serveur-intranet--machin-webserver)) ;
3. crée un compte par personne, dans l'[onglet API](aide/api.md).

À l'extérieur de la radio, passer d'abord par son VPN : l'intranet ne doit jamais être ouvert sur Internet.

## Se connecter

1. Ouvrir l'adresse donnée par l'administrateur. À la première visite, le navigateur peut avertir que la connexion n'est pas reconnue : vérifier avec l'administrateur que c'est bien le poste de la radio, puis l'accepter.
2. Saisir son nom d'utilisateur et son mot de passe. Un mot de passe oublié ne se récupère pas : l'administrateur en donne un nouveau.
3. **À la première connexion d'un navigateur**, quelqu'un la valide au studio, dans le [bandeau orange](prise-en-main.md#connexions-à-distance) de l'interface, et donne au besoin un code à 6 chiffres, à saisir dans le délai réglé, 30 minutes par défaut.
4. Si la radio demande un **second facteur**, saisir le code de son application d'authentification, ou attendre la validation du studio.

Une session dure 12 heures par défaut ; **Se déconnecter**, en haut de chaque page, la ferme plus tôt. Après cinq mots de passe ou cinq codes faux, il faut attendre un quart d'heure.

## L'accueil

Sous un bandeau au nom de la radio, qui dit si la diffusion tourne et dont les onglets mènent aux autres pages, l'accueil montre l'antenne en direct, comme l'[onglet Antenne](prise-en-main.md#antenne) :

- l'heure et le **texte public** du sonore en cours ;
- l'**événement en cours** et le **suivant**, avec leur début, leur fin et le temps qui reste ;
- le **sonore en cours** et le **prochain**, avec leur durée et leur décompte ;
- les **derniers sonores diffusés**.

La page se met à jour toute seule. Avec le plugin [Cartouchier](../../../plugins/cartwall/doc/cartouchier.md), les boutons du compte sont en dessous.

## Le calendrier

La page **Calendrier** montre une semaine de la grille, comme le [calendrier](grille.md#calendrier) de l'interface : chaque bloc porte le nom interne de l'émission, à sa couleur ; une émission couverte par un spécial y est estompée et barrée.

- **Semaine précédente**, **Cette semaine** et **Semaine suivante** changent de semaine.
- **Montrer les heures et les priorités** les ajoute dans chaque bloc.
- Sur un écran étroit, comme un téléphone, un seul jour s'affiche : **Jour précédent** et **Jour suivant** passent au voisin, **Toute la semaine** met les jours les uns sous les autres. Sur un grand écran, un clic sur le nom d'un jour le montre seul.

## La documentation

La page **Documentation** mène à ce guide, dans la version installée au studio, et aux documents techniques de l'intranet et de son API.
