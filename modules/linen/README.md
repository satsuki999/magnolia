# LINEN

Contrôle de coordonnées bancaires et lecture de relevés. Bibliothèque Python sans dépendance, sans réseau et sans accès à la base.

| Fonction | Rôle |
|---|---|
| `parse_iban(texte)` | Pays, longueur, structure et clé de contrôle. Clé RIB vérifiée pour la France et Monaco. |
| `parse_bic(texte)` | Format, pays, agence, code de test. |
| `parse_camt053(octets)` | Relevés ISO 20022 camt.053 : soldes, écritures, contrepartie, écart entre soldes et écritures. |

Une entrée refusée lève `LinenError`, avec un `code` stable (`iban.checksum`, `camt053.doctype`…) et un message en français qui ne contient pas de numéro de compte. Pour les journaux, utiliser `Iban.masked`.

## Limites

- Un IBAN ou un BIC valide est **bien formé**. Rien ne prouve que le compte existe, ni à qui il appartient.
- Les clés nationales hors France et Monaco ne sont pas vérifiées (`national_key_checked` vaut `False`).
- `Statement.difference` détecte une écriture manquante ou modifiée, pas un relevé falsifié de façon cohérente.
- Seul camt.053 est lu, jusqu'à 10 Mo. MT940, CSV, OFX et PDF ne sont pas pris en charge.
- Aucune route API, aucun écran et aucune proposition vers ROOTS pour l'instant.

## Vérifier

Depuis `modules/linen/` :

```powershell
..\..\.venv\Scripts\python.exe -m pytest
..\..\.venv\Scripts\python.exe -m ruff check .
```
