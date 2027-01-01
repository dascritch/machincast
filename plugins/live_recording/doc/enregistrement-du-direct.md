# Enregistrer le direct

Le plugin « Enregistrement du direct » garde une trace de ce que donnent vos feeds et vos entrées audio pendant qu'ils sont à l'antenne.
Le son vient de la source elle-même : il n'a ni les fondus, ni le gain, ni les effets de la diffusion, et se remonte ou se rediffuse sans les subir deux fois.

L'administrateur du poste l'active dans les **Paramètres du service…**, onglet « Plugins », puis relance la diffusion.

## Choisir ce qui s'enregistre

![Les sources à enregistrer, le répertoire et le format](../illustrations/screen-settings.png)

Menu **Plugins**, **Enregistrement du direct** :

1. **Sources à enregistrer** : cocher chaque feed ou entrée audio. Au départ, rien n'est coché.
2. **Répertoire** : celui où écrire les enregistrements. Le service de diffusion doit avoir le droit d'y écrire ; la fenêtre le vérifie. Ce ne peut pas être le répertoire d'une banque.
3. **Format** : FLAC, sans perte, pour un montage ; Ogg Vorbis ou MP3, plus petits, avec leur **Qualité**.
4. **Taille estimée** : celle d'une heure, à côté de la place libre.
5. **Enregistrer** : le prochain passage à l'antenne en tient compte.

## Ce qui s'écrit

Chaque passage à l'antenne fait un nouveau fichier, à son heure et à son titre : `2026-10-20 20h00m00 Direct studio.flac`.
L'enregistrement commence quand la source prend l'antenne, et finit quand elle la quitte.

- Pendant l'enregistrement, le nom finit par `.partiel`. Un fichier qui le garde a été coupé, par une panne de courant par exemple : retirez `.partiel` de son nom pour l'écouter.
- Une source qui tombe finit son fichier. MachinCast essaie de la rouvrir toutes les 5 secondes, et reprend dans un autre fichier.
- MachinCast ne remplace et n'efface jamais un enregistrement : surveillez la place, et rangez-les vous-même.
- Pour rediffuser un enregistrement, copiez-le dans le répertoire d'une banque.

## Limites

- C'est une seconde écoute de la source : un feed qui n'accepte qu'un auditeur ne s'enregistre pas.
- Un feed protégé par un mot de passe ne s'enregistre pas non plus : sa ligne est grisée.
- Avec ALSA, une entrée audio que la diffusion capte déjà est souvent occupée ; avec PipeWire ou PulseAudio, elle se partage.
- Un stream ajouté sans feed ne s'enregistre pas : créez-lui un feed.

Un enregistrement impossible est un incident, « recording failed », dans l'onglet **Incidents**, avec sa raison.
