Closes [#N](https://github.com/dascritch/machincast/issues/N)

## Ce que fait cette PR



## Definition of done

- [ ] scénarios BDD écrits d'abord et vus en échec, puis réussis
- [ ] documentation humaine à jour : commandes, options, configuration, messages et effets sur le système de ce ticket, dans les sources françaises : `README.fr.md`, `INSTALL.fr.md` ou un guide sous `doc/fr/`
- [ ] spécification et règles de développement à jour
- [ ] aucun compteur d'architecture en hausse (`python -m harness.architecture --summary`), ou hausse justifiée ici ([référence](https://github.com/dascritch/machincast/blob/preprod/doc/fr/regles/architecture.md#vérification))
- [ ] si la PR touche `player/` ou un plugin : aucun état modifiable partagé entre le cœur audio et un plugin, ni entre fils ([règle 17](https://github.com/dascritch/machincast/blob/preprod/doc/fr/regles/architecture.md#cœur-audio-et-plugins)), `python -m harness.architecture --summary`
