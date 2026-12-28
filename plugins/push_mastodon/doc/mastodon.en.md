# Publishing on Mastodon

The « Mastodon for Push » plugin adds a sending mode to [Push](../../push/doc/push.en.md), **Mastodon**.
It publishes a message on the account of the station, for instance at each show that starts.
The destinations, the publications and their templates are set in the window of Push.

The administrator of the computer enables it in the **Broadcast service settings…**, “Plugins” tab; ticking it also ticks “Push”.

## Setting the destination

1. On the server of the account, logged in: **Preferences**, **Development**, **New application**. Name it “MachinCast”, keep only the scopes `write:statuses`, `write:media` and `read:accounts`, submit, then open the application and copy its **access token**.
2. Create the destination, then choose **Sending mode**: **Mastodon**.
3. **Address**: that of the server of the account, `https://mastodon.example`.
4. **Access token**: that of step 1.
5. **Visibility**: **Public**; **Quiet public**, visible on the account and by its followers, without going to the public timelines; or **Followers only**.
6. **At most one message per**: 30 minutes by default. A change that comes earlier is not published; 0 publishes everything.
7. **Test the destination**: the test checks the account, and **publishes nothing**. Then **Save**.

Many servers have rules for the accounts that publish by themselves: read them, tick **This is an automated account** in the profile if it does nothing else, and then prefer **Quiet public**.

## Writing the message

In the publication, **➕ Add a document…**, **Show on air, in a message**, then adapt the text, for instance:

```text
{% if event(0).name != "Night" %}📻 On air: {{ event(0).name }}
https://radio.example/live #radio{% endif %}
```

- The length is that of the server, most often 500 characters: a longer message is cut after a word, with “…”.
- Up to 4 images, `.jpg`, `.png` or `.webp`. For people who do not see them, a document of the same name, `poster.txt` for `poster.jpg`, gives the description.
- A template that renders nothing publishes nothing: here, “Night” is not announced.

## When it leaves

A message leaves when the text changes, never when the broadcast starts.
⚠ The **Send again** button of the publication really publishes; **Test the sending** publishes nothing.
