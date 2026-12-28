# language: fr
Fonctionnalité: Le contrat de « push » avec les plugins qui ajoutent un mode d'envoi
	https://github.com/dascritch/machincast/issues/1138 : un autre plugin n'importe que machincast_push.api et
	machincast_push.api_panel. Les tableaux ci-dessous sont ce contrat, à la virgule près. Une ligne ajoutée demande une
	version mineure de « push » ; une ligne changée ou retirée est une rupture, et demande une version majeure.

	Scénario: Ce que « push » promet à un mode d'envoi, dans Machin cast et dans Machin interface
		Alors le contrat « machincast_push.api » est :
			| nom                    | forme                                                                                                           |
			| POINT                  | 'push.transports'                                                                                               |
			| Address                | class()                                                                                                         |
			| Address.host           | str                                                                                                             |
			| Address.port           | int                                                                                                             |
			| Address.path           | str                                                                                                             |
			| Deposit                | class(Transport)                                                                                                |
			| Deposit.place          | (self, destination: Destination, documents: Sequence[Rendered]) -> str                                          |
			| Deposit.attempt        | (self, destination: Destination, documents: Sequence[Rendered]) -> Outcome                                      |
			| Deposit.refusal        | (self, destination: Destination, filename: str) -> str                                                          |
			| Destination            | class()                                                                                                         |
			| Destination.name       | str                                                                                                             |
			| Destination.label      | str = ''                                                                                                        |
			| Destination.transport  | str = DEFAULT_TRANSPORT                                                                                         |
			| Destination.url        | str = ''                                                                                                        |
			| Destination.attempts   | int = DEFAULT_ATTEMPTS                                                                                          |
			| Destination.delay      | float = DEFAULT_DELAY                                                                                           |
			| Destination.settings   | Mapping[str, Any] = field(default_factory=dict)                                                                 |
			| Destination.secrets    | Mapping[str, Any] = field(default_factory=dict, repr=False)                                                     |
			| Destination.has_secret | bool = False                                                                                                    |
			| Destination.kept       | Mapping[str, Any] = field(default_factory=dict, compare=False)                                                  |
			| Destination.revision   | str = field(default='', compare=False)                                                                          |
			| Destination.display    | (self) -> str                                                                                                   |
			| Destination.setting    | (self, name: str) -> str                                                                                        |
			| Destination.secret     | (self, name: str) -> str                                                                                        |
			| Destination.option     | (self, key: str, default: T) -> T                                                                               |
			| Destination.hidden     | (self, key: str) -> str                                                                                         |
			| File                   | class()                                                                                                         |
			| File.filename          | str                                                                                                             |
			| File.content_type      | str                                                                                                             |
			| File.content           | bytes                                                                                                           |
			| File.description       | str = ''                                                                                                        |
			| Message                | class()                                                                                                         |
			| Message.text           | str                                                                                                             |
			| Message.images         | tuple[File, ...] = ()                                                                                           |
			| Message.attachments    | tuple[File, ...] = ()                                                                                           |
			| Message.subject        | str = field(default='', compare=False)                                                                          |
			| Message.empty          | (self) -> bool                                                                                                  |
			| Messenger              | class(Transport)                                                                                                |
			| Messenger.message      | True                                                                                                            |
			| Messenger.send         | (self, destination: Destination, message: Message) -> str                                                       |
			| Messenger.attempt      | (self, destination: Destination, documents: Sequence[Rendered]) -> Outcome                                      |
			| Outcome                | class()                                                                                                         |
			| Outcome.success        | bool                                                                                                            |
			| Outcome.status         | int \| None = None                                                                                              |
			| Outcome.reason         | str = ''                                                                                                        |
			| Outcome.attempts       | int = 1                                                                                                         |
			| Outcome.answer         | Mapping[str, str] = field(default_factory=dict)                                                                 |
			| Outcome.body           | bytes = field(default=b'', repr=False)                                                                          |
			| Refused                | class(Exception)                                                                                                |
			| Rendered               | class()                                                                                                         |
			| Rendered.filename      | str                                                                                                             |
			| Rendered.content_type  | str                                                                                                             |
			| Rendered.content       | bytes                                                                                                           |
			| Social                 | class(Messenger)                                                                                                |
			| Social.__init__        | (self, clock: Callable[[], float]=time.monotonic) -> None                                                       |
			| Social.publish         | (self, destination: Destination, message: Message) -> None                                                      |
			| Social.check           | (self, destination: Destination) -> str                                                                         |
			| Social.send            | (self, destination: Destination, message: Message) -> str                                                       |
			| Social.trial           | (self, destination: Destination, documents: Sequence[Rendered]) -> Outcome                                      |
			| Social.refusal         | (self, destination: Destination, filename: str) -> str                                                          |
			| Transport              | class(Protocol)                                                                                                 |
			| Transport.name         | str                                                                                                             |
			| Transport.message      | bool = False                                                                                                    |
			| Transport.label        | (self) -> str                                                                                                   |
			| Transport.attempt      | (self, destination: Destination, documents: Sequence[Rendered]) -> Outcome                                      |
			| Transport.panel        | (self, editor: 'Editor') -> 'Panel'                                                                             |
			| Transport.trial        | (self, destination: Destination, documents: Sequence[Rendered]) -> Outcome                                      |
			| Transport.refusal      | (self, destination: Destination, filename: str) -> str                                                          |
			| Transport.advice       | (self, destination: Destination, outcome: Outcome) -> str                                                       |
			| Transport.notice       | (self, destinations: Sequence[Destination]) -> str                                                              |
			| Web                    | class(Protocol)                                                                                                 |
			| accepted               | (outcome: Outcome) -> dict[str, Any]                                                                            |
			| address_of             | (url: str, example: str, port: int) -> Address                                                                  |
			| ask                    | (web: Web, url: str, headers: Mapping[str, str], value: Any=None) -> dict[str, Any]                             |
			| delivered              | (recipients: Sequence[str], refused: Mapping[str, str]) -> str                                                  |
			| farewell               | (destination: Destination) -> str                                                                               |
			| post                   | (url: str, body: bytes \| None, headers: dict[str, str], method: str='POST', timeout: float=TIMEOUT) -> Outcome |
			| recipients_of          | (text: str) -> list[str]                                                                                        |
			| shortened              | (text: str, longest: int) -> str                                                                                |
			| suffix                 | (filename: str) -> str                                                                                          |

	Scénario: Ce que « push » promet aux champs d'un mode d'envoi, dans Machin interface
		Alors le contrat « machincast_push.api_panel » est :
			| nom                  | forme                                                                                                     |
			| Editor               | class(Protocol)                                                                                           |
			| Editor.widget        | (self) -> QWidget                                                                                         |
			| Editor.current_name  | (self) -> str                                                                                             |
			| Editor.save          | (self) -> bool                                                                                            |
			| Editor.keeps_secrets | (self) -> bool                                                                                            |
			| Editor.tell          | (self, text: str) -> None                                                                                 |
			| Editor.notify        | (self, text: str, *, failure: bool) -> None                                                               |
			| Field                | class()                                                                                                   |
			| Field.key            | str                                                                                                       |
			| Field.label          | str                                                                                                       |
			| Field.default        | str \| int \| bool = ''                                                                                   |
			| Field.hint           | str = ''                                                                                                  |
			| Field.secret         | bool = False                                                                                              |
			| Field.choices        | Sequence[tuple[str, str]] = ()                                                                            |
			| Field.suffix         | str = ''                                                                                                  |
			| Field.largest        | int = 65535                                                                                               |
			| Field.widget         | (self, parent: QWidget) -> QWidget                                                                        |
			| FormPanel            | class(Panel)                                                                                              |
			| FormPanel.__init__   | (self, editor: Editor, mode: str, fields: Sequence[Field], *, address_hint: str='', note: str='') -> None |
			| FormPanel.fill       | (self, destination: Destination) -> None                                                                  |
			| FormPanel.settings   | (self) -> dict[str, Any]                                                                                  |
			| FormPanel.secrets    | (self, stored: Destination) -> dict[str, Any]                                                             |
			| NotePanel            | class(Panel)                                                                                              |
			| NotePanel.__init__   | (self, editor: Editor, name: str, text: Callable[[], str]) -> None                                        |
			| NotePanel.fill       | (self, destination: Destination) -> None                                                                  |
			| Panel                | class(QObject)                                                                                            |
			| Panel.changed        | Signal()                                                                                                  |
			| Panel.arranged       | Signal()                                                                                                  |
			| Panel.addressed      | False                                                                                                     |
			| Panel.address_hint   | 'https://…'                                                                                               |
			| Panel.__init__       | (self, editor: Editor) -> None                                                                            |
			| Panel.shows          | (self, field: QWidget) -> bool                                                                            |
			| Panel.fill           | (self, destination: Destination) -> None                                                                  |
			| Panel.settings       | (self) -> dict[str, Any]                                                                                  |
			| Panel.secrets        | (self, stored: Destination) -> dict[str, Any]                                                             |
			| contact_field        | () -> Field                                                                                               |
			| gap_field            | (minutes: int) -> Field                                                                                   |

	Scénario: Machin cast charge un mode d'envoi sans charger Qt
		Alors importer « machincast_push.api » ne charge pas « PySide6 »
