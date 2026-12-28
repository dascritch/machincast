# language: fr
Fonctionnalité: Le contrat de « push » avec les plugins qui ajoutent un mode d'envoi
	https://github.com/dascritch/machincast/issues/1138 : un autre plugin n'importe que machincast_push.api et
	machincast_push.api_panel. Les tableaux ci-dessous sont ce contrat, à la virgule près. Une ligne ajoutée demande une
	version mineure de « push » ; une ligne changée ou retirée est une rupture, et demande une version majeure.

	Scénario: Ce que « push » promet à un mode d'envoi, dans Machin cast et dans Machin interface
		Alors le contrat « machincast_push.api » est :
			| nom                    | forme                                                                           |
			| POINT                  | 'push.transports'                                                               |
			| Destination            | class()                                                                         |
			| Destination.name       | str                                                                             |
			| Destination.label      | str = ''                                                                        |
			| Destination.transport  | str = DEFAULT_TRANSPORT                                                         |
			| Destination.url        | str = ''                                                                        |
			| Destination.attempts   | int = DEFAULT_ATTEMPTS                                                          |
			| Destination.delay      | float = DEFAULT_DELAY                                                           |
			| Destination.settings   | Mapping[str, Any] = field(default_factory=dict)                                 |
			| Destination.secrets    | Mapping[str, Any] = field(default_factory=dict, repr=False)                     |
			| Destination.has_secret | bool = False                                                                    |
			| Destination.kept       | Mapping[str, Any] = field(default_factory=dict, compare=False)                  |
			| Destination.revision   | str = field(default='', compare=False)                                          |
			| Destination.display    | (self) -> str                                                                   |
			| Destination.setting    | (self, name: str) -> str                                                        |
			| Destination.secret     | (self, name: str) -> str                                                        |
			| Outcome                | class()                                                                         |
			| Outcome.success        | bool                                                                            |
			| Outcome.status         | int \| None = None                                                              |
			| Outcome.reason         | str = ''                                                                        |
			| Outcome.attempts       | int = 1                                                                         |
			| Outcome.answer         | Mapping[str, str] = field(default_factory=dict)                                 |
			| Rendered               | class()                                                                         |
			| Rendered.filename      | str                                                                             |
			| Rendered.content_type  | str                                                                             |
			| Rendered.content       | bytes                                                                           |
			| Transport              | class(Protocol)                                                                 |
			| Transport.name         | str                                                                             |
			| Transport.label        | (self) -> str                                                                   |
			| Transport.attempt      | (self, destination: Destination, documents: Sequence[Rendered]) -> Outcome      |
			| Transport.panel        | (self, editor: 'Editor') -> 'Panel'                                             |
			| Transport.refusal      | (self, destination: Destination, filename: str) -> str                          |
			| Transport.advice       | (self, destination: Destination, outcome: Outcome) -> str                       |
			| Transport.notice       | (self, destinations: Sequence[Destination]) -> str                              |
			| post                   | (url: str, body: bytes, headers: dict[str, str], method: str='POST') -> Outcome |

	Scénario: Ce que « push » promet aux champs d'un mode d'envoi, dans Machin interface
		Alors le contrat « machincast_push.api_panel » est :
			| nom                  | forme                                         |
			| Editor               | class(Protocol)                               |
			| Editor.widget        | (self) -> QWidget                             |
			| Editor.current_name  | (self) -> str                                 |
			| Editor.save          | (self) -> bool                                |
			| Editor.keeps_secrets | (self) -> bool                                |
			| Editor.tell          | (self, text: str) -> None                     |
			| Editor.notify        | (self, text: str, *, failure: bool) -> None   |
			| Panel                | class(QObject)                                |
			| Panel.changed        | Signal()                                      |
			| Panel.arranged       | Signal()                                      |
			| Panel.addressed      | False                                         |
			| Panel.__init__       | (self, editor: Editor) -> None                |
			| Panel.shows          | (self, field: QWidget) -> bool                |
			| Panel.fill           | (self, destination: Destination) -> None      |
			| Panel.settings       | (self) -> dict[str, Any]                      |
			| Panel.secrets        | (self, stored: Destination) -> dict[str, Any] |

	Scénario: Machin cast charge un mode d'envoi sans charger Qt
		Alors importer « machincast_push.api » ne charge pas « PySide6 »
