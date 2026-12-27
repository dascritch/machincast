Closes [#N](https://github.com/dascritch/machincast/issues/N)

## Ce que fait cette PR



## Definition of done

- [ ] scénarios BDD écrits d'abord et vus en échec, puis réussis
- [ ] `bin/Machin dev-test --scenarios` passe, avec les fonctionnalités du ticket (la PR dit lesquelles) ; la suite complète pour une release candidate, de `preprod` vers `qualif`
- [ ] documentation humaine à jour : commandes, options, configuration, messages et effets sur le système de ce ticket, dans les sources françaises : `README.fr.md`, `INSTALL.fr.md` ou un guide sous `doc/fr/`
- [ ] spécification et règles de développement à jour
- [ ] si la PR touche `player/` ou un plugin : aucun état modifiable partagé entre le cœur audio et un plugin, ni entre fils ([règle 17](https://github.com/dascritch/machincast/blob/preprod/doc/fr/regles/architecture.md#cœur-audio-et-plugins)), `python -m harness.architecture --summary`
