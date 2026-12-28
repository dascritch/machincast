"""Le contrat de « push » pour les champs d'un mode d'envoi, dans l'onglet « Destinations » : la partie Qt de
machincast_push.api, que seul Machin interface charge (https://github.com/dascritch/machincast/issues/1138).

- Field, FormPanel : des champs à déclarer, avec gap_field, l'intervalle entre deux messages, et contact_field, la
  personne qui désinscrit un destinataire ; NotePanel, une phrase seule ;
- Panel : des champs à écrire ; ses lignes sont dans rows, chacune son étiquette et son champ ;
- Editor : ce que la fenêtre leur prête, sans rien de la base ni de la clé des secrets.
"""

from machincast_push.panel import Editor, Field, FormPanel, NotePanel, Panel, contact_field, gap_field

__all__ = ["Editor", "Field", "FormPanel", "NotePanel", "Panel", "contact_field", "gap_field"]
