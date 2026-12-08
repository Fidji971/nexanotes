# RAPPORT DevSecOps · NexaNotes

Nom(s) : Fidji Pierre
Dépôt GitHub : https://github.com/Fidji971/nexanotes

## Jour 1 · Pipeline CI, SAST et secrets
- Lien de la première exécution verte :
- Capture de la protection de branche (ruleset `protect-main` : actif, liste de contournement vide, cible `main`) :
  ![Ruleset protect-main actif sur main](docs/captures/tp1-protection-main.png)
- Preuve du refus de push direct sur `main` (erreur GH013 : PR obligatoire et 3 status checks attendus) :
  ![Push direct refusé](docs/captures/tp1-push-direct-refuse.png)
- Findings Semgrep (règle, fichier:ligne, décision, justification) :

  Premier passage sur la PR #2 : job `sast` en échec, 4 résultats bloquants (sévérité ERROR).

  | Règle | Fichier:ligne | Gravité | Décision | Justification |
  |---|---|---|---|---|
  | `sqli-string-concat` (règle maison) | `app/routes.py:52` | ERROR | Corriger | Le paramètre `q` est concaténé dans la requête SQL. La charge `x' OR 1=1 --` renvoie toutes les notes. Correction : requête paramétrée (`LIKE ?`). |
  | `unsafe-yaml-load` (règle maison) | `app/routes.py:61` | ERROR | Corriger | `yaml.Loader` instancie des objets Python arbitraires (tag `!!python/object/apply`), ce qui permet une exécution de code à l'import. Correction : `yaml.safe_load` et réponse 400 si le YAML est invalide. |
  | À compléter (règle `p/python`, onglet Security › Code scanning) | `app/routes.py:…` | ERROR | Corriger | Doublon probable de la ligne SQLi ci-dessus, détecté par le ruleset public. |
  | À compléter (règle `p/python`, onglet Security › Code scanning) | `app/routes.py:…` | ERROR | Corriger | Doublon probable de la ligne YAML ci-dessus, détecté par le ruleset public. |

  Remarque : la charge de l'énoncé `x' OR '1'='1` n'exploite pas cette requête. Le `%'` final donne `'1'='1%'`, qui est faux. Le test de non-régression vérifie donc aussi `x' OR 1=1 --`, et il échoue bien sur l'ancien code.

- Findings Gitleaks (règle, fichier, décision, justification) :

  | Règle | Fichier:ligne | Commit | Décision | Justification |
  |---|---|---|---|---|
  | `generic-api-key` | `app/config.py:8` (`PAPERVAULT_API_KEY`) | `427c099` | Corriger et déclarer une exception | 1. Clé révoquée chez le fournisseur (étape simulée). 2. Le code la lit désormais depuis la variable d'environnement `PAPERVAULT_API_KEY`. 3. La clé reste dans l'historique : l'empreinte est déclarée dans `.gitleaksignore`, avec un commentaire. Réécrire l'historique (git filter-repo) ne servirait à rien une fois la clé révoquée. |

- Preuves du TP 2 (captures dans `docs/captures/`) :
  - Échecs sur la PR #2 avant correction :
    ![Checks de la PR #2 : sast et secrets en échec](docs/captures/tp2-pr2-checks-rouges.png)
    ![Job sast : 4 résultats bloquants, code de sortie 1](docs/captures/tp2-sast-echec.png)
    ![Job secrets : PAPERVAULT_API_KEY détectée dans app/config.py:8](docs/captures/tp2-secrets-echec.png)
  - Pipeline vert après correction (PR #2 fusionnée, commit a2c4aba) :
    ![Checks verts sur la PR #2](docs/captures/tp2-pr2-checks-verts.png)
  - Status checks obligatoires sur main (build-test, sast, secrets, source GitHub Actions) :
    ![Status checks obligatoires](docs/captures/tp2-status-checks-obligatoires.png)

## Jour 2 · Dépendances, image et IaC
- Nombre de CVE HIGH/CRITICAL avant / après (trivy fs, trivy image) :
- Exceptions déclarées (.trivyignore) et justification :
- Contrôles Checkov en échec avant / après, suppressions justifiées :

## Jour 3 · DAST, SBOM et pipeline complet
- Alertes ZAP avant / après :
- SBOM : nombre de composants, dont transitifs ; composant le plus surprenant :
- Branche piège : quel job a arrêté chaque faille ?
- Mini-audit : non-conformités trouvées et corrections proposées :
