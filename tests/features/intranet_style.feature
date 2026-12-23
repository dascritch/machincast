# language: fr
Fonctionnalité: Le style des pages de l'intranet
	En tant que membre de l'équipe connecté à l'intranet,
	je veux des pages au même style,
	afin de m'y retrouver d'une page à l'autre.

	https://github.com/dascritch/machincast/issues/727. La grille horaire a sa feuille de style, grille.css, que reprennent
	les documents autonomes des plugins « calendar » et « push ».

	Scénario: Un document autonome n'emporte que la grille horaire et ses propres règles
		Alors la feuille de style d'un document autonome contient « .calendrier { »
		Et la feuille de style d'un document autonome ne contient pas « .bandeau »
		Et la feuille de style d'un document autonome ne charge aucun fichier
