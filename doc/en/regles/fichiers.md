# Rules — Files

To read before writing a line that creates, changes, moves or deletes a file.

## Sound files

**Absolute rule** ([#96](https://github.com/dascritch/machincast/issues/96)): MachinCast never deletes a sound file, whatever the changes to its entry in the `sounds` table (`missing`, `disabled`, `expired` or `corrupt` state, location or tags modified, row erased).
It never renames, moves, replaces or writes into it either: sound files are only read.
Deleting a sound means deleting its row in the database, never its file; deleting a bank means deleting its row, never its directories nor what they contain ([#33](https://github.com/dascritch/machincast/issues/33)).

**Only exception** ([#381](https://github.com/dascritch/machincast/issues/381)): at `install.sh --service`, the bank directories and the added files that are in a home directory, which the broadcast service never reads, are moved to `/home/machincast` if the administrator explicitly accepts it, each time (`machincast.personal`).
Each line that moves them carries the comment `sonore déplacé avec accord :` (`protection.CONSENT_MARK`).
Nothing else ever moves a sound.

The protection scenarios check, byte by byte, size and modification date included, that the files of a bank stay intact after each change of their entry, the quick indexing, the full audit, the broadcasting and the simulation.

## Permissions

MachinCast never changes the permissions of a home directory, nor of a system tree (`machincast.access.sensitive_tree`) ([#381](https://github.com/dascritch/machincast/issues/381)); `install.sh` never runs `setfacl`, `chmod` nor `chown`.

## Uninstallation

`install.sh` only removes a directory through `retirer_repertoires` ([#430](https://github.com/dascritch/machincast/issues/430)), which keeps the home directory of the sounds, `/home/machincast`, even empty, and any directory that contains a sound file (`EXTENSIONS_SONORES`, those of `protection.SOUND_EXTENSIONS`, whatever the case); it says which ones it keeps.

## Files written by MachinCast

- No program deletes, renames or replaces a file, except the files that MachinCast creates itself (state socket, temporary files of the outputs, start file of `Machin dev`).
	Each of these lines carries, on the line or the one above, the comment `fichier de MachinCast :` followed by the file concerned.
- A scenario of [`protection.feature`](../../../tests/features/protection.feature) refuses, in `src/`, `bin/Machin` and `install.sh`, any deletion, renaming or replacement without this justification (`machincast.protection.unjustified`): in Python, `.unlink(`, `.rmdir(`, `.rename(`, `os.remove`, `os.unlink`, `os.rmdir`, `os.removedirs`, `os.rename`, `os.renames`, `os.replace`, `shutil.rmtree` and `shutil.move`; in bash, `rm`, `rmdir`, `mv`, `unlink` and `shred`.
	`Path.replace` cannot be told apart from `str.replace`: it is forbidden, `os.replace` is written with the justification.
- **Created files** ([#652](https://github.com/dascritch/machincast/issues/652)): MachinCast only modifies, replaces or erases the files of its list, `fichiers-machincast.txt`, next to the configuration (`machincast.created_files`).
	A configuration, settings or data file to back up is written through `created_files.write_text`, or through `created_files.check` before and `created_files.record` after; it is erased through `created_files.delete`.
	The logs and the run-time files (sockets, PIDs, crash reports, temporary files) do not go into it.
	The disk cache of the waveforms (`WaveformCache`, [#945](https://github.com/dascritch/machincast/issues/945)) is not in this list either: measurements that can be recomputed, under `$XDG_CACHE_HOME`, that its size limit bounds and that it trims itself.
	`install.sh` goes through `verifier_le_fichier`, `inscrire` and `desinscrire`.
	The tests put their list in their directory (`created_files_list` fixture, `MACHINCAST_CREATED_FILES` variable for the binaries they launch), never next to a configuration of the repository.
- Every file written by MachinCast first goes through `machincast.protection.check_writing`, which raises `ProtectedSoundFile` for a path with the extension of a sound file (`SOUND_EXTENSIONS`, those that the indexer records).
	The configuration also refuses these paths for `outputs.*` and `player.state_socket`.
