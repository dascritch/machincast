# ADR 774 : un sonore à l'antenne qui ne donne plus de son

- **Statut** : proposée le 30 décembre 2026, acceptée par la fusion de sa PR.
- **Ticket** : [#774](https://github.com/dascritch/machincast/issues/774), quatrième tranche de [#738](https://github.com/dascritch/machincast/issues/738).
- **Discussions** : [décisions d'architecture](https://github.com/dascritch/machincast/discussions/739), [architecture événementielle](https://github.com/dascritch/machincast/discussions/741), [fils et verrous](https://github.com/dascritch/machincast/discussions/743).

## Contexte

La diffusion avance par pas, vingt fois par seconde. À chaque pas, `Broadcast` regarde l'état des voies, décide et agit dans les mêmes méthodes.
On ne peut donc pas vérifier une décision sans faire tourner une diffusion, et l'ordre des événements d'un même pas ne se lit que dans l'ordre des lignes.

Il faut une première transition pilotée par un événement explicite, assez petite pour être relue, et déjà protégée par des tests.

## Décision

### La transition

**Le sonore à l'antenne ne donne plus de son.** Trois événements y mènent :

| Événement | Ce qui est arrivé | Ce que devient le sonore |
| --- | --- | --- |
| `Blocked` | Le lecteur d'un fichier n'a pas démarré dans le délai de garde | Il laisse l'antenne au sonore suivant |
| `Frozen` | Un stream ne donne plus de son depuis le délai de garde | Il laisse l'antenne à son secours, et sera reconnecté |
| `DeadAir` | Un blanc, dans un fichier ou un stream | Il garde l'antenne, et l'incident est noté ; avec le passage au secours, il la laisse, et la voie d'un stream reste à l'écoute |

Elle est retenue pour quatre raisons :

- elle a déjà son filet en temps virtuel, la voie bloquée de [#772](https://github.com/dascritch/machincast/issues/772) ;
- ses trois causes peuvent tomber au même pas : l'ordre compte, et se vérifie ;
- deux de ses événements sont des échéances ;
- elle ne touche aucun accès direct à la base : aucun port n'est à créer.

`machincast.player.loss_rules` tient la règle, en Python pur et sans état :

- `observed(playback)` lit la voie, et donne au plus un événement ;
- `transition(loss, parameters, fallback=…)` rend ce qui en découle, une valeur figée : `Leaves` (le sonore laisse l'antenne) ou `Stays` (il la garde).

`Broadcast._follow_loss` fait le lien : il demande l'événement, puis applique la transition.

### L'ordre des événements

Dans un même pas, du premier au dernier :

1. les messages du moteur, et les voies finies ou en erreur : un sonore qui finit à ce pas n'est pas perdu ;
2. la perte du sonore à l'antenne, un seul événement par pas :
   1. `Blocked` pour un fichier, `Frozen` pour un stream ;
   2. `DeadAir`, seulement si la voie n'est ni bloquée ni gelée : une voie perdue ne peut pas rester à l'écoute ;
3. les demandes de l'interface et de l'intranet : une interruption visait le sonore qui vient de partir, elle est refusée, et le suivant n'est pas interrompu à sa place ;
4. la décision de la grille : un événement qui commence à ce pas prend l'antenne, et le passage perdu garde son incident, sans coupure nette.

C'est l'ordre qu'avait déjà la diffusion. Il est maintenant écrit, et chaque ligne a son test.

### Les échéances

- Le délai de garde, dix secondes, est une constante de la règle (`loss_rules.GUARD_DELAY`).
- Le moteur le mesure, à l'horloge monotone du poste : un changement d'heure n'y fait rien.
- Une échéance se constate au premier pas qui la suit. L'événement prend l'heure de ce pas, jamais l'heure théorique de l'échéance.
- Si la boucle a pris du retard, l'événement arrive en retard, une seule fois. Rien ne se rattrape.

### Qui possède l'état

- Le fil de la boucle de diffusion possède seul l'état de l'antenne : le sonore en cours, la sonde, les sonores prévus.
- Pour cette transition, `Broadcast._leave_air` est seul à l'écrire. Les demandes de l'interface l'écrivent aussi, par `Interruptions`, dans le même fil.
- La règle ne reçoit rien à modifier : elle lit, et rend une valeur figée.
- Le moteur garde l'état de ses voies. Les fils de GStreamer n'y touchent pas : ils déposent des messages, que `handle_messages` lit dans le fil de la boucle.
- Cette tranche n'ajoute, ne retire et ne déplace aucun verrou : il n'y en a pas sur ce chemin.

## Conséquences

- L'antenne ne change pas : mêmes incidents, mêmes textes, mêmes heures.
- Une transition se vérifie sans diffusion, sans base et sans GStreamer (`tests/integration_ci/test_loss_rule.py`) ; l'ordre et les échéances, en temps virtuel (`tests/integration_ci/test_loss_simulated.py`).
- Le contrôle d'architecture refuse Qt et GStreamer dans `loss_rules`, même par un autre module ([règle 12](../regles/architecture.md#couches)).
- Une nouvelle cause de perte s'ajoute au type `Loss` : `mypy` refuse alors une transition qui l'oublie.

## Ce que le pilote dit de la boucle de scrutation

Le sort de la boucle reste une décision à part. Le pilote y apporte trois constats :

- **Source et règle sont séparées.** Remplacer la boucle par une file d'événements changerait qui appelle `observed`, pas la règle ni ses tests.
- **Deux événements sur trois sont des absences.** Rien ne signale un lecteur qui ne démarre pas, ou un stream qui se tait : sans boucle, il faudrait un minuteur par voie, à armer et à annuler.
- **L'ordre vient de la boucle.** Elle traite tout dans un seul fil, dans un ordre fixe. Une file devrait garantir le même ordre pour des événements qui tombent ensemble.

Rien ici ne demande de retirer la boucle. La question se reposera quand d'autres transitions auront suivi le même chemin.
