"""Un serveur d'envoi d'e-mails, dans un fil, sur 127.0.0.1 : de quoi vérifier l'adaptateur de « push_email » sans réseau. Il
parle le SMTP dont smtplib se sert, sans chiffrement."""

import base64
import socketserver
import threading


class MailServer(socketserver.ThreadingTCPServer):
	allow_reuse_address = True
	daemon_threads = True

	def __init__(self) -> None:
		super().__init__(("127.0.0.1", 0), _Conversation)
		self.received: list[tuple[list[str], bytes]] = []
		"""Chaque message, avec les destinataires acceptés."""
		threading.Thread(target=self.serve_forever, daemon=True).start()

	@property
	def port(self) -> int:
		return int(self.server_address[1])

	def stop(self) -> None:
		self.shutdown()
		self.server_close()


class _Conversation(socketserver.StreamRequestHandler):
	server: MailServer

	def say(self, line: str) -> None:
		self.wfile.write(line.encode() + b"\r\n")

	def handle(self) -> None:
		self.say("220 essai")
		self.recipients: list[str] = []
		while (line := self.rfile.readline()) != b"":
			verb, _space, rest = line.decode().strip().partition(" ")
			if verb.upper() == "QUIT":
				self.say("221 au revoir")
				return
			self.answer(verb.upper(), rest)

	def answer(self, verb: str, rest: str) -> None:
		match verb:
			case "EHLO":
				self.say("250-essai")
				self.say("250 AUTH PLAIN")
			case "AUTH":
				_name, _user, password = base64.b64decode(rest.split()[1]).split(b"\0")
				self.say({b"secret": "235 bienvenue"}.get(password, "535 non"))
			case "RCPT":
				address = rest.partition("<")[2].partition(">")[0]
				if address.startswith("inconnu"):
					self.say("550 inconnu")
				else:
					self.recipients.append(address)
					self.say("250 oui")
			case "DATA":
				self.say("354 je note")
				content = b""
				while (line := self.rfile.readline()) != b".\r\n":
					content += line
				self.server.received.append((self.recipients, content))
				self.say("250 parti")
			case _:
				self.say("250 oui")
