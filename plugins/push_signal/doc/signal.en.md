# Sending a Signal message

The « Signal for Push » plugin adds a sending mode to [Push](../../push/doc/push.en.md), **Signal**.
It sends a message to people, or to a group: the show that starts, or a change of the grid.
The destinations, the publications and their templates are set in the window of Push.

The administrator of the computer enables it in the **Broadcast service settings…**, “Plugins” tab; ticking it also ticks “Push”.

## Installing the gateway

Signal offers no door to programs.
The messages therefore go through a gateway, `signal-cli-rest-api`, a free software that is not made by Signal, and that the administrator installs on the computer or next to it:

```bash
sudo apt install docker.io
sudo docker run --detach --name signal --restart always --publish 127.0.0.1:8080:8080 \
	--volume /srv/signal:/home/.local/share/signal-cli --env MODE=native bbernhard/signal-cli-rest-api
```

It needs a number that is not that of a phone of the team, or to be one more device of an existing account.
For one more device: open `http://127.0.0.1:8080/v1/qrcodelink?device_name=machincast` on the computer, then, on the phone of the account, Signal, **Settings**, **Linked devices**, and scan the code.

⚠ The gateway asks for no password: whoever reaches it writes in the name of the station.
`127.0.0.1` keeps it for the computer; never open it to the network.

## Setting the destination

1. Create the destination, then choose **Sending mode**: **Signal**.
2. **Address**: that of the gateway, `http://127.0.0.1:8080` if the field is empty.
3. **Number that sends**: that of the gateway, with its country, `+33639981234`.
4. **Recipients**: numbers, or groups, separated by commas. A group is written `group.…`, as given by `http://127.0.0.1:8080/v1/groups/+33639981234`.
5. **Test the destination**: the test really leaves, to all the recipients. Then **Save**.

## What leaves

The `.txt` documents make the text, the others, images and calendars included, attachments.
A message leaves when the content changes, never when the broadcast starts.

A recipient that is not on Signal does not stop the others: the test names it, with the reason.
