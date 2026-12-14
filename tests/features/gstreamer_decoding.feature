# language: fr
Fonctionnalité: Décodage GStreamer isolé (https://github.com/dascritch/machincast/issues/771)
	En tant que contributeur,
	je veux vérifier le décodage réel d'un fichier FLAC sur un runner Linux ordinaire,
	afin de couvrir le décodage audio sans dépendre du matériel du poste.

	https://github.com/dascritch/machincast/issues/771 — Première tranche du plan de consolidation de [#738](https://github.com/dascritch/machincast/issues/738).

	Les scénarios utilisent des sorties virtuelles (fakesink) et ne nécessitent ni carte son,
	ni PipeWire, ni Qt, ni PostgreSQL.

	# ─── Décodage FLAC ─────────────────────────────────────────

	Scénario: Un court FLAC est décodé et produit des tampons audio
		Étant donné un pipeline de décodage decodebin
		Quand on décode le fichier de test « sain.flac »
		Alors le verdict est sain
		Et au moins un tampon audio est décodé

	Scénario: Le DSL distingue une erreur de décodage
		Étant donné un pipeline de décodage decodebin
		Quand on décode un fichier inexistant
		Alors le verdict est erreur

	Scénario: Le DSL distingue l'expiration (timeout)
		Étant donné un pipeline de décodage decodebin
		Quand on décode le fichier de test « sain.flac » avec un timeout de 0 seconde
		Alors le verdict est expiration
		Et aucun message d'erreur n'est fourni

	# ─── Rapport CI ────────────────────────────────────────────

	Scénario: Le test rapporte la durée et la version GStreamer
		Étant donné un pipeline de décodage decodebin
		Quand on décode le fichier de test « sain.flac »
		Alors la durée de l'essai est rapportée
		Et la version de GStreamer est disponible

	# ─── Couverture de remplacement (https://github.com/dascritch/machincast/issues/771) ───

	Ce DSL couvre le scénario BDD « Un sonore joue sur la sortie de la configuration
	jusqu'au bout » de tests/features/audio_engine.feature, qui décode « sain.flac »
	sur fakesink et vérifie que la voie est finie. Le retrait de ce scénario BDD
	interviendra après vérification de cette couverture, lors de la qualification.
	Les essais matériels restent en qualification.