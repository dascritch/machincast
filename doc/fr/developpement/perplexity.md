# Perplexité du code

[Guide du développement](README.md) › Perplexité du code

La perplexité mesure combien le code est prévisible pour un modèle de langage ([#1274](https://github.com/dascritch/machincast/issues/1274)).
Elle complète les [métriques de code](metriques.md), qui comptent tokens et complexité sans juger le style.

## Ce qu'elle dit

Pour chaque token, le modèle donne la probabilité de ce token sachant ceux qui le précèdent. La perplexité est l'exponentielle de la perte moyenne :

```
perplexité = exp( −1/n × Σ ln P(tokenᵢ | tokens précédents) )
```

- **Un score bas** signale un code très prévisible : idiomatique, répétitif, ou proche des corpus d'entraînement du modèle.
- **Un score haut** signale un code qui surprend le modèle : identifiants rares, vocabulaire métier, algorithme dense.

Un score haut invite à relire la zone : le code surprenant demande plus d'attention au lecteur, humain ou agent. Un score bas ne garantit rien : un boilerplate médiocre est très prévisible. Les scores se suivent dans le temps à modèle constant ; deux modèles différents donnent des échelles incomparables.

## Lancer la mesure

Le modèle (`torch` et `transformers`, plusieurs centaines de Mo) est installé à part, dans un venv dédié : il ne fait partie ni des dépendances du projet ni de celles du harnais.

```bash
python3 -m venv ~/.venvs/perplexity
~/.venvs/perplexity/bin/pip install torch transformers

# Le rapport Markdown sur la sortie standard, trié par perplexité décroissante
~/.venvs/perplexity/bin/python -m harness.perplexity src/machincast/player

# Un fichier JSON, pour un suivi dans le temps
~/.venvs/perplexity/bin/python -m harness.perplexity src/ plugins/ --format json --output perplexity.json

# Un autre modèle
~/.venvs/perplexity/bin/python -m harness.perplexity src/ --model Qwen/Qwen2.5-Coder-1.5B
```

Le modèle par défaut est `Qwen/Qwen2.5-Coder-0.5B`, téléchargé au premier lancement. Le modèle se choisit dans sa version de base, sans instruction : la perplexité se mesure sur du texte brut. L'outil est générique : tout chemin de fichiers ou de répertoires Python convient, y compris hors du dépôt.

## Publier le rapport en commentaire de PR

```bash
~/.venvs/perplexity/bin/python -m harness.perplexity src/ --publish
```

L'option `--publish` écrit le rapport Markdown dans `perplexity.md`, à la racine de la copie de travail — git l'ignore, il n'entre jamais dans un commit — puis cherche la PR ouverte de la branche courante sur le dépôt amont.
Si la PR existe, le rapport y est publié en commentaire ; un rapport déjà publié est mis à jour, repéré par sa balise `<!-- perplexity-du-code -->`, au lieu d'empiler les commentaires.
Sans PR ouverte, rien n'est envoyé : la commande dit seulement où se trouve le rapport local.

Le commentaire est limité à 65000 caractères par GitHub : un rapport plus long est tronqué, avec une note qui renvoie au fichier local complet.
`--republish` republie le dernier rapport sans refaire les calculs, le modèle n'est ni chargé ni téléchargé :

```bash
python3 -m harness.perplexity --republish
```

## Croiser avec la complexité cyclomatique

```bash
python3 -m harness.perplexity --addComplexity
```

L'option `--addComplexity` relit `perplexity.md` — sans refaire les calculs, le modèle n'est pas chargé — et écrit `perplexity+complexity.md` à la racine de la copie de travail, ignoré par git : chaque ligne met la perplexité en face de la complexité cyclomatique mesurée par radon, la mesure de référence du [harnais](metriques.md).
La colonne centrale se lit selon la ligne : la cyclomatique d'une fonction, le WMC d'une classe (la somme des cyclomatiques de ses méthodes), le total cyclomatique d'un module.
Une fonction surprenante **et** complexe se relit en premier ; une fonction surprenante et simple n'est qu'un écart de style.
L'option demande `radon` et `cognitive-complexity`, déjà déclarés dans les dépendances de développement du projet.


## Ce que le rapport donne

Le rapport découpe chaque fichier par `ast` : le module entier (`<module>`), puis chaque classe, fonction et méthode, qualifiée par ses parents (`Engine.play`).

Le rapport donne deux tableaux : **Fichiers**, le score du module entier, qui est le chiffre honnête d'un fichier, puis **Fonctions**, le détail par classe, fonction et méthode pour repérer la zone à relire.

| Colonne | Ce qu'elle dit |
| --- | --- |
| perplexité | Le score, déjà un ratio par token : l'exponentielle de la perte moyenne par token, tri décroissant |
| tokens | La taille sur laquelle la moyenne porte, pour la pondérer de tête |
| fichier, segment, ligne | Où relire |

Les segments de moins de 24 tokens ne sont pas scorés : sur une poignée de tokens, deux ou trois tokens surprenants — un `...` en fin de ligne, un identifiant rare — font toute la moyenne, et le score n'est que du bruit de style.

## Limites assumées

- Les fichiers plus longs que la fenêtre du modèle sont découpés en fenêtres indépendantes : une fenêtre ne reçoit pas le contexte de la précédente, ce qui surestime la perplexité des longs fichiers. L'écart est le même pour tous, à modèle constant.
- Chaque fonction est scorée isolément, sans le contexte de son fichier : une méthode qui utilise les conventions du module surprend plus qu'elle ne le ferait en contexte.
- Le tokenizer découpe différemment les identifiants longs, fréquents dans un code métier : un projet au vocabulaire riche a une perplexité de base plus haute qu'un boilerplate.
- Une métrique est un thermomètre : écrire du code pour faire baisser le chiffre produit du code étrange.
