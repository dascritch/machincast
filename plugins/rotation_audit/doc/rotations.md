# L'audit des rotations

Le plugin « Audit des rotations » aide le programmateur musical à tenir ses rotations : un titre en « rotation lourde » doit passer plus souvent qu'un titre en « rotation moyenne » ([#433](https://github.com/dascritch/machincast/issues/433)).
Il n'est qu'un indicateur : il ne force rien, et une fiche qu'il signale s'enregistre quand même.

## Ce qu'il estime

Le plugin lit la liste d'un événement, le fil musical par défaut, comme si elle passait en boucle, 24 heures sur 24 et 7 jours sur 7.
Un tour de la liste, ses séquences dépliées, dure la somme de ses éléments : la durée d'un sonore, ou la durée moyenne des sonores jouables d'une banque.
Un titre d'une banque de 12 titres, appelée 2 fois par tour, repasse tous les 6 tours.

Pour chaque banque de la liste, la fenêtre montre :

- **Titres** : ses sonores jouables, actifs et dans leur période de diffusion ;
- **Par cycle** : combien de fois la liste l'appelle, à chaque tour ;
- **Intervalle** : le temps moyen entre deux passages d'un même titre ;
- **Par semaine** : les passages d'un même titre en une semaine.

C'est un ordre de grandeur, pas une prévision : les banques à ne pas répéter, les maximums de lectures, les émissions qui interrompent le fil et les fins de liste n'y sont pas comptés.
Une durée inconnue, celle d'un stream ou d'un sonore pas encore indexé, rend l'intervalle **inconnu**.

## Régler les rotations visées

Menu **Plugins**, **Audit des rotations**.

1. Choisir l'**Événement** à estimer : le premier fil antenne est choisi par défaut.
2. Cocher **Surveillée** pour chaque banque de rotation, puis écrire l'intervalle **Visé** entre deux passages d'un même titre, et sa **Marge**, en heures : 4 h à 1 h près pour une rotation lourde, 8 h à 2 h près pour une rotation moyenne.
	L'**État** suit les valeurs saisies : **Trop courte**, un titre repasse trop tôt ; **Trop longue**, trop tard ; **Dans la marge**.
3. **Enregistrer** : l'événement choisi et les rotations visées s'écrivent en base.

Décocher **Surveillée**, puis enregistrer, retire la rotation visée de la banque.

## Dans la fiche d'une banque

À l'ouverture de la fiche d'une banque surveillée, le plugin estime sa rotation dans l'événement choisi.
Hors de la marge, la fiche avertit en haut, sur le liseré orange : « Rotation trop courte : un titre de « Rotation lourde » passe environ toutes les 2 h 00 dans « Fil musical », pour 4 h 00 ± 1 h 00 visées. »
La fiche s'enregistre quand même.
Une banque non surveillée, absente de la liste de l'événement, ou dont l'intervalle est inconnu, n'a pas d'avertissement.
