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

  Mesure « avant » sur la PR #4 (Trivy 0.69.3, options `--severity CRITICAL,HIGH --ignore-unfixed`) :

  | Scan | Cible | Avant (HIGH / CRITICAL) | Après |
  |---|---|---|---|
  | `sca` (trivy fs) | `requirements.txt` | 6 (5 / 1) | **0** |
  | `image-scan` (trivy image) | Paquets Debian 13.8 (`python:3.12`, puis `python:3.12-slim`) | 161 (159 / 2) | **0** (7 HIGH OpenSSL/zstd après passage à `slim`, puis 0 après `apt-get upgrade`) |
  | `image-scan` (trivy image) | Paquets Python installés dans l'image | 12 (11 / 1) | **0** |
  | `image-scan` (misconfig) | `Dockerfile` | 1 (1 / 0) | **0** (`USER 10001`) |
  | `image-scan` (misconfig) | `infra/main.tf` et `k8s/deployment.yaml` copiés dans l'image | 11 (10 / 1) | **0** (exclus par `.dockerignore`, traités au TP 4) |
  | `image-scan` (secret) | Image | 0 | 0 |

  Détail des dépendances Python :

  | Bibliothèque | CVE | Gravité | Installée | Corrigée | Vue par |
  |---|---|---|---|---|---|
  | flask | CVE-2023-30861 | HIGH | 2.2.2 | 2.3.2, 2.2.5 | fs et image |
  | pyyaml | CVE-2020-14343 | CRITICAL | 5.3.1 | 5.4 | fs et image |
  | werkzeug | CVE-2023-25577 | HIGH | 2.2.2 | 2.2.3 | fs et image |
  | werkzeug | CVE-2024-34069 | HIGH | 2.2.2 | 3.0.3 | fs et image |
  | gunicorn | CVE-2024-1135 | HIGH | 20.0.4 | 22.0.0 | fs et image |
  | gunicorn | CVE-2024-6827 | HIGH | 20.0.4 | 22.0.0 | fs et image |
  | urllib3 (transitive, via requests 2.25.0) | CVE-2025-66418, CVE-2025-66471 | HIGH | 1.26.20 | 2.6.0 | image seulement |
  | urllib3 | CVE-2026-21441 | HIGH | 1.26.20 | 2.6.3 | image seulement |
  | urllib3 | CVE-2026-44431 | HIGH | 1.26.20 | 2.7.0 | image seulement |
  | urllib3 | CVE-2026-97687, CVE-2026-97689 | HIGH | 1.26.20 | 2.8.0 | image seulement |

  Constats :
  - **Le scan `fs` ne voit pas les dépendances transitives.** `requirements.txt` ne liste que les dépendances directes, sans fichier de verrouillage. Les 6 CVE d'urllib3, installé par requests, n'apparaissent que dans le scan de l'image. Le scan de l'image est donc indispensable, et figer les versions transitives (`pip freeze` ou `pip-compile`) rendrait le scan `fs` plus fiable.
  - **Les 161 CVE Debian viennent toutes d'un seul paquet, `linux-libc-dev`** (en-têtes du noyau). Il est présent dans l'image complète `python:3.12` pour la compilation, mais inutile à l'exécution. Passer à `python:3.12-slim` doit le faire disparaître.
  - **`COPY . .` embarque `infra/` et `k8s/` dans l'image.** Leurs erreurs de configuration remontent donc dans `image-scan`. Le `.dockerignore` doit les exclure : ils n'ont rien à faire dans un conteneur applicatif.
  - **Dockerfile :** DS-0002 (HIGH), le conteneur tourne en root.

  Corrections appliquées :
  - **Dépendances** (`requirements.txt`) : flask 3.1.3, werkzeug 3.1.9, pyyaml 6.0.4, requests 2.34.2, gunicorn 27.0.1. pytest : 9 passed. urllib3 était d'abord déclarée explicitement (2.8.0) pour que le scan `fs` la voie. Au TP 4, le `requirements.txt` fourni par l'intervenant a été retenu : urllib3 y redevient transitive (requests 2.34.2 installe la 2.8.0), et seul `image-scan` la contrôle désormais.
  - **Dockerfile** : image `python:3.12-slim`, build multi-étapes (dépendances installées dans `/opt/venv` à l'étape de build), utilisateur `10001` non root (vérifié avec `docker exec nx id`), seul `/app/data` est accessible en écriture, correctifs Debian appliqués (`apt-get upgrade`), socket de contrôle gunicorn désactivé.
  - **`.dockerignore`** : `.git`, `.venv`, `tests/`, `*.db`, `.env`, plus `infra/`, `k8s/` et les autres fichiers hors périmètre.
  - Compromis assumé : `apt-get upgrade` corrige les CVE Debian publiées après la construction de l'image de base, mais deux constructions à des dates différentes ne produisent plus exactement la même image.

  Preuves :
  ![PR #4 : sca et image-scan en échec](docs/captures/tp3-pr4-checks-rouges.png)
  ![PR #4 : tous les checks au vert](docs/captures/tp3-pr4-checks-verts.png)
  - `sca` et `image-scan` ajoutés aux status checks obligatoires du ruleset `protect-main` (5 checks requis) :
  ![Status checks obligatoires : build-test, sast, secrets, sca, image-scan](docs/captures/tp3-status-checks-obligatoires.png)
- Exceptions déclarées (.trivyignore) et justification : aucune exception active, toutes les CVE HIGH/CRITICAL corrigeables ont été corrigées. `.trivyignore` contient, en commentaire, l'exception qui aurait été posée pour CVE-2024-34069 si la migration vers Flask 3 avait été impossible (justification, mesure compensatoire, responsable, ticket, `exp:`), conformément à `SECURITY-POLICY.md`.
- Contrôles Checkov en échec avant / après, suppressions justifiées :

  Mesure « avant » (Checkov 3.4.14, en local) :

  | Dossier | Commande | Avant (échecs / réussis) | Après |
  |---|---|---|---|
  | `infra/` | `checkov -d infra/ --compact` | 12 / 9 | **0** / 25 (3 contrôles écartés dans `.checkov.yaml`) |
  | `k8s/` | `checkov -d k8s/ --framework kubernetes --compact` | 19 / 71 | **0** / 89 (1 contrôle écarté dans `.checkov.yaml`) |

  Échecs `infra/` : groupe de sécurité (CKV_AWS_24 SSH ouvert à 0.0.0.0/0, CKV_AWS_382 sortie totale, CKV_AWS_23 description manquante, CKV2_AWS_5 groupe non rattaché) ; bucket S3 (CKV_AWS_20 ACL public-read, CKV2_AWS_6 pas de blocage de l'accès public, CKV_AWS_145 pas de KMS, CKV_AWS_21 pas de versioning, CKV2_AWS_61 pas de cycle de vie, CKV_AWS_18 pas de journalisation des accès, CKV2_AWS_62 pas de notifications, CKV_AWS_144 pas de réplication inter-régions).

  Échecs `k8s/` (tous sur le Deployment) : conteneur privilégié (CKV_K8S_16), élévation de privilèges (CKV_K8S_20), conteneur root et UID bas (CKV_K8S_23, CKV_K8S_40), système de fichiers en écriture (CKV_K8S_22), capacités non retirées (CKV_K8S_28, CKV_K8S_37), seccomp absent (CKV_K8S_31), securityContext de pod absent (CKV_K8S_29), requests et limits absents (CKV_K8S_10 à 13), sondes absentes (CKV_K8S_8, CKV_K8S_9), image `latest` sans digest (CKV_K8S_14, CKV_K8S_43), jeton de service monté (CKV_K8S_38), pas de NetworkPolicy (CKV2_K8S_6).

  Corrections :
  - **Terraform** (`infra/main.tf`) : SSH limité à la variable `admin_cidr`, description sur chaque règle, sortie limitée à HTTPS (443) ; ACL `public-read` supprimée, blocage de l'accès public, chiffrement KMS (clé avec rotation et politique explicite limitée au compte), versioning, cycle de vie (expiration à 90 jours), journalisation des accès.
  - **Kubernetes** (`k8s/`) : profil *restricted* des Pod Security Standards : `privileged: false`, `allowPrivilegeEscalation: false`, `runAsNonRoot` avec l'UID 10001 (le même que dans le Dockerfile), `readOnlyRootFilesystem` (seuls `/tmp` et `/app/data` sont inscriptibles, via des volumes `emptyDir`), `capabilities.drop: [ALL]`, seccomp `RuntimeDefault`, requests et limits, sondes readiness et liveness sur `/health`, image versionnée `1.0.0`, jeton de compte de service non monté, et `NetworkPolicy` n'autorisant que le port 5000 en entrée.
  - Point d'attention : avec `readOnlyRootFilesystem`, l'application ne pourrait plus écrire sa base SQLite. Un volume dédié a été ajouté sur `/app/data`, sans quoi le pod aurait planté au premier enregistrement.

  Contrôles écartés (`.checkov.yaml`, un contrôle par ligne, avec justification et ticket) :

  | Contrôle | Objet | Justification | Ticket |
  |---|---|---|---|
  | CKV_AWS_144 | Réplication inter-régions S3 | Exports régénérables depuis la base ; versioning et cycle de vie actifs | SEC-101 |
  | CKV2_AWS_62 | Notifications d'événements S3 | Aucun consommateur d'événements ; traçabilité assurée par la journalisation des accès | SEC-102 |
  | CKV2_AWS_5 | Groupe de sécurité non rattaché | Extrait : l'instance d'administration est décrite hors de ce dépôt | SEC-103 |
  | CKV_K8S_43 | Image par digest | Image pas encore publiée, donc sans digest ; tag versionné en attendant | SEC-104 |

  Un contrôle a été **corrigé plutôt qu'écarté** : CKV2_AWS_64 (clé KMS sans politique). Une politique explicite limitée au compte a été ajoutée.

  Preuves :
  ![PR #6 : job iac en échec avant correction](docs/captures/tp4-pr6-iac-rouge.png)
  ![PR #6 : job iac vert après correction](docs/captures/tp4-pr6-checks-verts.png)
  - `iac` ajouté aux status checks obligatoires du ruleset `protect-main` (6 checks requis) :
  ![Status checks obligatoires : build-test, sast, secrets, sca, image-scan, iac](docs/captures/tp4-status-checks-obligatoires.png)

## Jour 3 · DAST, SBOM et pipeline complet
- Alertes ZAP avant / après :

  Mesure « avant » : scan baseline ZAP 2.17.1 sur NexaNotes lancé en conteneur (image durcie du TP 3), `rules.tsv` avec CSP (10038) et clickjacking (10020) en FAIL, option `-I` (seules les règles en FAIL bloquent). Résultat : `FAIL-NEW: 1`, `WARN-NEW: 2`, `PASS: 65`, **code de sortie 1**.

  | Alerte | Règle | Risque | Confiance | Instances | `rules.tsv` | Avant | Après |
  |---|---|---|---|---|---|---|---|
  | Content Security Policy (CSP) Header Not Set | 10038 | Medium | High | 3 | FAIL | **FAIL** | **PASS** |
  | Permissions Policy Header Not Set | 10063 | Low | Medium | 3 | WARN (défaut) | WARN | **PASS** |
  | Storable and Cacheable Content | 10049 | Informational | Medium | 2 | WARN (défaut) | WARN | Devient « Non-Storable Content » (Informational) : effet attendu de `Cache-Control: no-store` |
  | Missing Anti-clickjacking Header | 10020 | Medium | n/a | 0 | FAIL | PASS (voir ci-dessous) | PASS (`X-Frame-Options: DENY` et `frame-ancestors 'none'`) |

  Lecture :
  - **Risque × confiance.** Seule la CSP combine un risque Medium et une confiance High, donc fiable : elle justifie un blocage. Les deux autres sont à confiance Medium et à risque faible : elles restent informatives (WARN), conformément à la matrice des quality gates.
  - **Limite du scan baseline sur une API.** ZAP n'a découvert que 3 URL (`/`, `/robots.txt`, `/sitemap.xml`), toutes en 404 (« spider error … 404 expected 200 »). Le baseline explore en suivant des liens HTML, or NexaNotes est une API JSON sans aucune page. `/notes`, `/notes/search` et `/notes/import` n'ont jamais été visitées. Les alertes portent donc sur les pages d'erreur. Le scan API à partir de `openapi.yaml` (bonus de l'étape 6) lève cette limite.
  - **Clickjacking non détecté** alors que `X-Frame-Options` est absent : la règle 10020 ne s'applique qu'aux réponses affichables dans un cadre, et ZAP n'a vu que des pages d'erreur. Absence d'alerte ne veut pas dire absence de faille : l'en-tête sera ajouté quand même.

  Correction (étape 5) : en-têtes ajoutés à **toutes** les réponses, pages d'erreur comprises, par un `after_request` dans `app/__init__.py` : `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'; form-action 'none'; base-uri 'none'`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Permissions-Policy`, `Cache-Control: no-store`, `Referrer-Policy: no-referrer`. Un test pytest vérifie leur présence sur `/notes` et sur une page 404 (il échoue sans la correction). Flask-Talisman n'a pas été retenu : une dépendance de plus (surface de chaîne d'approvisionnement), et une redirection HTTPS forcée par défaut qui empêcherait le scan sur le runner.

  Mesure « après » (PR #10, commit 37c2e9e) : **job `dast` vert**, plus aucune règle en FAIL, rapport publié en artefact.

  | Alerte du scan « après » | Règle | Risque | Suite donnée |
  |---|---|---|---|
  | CSP: Failure to Define Directive with No Fallback | 10055 | Medium | Nouvelle alerte, révélée par la CSP elle-même : `form-action` et `base-uri` n'héritent pas de `default-src`. Corrigée en les fermant explicitement (`'none'`). |
  | Non-Storable Content | 10049 | Informational | Effet voulu de `Cache-Control: no-store` (les notes sont des données personnelles). Aucune action. |

  Leçons :
  - **Un job vert n'est pas une preuve.** Dans la première version du job (mode observation), ZAP n'avait pas le droit d'écrire son rapport : le job était vert, sans aucun rapport produit. Il a fallu `chmod a+w .`, et vérifier l'artefact plutôt que la couleur du job.
  - **Corriger une alerte en révèle d'autres.** Dès qu'une CSP existe, ZAP en analyse le contenu (règle 10055), ce qu'il ne pouvait pas faire avant.

  Preuves :
  ![PR #10 : dast en échec (CSP en FAIL)](docs/captures/tp5-pr10-dast-rouge.png)
  ![PR #10 : dast vert après ajout des en-têtes](docs/captures/tp5-pr10-dast-vert.png)
- SBOM : nombre de composants, dont transitifs ; composant le plus surprenant :

  SBOM généré avec Syft 1.38.0 sur l'image `nexanotes` (format CycloneDX JSON, environ 970 Ko).

  | Mesure | Valeur |
  |---|---|
  | Composants au total (`jq '.components \| length'`) | 2 818, dont **2 701 fichiers** : ce chiffre brut est trompeur |
  | Bibliothèques (vrais composants logiciels) | **103** : 87 paquets Debian (image `python:3.12-slim`) et 16 paquets Python |
  | Dépendances Python **directes** (`requirements.txt`) | 5 : flask, werkzeug, pyyaml, requests, gunicorn |
  | Dépendances Python **transitives** | 9 : blinker, click, itsdangerous, jinja2, markupsafe (via Flask et Werkzeug) ; certifi, charset-normalizer, idna, urllib3 (via requests) |
  | Outillage Python | `pip` 25.0.1, présent 2 fois (venv et Python système) |

  Pour 5 dépendances déclarées, l'image embarque 14 paquets Python, soit près de 3 fois plus, sans compter les 87 paquets du système.

  **Composant le plus surprenant : `pip`, présent deux fois dans l'image de production.** L'application n'en a aucun besoin à l'exécution. Il permettrait pourtant à un attaquant ayant pris pied dans le conteneur d'installer ses propres outils, et Grype lui attribue 6 avis de sécurité (Medium et Low) corrigés dans des versions plus récentes. Piste : le retirer de l'étape finale du Dockerfile.

  Analyse du SBOM avec Grype 0.104.0, comparée à Trivy 0.69.3 sur la même image (seuil High, **sans** filtrer les vulnérabilités sans correctif) :

  | | Grype (`sbom:` + `--fail-on high`) | Trivy (`image --severity HIGH,CRITICAL`) |
  |---|---|---|
  | CVE High distinctes | 18 | 12 |
  | CVE Critical | 0 | 0 |
  | CVE High **avec correctif** | 2 (libc : CVE-2026-136270, CVE-2026-84243) | 1 (libc : CVE-2026-136270) |
  | CVE High sans correctif (« won't fix » / « affected ») | 16 | 11 |
  | Résultat | **échec** (code 2) | 49 lignes HIGH |

  - 11 CVE High sont communes aux deux outils (util-linux, ncurses, sqlite, libacl, libc, perl).
  - 7 ne sont vues que par Grype : gcc (2), perl (1), libacl (1), libc (3). Une seule est vue uniquement par Trivy : systemd CVE-2026-16742, que Grype classe en Medium. **Chaque outil a sa propre base et ses propres sources de gravité** (Trivy signale d'ailleurs « Using severities from other vendors »). Deux outils ne donnent donc pas le même résultat sur la même image.
  - **Le point décisif est la règle, pas l'outil.** 16 des 18 CVE High de Grype n'ont aucun correctif. Avec `--fail-on high` seul, le job `sbom` serait rouge en permanence sans action possible, en contradiction avec la politique (« High bloquant si un correctif existe »). Dans le pipeline, Grype tourne donc avec **`--only-fixed`**, l'équivalent de `ignore-unfixed: true` utilisé par Trivy dans `image-scan`.
  - Les 2 CVE libc corrigeables n'auraient pas dû apparaître, puisque le Dockerfile fait un `apt-get upgrade`. En local, Docker avait **réutilisé la couche en cache** de la veille (`CACHED … apt-get upgrade`), si bien que le correctif publié entre-temps n'a pas été installé. Sur le runner GitHub, chaque build part de zéro, donc le problème ne s'y pose pas. En local, il faut reconstruire avec `--no-cache` pour scanner une image à jour.

  Job `sbom` (PR #11) : Syft génère le SBOM, `test -s` vérifie qu'il n'est pas vide, Grype l'analyse avec `--fail-on high --only-fixed`, et le SBOM est archivé en artefact `sbom-cyclonedx` à chaque build (`if: always()`).

  Épinglage de toutes les dépendances tierces du pipeline (étape 5) :

  | Élément | Avant | Après |
  |---|---|---|
  | Actions GitHub (checkout, setup-python, upload-sarif, trivy-action, upload-artifact) | SHA de commit | SHA de commit (inchangé) |
  | Image Semgrep (job `sast`) | `semgrep/semgrep`, sans version, donc `latest` | `1.187.0@sha256:0c8dfa7a…` |
  | Image Gitleaks | tag `v8.28.0` | `v8.28.0@sha256:cdbb7c95…` |
  | Image ZAP | tag mobile `stable` | `stable@sha256:d0fa70b1…` |
  | Images Syft et Grype | n/a | `v1.38.0@sha256:825cad3a…`, `v0.104.0@sha256:e4e8ddb3…` |
  | Image de base (`Dockerfile`) | `python:3.12-slim` | `python:3.12-slim@sha256:5b5fe805…` |

  Une image Docker exécutée par le pipeline est du code tiers au même titre qu'une action : une image Semgrep remplacée tournerait dans le job `sast` avec accès au code, comme l'action Trivy piégée en mars 2026. Le digest est l'empreinte du contenu, il ne peut pas être déplacé. La contrepartie est que les mises à jour ne sont plus automatiques : chaque nouveau digest passe par une PR relue (Dependabot peut les proposer).

  ![PR #11 : job sbom vert](docs/captures/tp6-pr11-checks-verts.png)
- Branche piège : quel job a arrêté chaque faille ?
- Mini-audit : non-conformités trouvées et corrections proposées :
