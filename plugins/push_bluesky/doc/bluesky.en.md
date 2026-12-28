# Publishing on Bluesky

The « Bluesky for Push » plugin adds a sending mode to [Push](../../push/doc/push.en.md), **Bluesky**.
It publishes a message on the account of the station, for instance at each show that starts.
The destinations, the publications and their templates are set in the window of Push.

The administrator of the computer enables it in the **Broadcast service settings…**, “Plugins” tab; ticking it also ticks “Push”.

## Setting the destination

1. In Bluesky, logged in to the account of the station: **Settings**, **Privacy and security**, **App passwords**, then create one. It can be removed there at any time, without changing that of the account.
2. Create the destination, then choose **Sending mode**: **Bluesky**.
3. **Account**: its name, `radio.bsky.social`. **Address** stays empty, except for an account hosted elsewhere than at Bluesky.
4. **App password**: that of step 1, never that of the account.
5. **At most one message per**: 30 minutes by default. A change that comes earlier is not published; 0 publishes everything.
6. **Test the destination**: the test checks the account, and **publishes nothing**. Then **Save**.

## Writing the message

In the publication, **➕ Add a document…**, **Show on air, in a message**, then adapt the text, for instance:

```text
{% if event(0).name != "Night" %}📻 On air: {{ event(0).name }}
https://radio.example/live #radio{% endif %}
```

- The addresses and the hashtags can be clicked.
- 300 characters at most: a longer message is cut after a word, with “…”.
- Up to 4 images, `.jpg`, `.png` or `.webp`, of 2 MB at most each. For people who do not see them, a document of the same name, `poster.txt` for `poster.jpg`, gives the description.
- A template that renders nothing publishes nothing: here, “Night” is not announced.

## When it leaves

A message leaves when the text changes, never when the broadcast starts.
⚠ The **Send again** button of the publication really publishes; **Test the sending** publishes nothing.
