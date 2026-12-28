# Sending the documents by e-mail

The « E-mail for Push » plugin adds a sending mode to [Push](../../push/doc/push.en.md), **E-mail**.
All the documents of a publication make a single e-mail: the grid to the programmers at each change, or the show that starts to a team.
The destinations, the publications and their templates are set in the window of Push.

The administrator of the computer enables it in the **Broadcast service settings…**, “Plugins” tab; ticking it also ticks “Push”.

## Setting the destination

1. Create the destination, then choose **Sending mode**: **E-mail**.
2. **Sending server (SMTP)**, **Port** and **Encryption**: those given by the host of the addresses, most often 587 and STARTTLS, or 465 and TLS.
3. **Username** and **Password** of the account that sends. Some hosts ask for an “app password”, to create on their site.
4. **Sender**: the address of the station, `Radio <antenna@radio.example>`.
5. **Recipients**: one address, or several, separated by commas. They do not see each other.
6. **Contact to unsubscribe**: a person of the station, with their address or their number. Nothing leaves without it ([Unsubscribing a person](#unsubscribing-a-person)).
7. **Subject**, if the publication does not give one.
8. **Test the destination**: the test really leaves, to all the recipients. Then **Save**.

## Writing the e-mail

| Document | In the e-mail |
| --- | --- |
| `subject.txt` | The subject, from a template: `On air: {{ event(0).name }}`. |
| Another `.txt` | The text. |
| The first `.html` | The formatted version, which most mail programs show. |
| An image, an `.ics` calendar, any other file | An attachment. |

Without any text, the e-mail points to its attached files.

## Unsubscribing a person

The GDPR lets a person object to these messages.
Each e-mail therefore ends with a sentence that tells them whom to ask: “To stop receiving these messages, ask Claire Martin, claire@radio.example.”
All the recipients see this contact: choose an address that someone reads.

To unsubscribe a person, remove their address from the **Recipients** field, then **Save**: they do not receive the next e-mail.

## When it leaves

An e-mail leaves when the content of the publication changes, never when the broadcast starts.
⚠ A publication that uses `title(0)` would send an e-mail at each track: keep to the show, `event(0)`, or to the grid.

A recipient that the server refuses does not stop the others: the test names it, with the reason.
