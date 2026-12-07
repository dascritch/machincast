# language: fr
Fonctionnalité: Les documents HTML de MachinCast viennent de gabarits Jinja2
	En tant que développeur de MachinCast,
	je veux que les pages et documents HTML viennent de gabarits Jinja2, et non de HTML écrit dans le code Python,
	afin de les maintenir et de les redessiner sans toucher au code, et de mettre en commun leurs éléments.

	https://github.com/dascritch/machincast/issues/736. Les documents autonomes (page publique de la diffusion,
	simulation, audit de l'indexation, export de l'onglet Airplay) viennent de machincast/templates/, et étendent tous
	document.html.jinja ; leurs tableaux viennent de la macro de tables.html.jinja. La grille horaire et la liste
	hCalendar du calendrier viennent des gabarits de l'intranet, machincast/webserver/templates/, surchargeables par un
	plugin (https://github.com/dascritch/machincast/issues/597), et le planning par jour du plugin « calendar » de son
	propre répertoire templates/, comme la section du plugin « cartwall » ; les feuilles de style et les scripts des
	pages des plugins viennent de assets.html.jinja, et les modèles de documents du plugin « push » de ses fichiers
	document_models/. Le code Python prépare les valeurs ; les gabarits écrivent le HTML, échappé
	automatiquement.

	Scénario: Les documents autonomes ont leurs gabarits
		Alors les gabarits des documents sont « airplay », « audit », « document », « public_page », « simulation », « tables »
		Et chaque gabarit de document, sauf « document » et « tables », étend « document.html.jinja »

	Plan du scénario: Le code Python des documents n'écrit plus de HTML
		Alors le module « <module> » n'a aucune balise HTML dans ses chaînes, hors de ses docstrings

		Exemples:
			| module                                              |
			| src/machincast/player/outputs.py                    |
			| src/machincast/player/simulation.py                 |
			| src/machincast/indexer/audit.py                     |
			| src/machincast/interface/export_airplay.py          |
			| src/machincast/webserver/hour_grid.py               |
			| src/machincast/webserver/calendar.py                |
			| plugins/calendar/src/machincast_calendar/rendering.py |
			| src/machincast/webserver/extensions.py              |
			| plugins/cartwall/src/machincast_cartwall/intranet.py |
			| plugins/push/src/machincast_push/examples.py        |

	Scénario: Un document autonome échappe ce qu'il montre
		Quand le gabarit de document « public_page.html.jinja » est rendu avec un sonore « <b>Groupe</b> & Cie »
		Alors le document contient « &lt;b&gt;Groupe&lt;/b&gt; &amp; Cie »
		Et le document commence par « <!DOCTYPE html> »

	Scénario: Les textes des gabarits des documents sont traduits, et relevés par le catalogue
		Alors le catalogue relève « Previously » dans « machincast/templates/public_page.html.jinja »
		Et le catalogue relève « Alerts and incidents » dans « machincast/templates/simulation.html.jinja »
		Et le catalogue relève « No anomaly. » dans « machincast/templates/audit.html.jinja »

	Scénario: La grille horaire vient des gabarits de l'intranet
		Alors les gabarits de l'intranet comprennent « hcalendar.html.jinja », « hour_grid.html.jinja », « hour_grid_document.html.jinja », « metadata.html.jinja » et « vcalendar.html.jinja »
