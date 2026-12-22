# Help on the API tab

![The API tab, its elements numbered as below](../../captures/aide/api.png)

The API tab manages the accounts that can connect to the intranet and to the API.
The numbers refer to the picture; **Help → Contextual help**, or <kbd>F1</kbd>, gives each of these helps as a tooltip, on the element itself.

1. **Accounts**<!-- users -->: each account, its role, its state, `active` or `disabled`, and its creation date; the actions that follow act on the chosen account.
2. **➕ New user…**<!-- new_user -->: asks for a name, a password of at least 12 characters, its confirmation and a role; the name only takes letters without accents, digits, dot, hyphen and underscore.
3. **Role**<!-- role -->: `consult` gives the intranet and the API in reading; `API actions` the same, and pressing the buttons of the [cartwall](../../../../plugins/cartwall/doc/cartouchier.en.md); the change applies at once.
4. **Change the password…**<!-- change_password -->: a new password, confirmed; the old one is not asked, and there is no other recovery. All the sessions of the account end: this is what to do when a password has leaked.
5. **Disable**<!-- disable -->: the account no longer connects, and all its sessions end; the button becomes **Enable**, which revives none of them.
6. **❌ Delete…**<!-- delete -->: deletes the account, after confirmation; its sessions end.
7. **Sessions**<!-- sessions -->: those of the chosen account, the most recent first: `to validate` at the desk, `valid` until its limit, or `invalid`; opened by the `intranet` login page, or generated at the `desk`; with the address and the browser of the remote computer.
8. **➕ New API session…**<!-- new_session -->: a session valid at once, for a tool that reads the API; its token is shown only once.
9. **Invalidate the session**<!-- invalidate_session -->: the chosen session no longer serves.
10. **Authentication app…**<!-- authenticator -->: a new key for the authentication app of the account, the second factor of the intranet; the window shows it only once, in groups of four characters, with its `otpauth://` address; **Save** keeps it, and the **Authentication app** column says `set`.
11. **Remove the authentication app**<!-- remove_authenticator -->: the account no longer has a key; if the second factor is the authentication app, it no longer connects until it has a new one.
12. **Forget its browsers**<!-- forget_browsers -->: the **Known browsers** column counts the browsers that already went through the first connection of the account; forgetting them makes it go through the first connection again, from any browser. Changing its password or disabling it forgets them too.

A remote connection to validate shows above the tabs, in an orange banner: the account, the address, the browser and the time limit; **Accept** lets it in, or shows the 6-digit code to give, according to the validation set in the [Intranet page](../prise-en-main.md#intranet-page); **Refuse** closes it.

To go further: [Intranet accounts](../../administration/configuration.md#intranet-accounts).
