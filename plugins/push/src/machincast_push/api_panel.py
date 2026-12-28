"""Le contrat de « push » pour les champs d'un mode d'envoi, dans l'onglet « Destinations » : la partie Qt de
machincast_push.api, que seul Machin interface charge (https://github.com/dascritch/machincast/issues/1138).

- Panel : les champs à écrire ; ses lignes sont dans rows, chacune son étiquette et son champ ;
- Editor : ce que la fenêtre leur prête, sans rien de la base ni de la clé des secrets.
"""

from machincast_push.panel import Editor, Panel

__all__ = ["Editor", "Panel"]
