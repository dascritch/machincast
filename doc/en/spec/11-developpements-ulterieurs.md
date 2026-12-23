# 11. Future developments

| Subject | Content | Reason for postponement |
| --- | --- | --- |
| Multi-bank anomaly | Report as a non-blocking anomaly a sound present in several banks. | Non-blocking. |
| Processing of the sound at the on-air output | After the mix: normalisation, compression, limiting ([#647](https://github.com/dascritch/machincast/issues/647)). The level of each file is already normalised by the `loudness_normalization` plugin ([#43](https://github.com/dascritch/machincast/issues/43)). | A hardware dynamics compressor is already plugged in before the on-air feeds. |
| SACEM declarations | ISRC, label, composer on the sounds. | Waiting for the legal team: the radio falls under a specific category with its own agreement with the SACEM. |
| Quotas | « Francophone » and « new release » properties, assignable at the level of the sound or of the bank. The « new release » will have a maximum duration per sound, counted from its indexing. | The radio has specific agreements on the quotas. |
| Nested sequences | A sequence that contains another, with a refusal of the cyclic calls. | Set aside with the sequences ([#99](https://github.com/dascritch/machincast/issues/99)): a sequence only contains sounds and banks. |
