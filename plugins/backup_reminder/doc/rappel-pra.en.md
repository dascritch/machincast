# Backup reminder

A disaster recovery plan says how to get back on air after a breakdown, a theft or a fire.
To reinstall MachinCast on another computer, you need three things, kept elsewhere than on the first one:

- an export of the **database**: the sounds, the banks, the events;
- an export of the **parameters**, the file `machincast.toml`;
- your **sound files**.

The « Backup reminder » plugin reminds you to redo them.
It copies nothing itself.

## The banner

An orange banner appears above the tabs when the last export of the database or of the parameters is 30 days old or more, or was never done.
It says which one to redo, and with which entry of the **Maintenance** menu:

- **Export the database…**;
- **Export the parameters file…**

The banner disappears as soon as the exports are redone.
An export run from the command line, with `Machin backup-db`, counts too.

Then copy these files, and your sounds, to a medium that you keep outside the studio.
The plugin cannot know whether this copy is done: it only knows about the exports.

**Remind me later** hides the banner for 30 days, even if you restart the interface.

## Setting the delays

**Plugins → Backup reminder…** menu: the window tells the date of the last export of the database and of the parameters.

- **Remind after**: the age at which an export is to be redone.
- **“Remind me later” waits**: how long this button silences the banner.

Both go from 30 to 90 days.
