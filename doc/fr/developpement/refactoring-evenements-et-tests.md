# Refactorisation : Architecture Événementielle, Découplage et Stratégie de Tests

Ce document décrit la cible architecturale de MachinCast, le découplage entre le domaine métier et l'interface Qt, et la trajectoire de refactorisation des tests.

---

## 1. Rationalisation de l'approche événementielle

### 1.1 Limites du modèle séquentiel actuel
Le moteur de diffusion (`broadcast.py`) fonctionne actuellement par scrutation périodique. Une boucle infinie exécute la méthode `step()` toutes les 50 millisecondes. Cette scrutation impose :
* Une consommation constante de cycles processeur pour interroger des états inchangés.
* Des risques de décalage temporel lors des montées en charge.
* L'insertion d'attentes réelles fixes (`time.sleep`, `quiet()`, `settle()`) dans la suite de tests pour constater les changements d'état.

### 1.2 Modèle réactif ciblé
L'approche événementielle structure la diffusion autour d'une machine à états finis pilotée par des événements discrets.

Le domaine définit des événements immuables et fortement typés :
* `TrackStarted` : début effectif de lecture d'une voie.
* `CrossfadeThresholdReached` : franchissement du point d'enchaînement.
* `TrackCompleted` : fin normale d'un fichier ou d'un flux.
* `DeadAirDetected` : détection d'un silence prolongé sous le seuil configuré.
* `StreamInterrupted` : perte de flux réseau sur une entrée distante.
* `ScheduleCutRequested` : démarrage prioritaire d'un événement horaire.

Le moteur audio et les timers émettent ces événements dans une file ordonnée. Le gestionnaire de diffusion consomme chaque événement et applique les transitions d'antenne associées.

---

## 2. Découplage Qt / Domaine

### 2.1 Isolation du Domaine
Le domaine métier regroupe les règles d'antenne, l'ordonnancement de la grille (`rundown`), la gestion des rotations de banques et le calcul des fondus.

Contraintes techniques du domaine :
* Code en Python pur.
* Absence totale d'import de frameworks graphiques (`PySide6`).
* Absence de pilotes d'infrastructure directs (`psycopg`, `gi.repository.Gst`).
* Communication sortante réalisée exclusivement via des ports (interfaces `Protocol`).

### 2.2 Rôle de l'adaptateur Qt
L'interface graphique Qt agit comme un adaptateur périphérique d'entrée/sortie :
* **Sens Utilisateur → Domaine** : les actions graphiques (clics, raccourcis) appellent des commandes du domaine.
* **Sens Domaine → Interface** : un adaptateur technique écoute les événements du domaine et les convertit en signaux Qt (`Signal`).
* Les widgets Qt se lient uniquement aux signaux Qt. La logique de présentation reste indépendante de la boucle audio.

---

## 3. Impact sur la stratégie de tests

### 3.1 Élimination des attentes bloquantes
L'architecture événementielle transforme l'exécution des tests :
* **Suppression de `quiet()`** : les assertions temporelles s'exécutent sur une file d'événements virtuelle. Le test avance l'horloge simulée au point cible et valide l'absence d'événement de manière immédiate.
* **Suppression de `settle()`** : les tests du domaine manipulent des files synchrones. Le résultat est disponible dès le traitement de l'événement.
* **Tests d'interface précis** : les scénarios Qt utilisent `qtbot.waitSignal()`, reprenant l'exécution dès l'émission effective du signal graphique.

### 3.2 Hiérarchie des tests
1. **Tests unitaires et sociables du domaine** :
   * Exécution en mémoire vive pure.
   * Utilisation d'un `InMemoryAudioStub` et d'un `InMemoryRepository`.
   * Vitesse d'exécution : moins de deux secondes pour l'ensemble des scénarios métier.
2. **Tests de contrat** :
   * Une même suite de tests valide le contrat d'interface pour le bouchon mémoire et l'adaptateur réel.
3. **Tests d'intégration d'infrastructure** :
   * Validation de l'adaptateur PostgreSQL via Testcontainers.
   * Validation de l'adaptateur GStreamer via une suite dédiée isolée.
4. **Tests d'interface graphique** :
   * Validation des fenêtres PySide6 avec `pytest-qt` sur état mocké.

---

## 4. Plan de refactorisation : Que faire en premier ?

Pour sécuriser le code et débloquer rapidement la CI, la refactorisation suit un ordre de dépendances strict.

### Priorité 1 : Extraction du Domaine et création des Stubs
Cette étape apporte le retour sur investissement le plus rapide sans modifier le moteur de diffusion de production.
1. Définir les ports de données (`ScheduleRepository`, `SoundRepository`, `AirplayRepository`) sous forme de `typing.Protocol`.
2. Développer l'implémentation `InMemoryRepository`.
3. Écrire la suite de tests de contrat pour ces dépôts.
4. Extraire l'ordonnanceur (`rundown.py`) pour consommer ces dépôts au lieu de la connexion `psycopg`.
5. Valider les tests d'ordonnancement avec le stub mémoire : exécution instantanée sans base de données.

### Priorité 2 : Virtualisation temporelle et AudioStub
1. Formaliser le port `AudioPort`.
2. Enrichir le moteur simulé existant en un `InMemoryAudioStub` capable d'enregistrer les ordres de fondu et de lecture.
3. Remplacer l'héritage de `AudioEngine` dans `tests/broadcast_steps.py` par l'injection de ce bouchon audio.
4. Supprimer les attentes temporelles réelles dans les scénarios de diffusion.
5. Intégration de cette suite rapide dans un premier workflow GitHub Actions.

### Priorité 3 : Machine à états événementielle dans le Domaine
1. Définir le bus interne d'événements et les types d'événements du domaine.
2. Convertir la logique de `Broadcast.step()` en gestionnaires d'événements.
3. Remplacer la boucle cadencée à 50 ms par l'attente bloquante sur file d'événements dans le thread d'exécution.

### Priorité 4 : Découplage de l'Interface Qt
1. Créer la couche ViewModel / Presenter entre les vues PySide6 et le domaine.
2. Remplacer les requêtes SQL directes des fiches par des appels aux dépôts.
3. Migrer les tests graphiques vers `qtbot.waitSignal()`.

### Priorité 5 : Intégration continue complète avec Testcontainers
1. Créer le conteneur de test PostgreSQL pour valider `PostgresRepository`.
2. Configurer le job de test d'intégration dans la CI.
