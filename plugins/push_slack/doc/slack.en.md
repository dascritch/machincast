# Writing in a Slack channel

The « Slack for Push » plugin adds a sending mode to [Push](../../push/doc/push.en.md), **Slack**.
It writes in a channel of the team: a broadcast incident, the show that starts, or a change of the grid.
The destinations, the publications and their templates are set in the window of Push.

The administrator of the computer enables it in the **Broadcast service settings…**, “Plugins” tab; ticking it also ticks “Push”.

## Creating the webhook

A webhook is an address through which a program writes in a channel, and in that one only.
Someone who can add an application to the Slack workspace of the radio creates it:

1. Open <https://api.slack.com/apps>, and create an application: **Create New App**, give it a name, `MachinCast` for instance, and choose the workspace of the radio.
2. In its settings, **Incoming Webhooks**, then turn on **Activate Incoming Webhooks**.
3. **Add New Webhook to Workspace**, choose the channel, then **Authorize**. For a private channel, you must already be one of its members.
4. Copy the address, under **Webhook URLs for Your Workspace**: `https://hooks.slack.com/services/…`.

⚠ This address is a secret: whoever has it writes in the channel in place of the radio.
Do not put it in an e-mail, nor in a public page.

To write in two channels, create two webhooks, and a destination for each.

## Setting the destination

![The destination, in the window of Push](../illustrations/screen-destination.en.png)

1. Create the destination, then choose **Sending mode**: **Slack**.
2. **Address of the webhook**: the one Slack gave. It is stored encrypted, and hidden.
3. **Test the destination**: “A trial from MachinCast: its messages will come in this channel.” really arrives there. Then **Save**.

The name and the picture that sign the messages are those of the application, in Slack.

To be warned of an incident, create a publication with the trigger **At each incident**, ticked towards this destination.
The message has no subject: only add the document **Incidents, the text of the message**.

## What is sent

The `.txt` documents make the text, as it is written: no bold, no italics, no mention of a person or of the channel.
An image or an attachment does not leave: the publication is not saved, and says which document is the cause.
A message leaves when the content changes, never when the broadcast starts ([Push](../../push/doc/push.en.md)).

## If nothing arrives

**Test the destination** says why:

| What the trial says | What to do |
| --- | --- |
| this webhook no longer exists | It was deleted, or Slack withdrew it because the address was public: create another one, and change the **Address of the webhook**. |
| the channel is archived | Open it again in Slack, or create a webhook to another channel. |
| an administrator of Slack forbids it | Ask that person to allow the application. |
| this address does not answer as a webhook | It is the address of a page, and not that of the webhook: copy it again from Slack. |

## A team chat other than Slack

The sending mode only asks the address to receive `{"text": "…"}` and to answer `ok`, like Slack.
Mattermost, for instance, announces [compatible incoming webhooks](https://developers.mattermost.com/integrate/webhooks/incoming/): give its address in place of that of Slack.
It formats the text: a file name can lose its `_` there.
