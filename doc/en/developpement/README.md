# Development guide

This guide is meant for the developers of MachinCast. The use of the interface is described in the [on-air guide](../utilisateur/README.md), the installation and the operation of the computer in the [administration guide](../administration/README.md).

- [Development computer](poste.md): installing the tools, running the tests, redoing the screenshots of the on-air guide.
- [Coding agent](agent.md): what the repository gives Claude Code and the other agents, what stays on each computer, and how to maintain it ([#991](https://github.com/dascritch/machincast/issues/991)).
- [Code metrics](metriques.md): the comment of each PR, what each figure measures and how to run the harness ([#738](https://github.com/dascritch/machincast/issues/738)).
- [Code perplexity](perplexity.md): the predictability of the code to a local language model, per file and per function, and how to run the measurement ([#1274](https://github.com/dascritch/machincast/issues/1274)).
- [Publishing a version](release.md): preparing, checking and publishing a release, its news and its archive.
- [Writing a plugin](plugins.md): its directory, its manifest, its check, its activation and its extension points ([#348](https://github.com/dascritch/machincast/issues/348)).
- [Contract of the exchanges with Machin player](contrat-player.md): the messages described in protobuf, their generated code, and how to change them ([#1088](https://github.com/dascritch/machincast/issues/1088)).
- [Architecture document](../architecture.md): the overview following the arc42 template, with its C4 diagrams: context, building blocks, runtime, deployment, decisions and risks ([#446](https://github.com/dascritch/machincast/issues/446)).
- [Functional specification](../spec.md): the intended behaviour, and its implementation, ticket by ticket.
- Architecture: the decisions taken are rules, in the [architecture rules](../regles/architecture.md). These pages give their why, the examples and the leads to come:
  - [Event-driven architecture, decoupling and testing strategy](refactoring-evenements-et-tests.md);
  - [Global decoupling, ports and adapters](memo-decouplage-ports-adaptateurs.md);
  - [Pattern: port, adapters and contract suite](motif-port-adaptateur.md), applied to the scheduler ([#773](https://github.com/dascritch/machincast/issues/773));
  - [ADR 774: an on-air sound that no longer gives any sound](adr-774-sonore-sans-son.md), the first transition of Machin player driven by an event ([#774](https://github.com/dascritch/machincast/issues/774));
  - [Comparison of the result-handling libraries](comparatif-bibliotheques-result.md);
  - [Plugins and ports: coupling and testability](plugins-et-ports.md), the global registry, the connection in the extension points and the tests of the plugins ([#738](https://github.com/dascritch/machincast/issues/738));
  - [Push module and Pub/Sub libraries](analyse-push-et-pubsub.md), the architecture of `machincast_push`, its sending modes and its comparison with a Pub/Sub broker ([#1124](https://github.com/dascritch/machincast/issues/1124), [#1138](https://github.com/dascritch/machincast/issues/1138)).
- [Work plan of the refactoring](plan-de-travail-refactorisation.md): the slices, their order and the points to settle ([#738](https://github.com/dascritch/machincast/issues/738)).
- **Rules of the project**, to read before modifying the code concerned:
  - [Development](../regles/developpement.md), before any modification: tickets, branches, commits, definition of done;
  - [Code](../regles/code.md): language and style of the code, dependencies;
  - [Messages and translations](../regles/messages.md);
  - [Files](../regles/fichiers.md): the sound files, which MachinCast never touches, and those it writes;
  - [Documentation](../regles/documentation.md): which guide for which audience, languages;
  - [Tests](../regles/tests.md);
  - [Architecture](../regles/architecture.md): database behind ports, injected dependencies, layers;
  - [Database](../regles/base-de-donnees.md);
  - [Machin player](../regles/binaire-lecture.md);
  - [Machin indexer](../regles/indexation.md);
  - [Machin interface](../regles/interface.md);
  - [Machin wrapper, configuration, install.sh](../regles/wrapper.md).
- [AGENTS.md](../../../AGENTS.md): the commands of the repository, in short.
- The tickets: [GitHub Issues](https://github.com/dascritch/machincast/issues).

## Where the documentation goes

Each audience has its guide ([#128](https://github.com/dascritch/machincast/issues/128)):

| Audience | Guide | What it contains |
| --- | --- | --- |
| On-air team | [doc/en/utilisateur](../utilisateur/README.md) | The on-air trade and the graphical interface, with its screenshots, without a command to type. The **Help → Documentation** menu opens it. |
| Administrator of the computer | [INSTALL.md](../../../INSTALL.md) and [doc/en/administration](../administration/README.md) | The installation, the commands, the configuration, the indexing and the broadcast on the command line, the messages and the rights. |
| Developer | this guide | The development computer, the specification and the rules. |

`doc/en/utilisation.md`, the former guide, is now only an index towards these three guides.
