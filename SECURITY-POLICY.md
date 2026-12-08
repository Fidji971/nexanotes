# Politique de gestion des vulnérabilités · NexaNotes

Version : 1.0 · Date : 08/12/2026 · Auteur(s) : Fidji Pierre

Objet : définir ce que le pipeline CI bloque, en combien de temps une vulnérabilité doit être corrigée, et comment une exception est accordée. Cette politique s'applique à toute modification fusionnée dans `main`.

## Seuils appliqués par le pipeline

| Criticité | Dans le pipeline (bloquant / informatif) | Délai de correction | Exception possible (qui valide ?) |
|---|---|---|---|
| Critical | **Bloquant** si un correctif existe (`sca`, `image-scan`, `sast` sévérité ERROR). La fusion est impossible tant que le check est rouge. | 7 jours calendaires | Oui, à titre exceptionnel : validée par le RSSI, 30 jours maximum, non renouvelable sans nouvelle analyse de risque |
| High | **Bloquant** si un correctif existe (`sca`, `image-scan`, `sast` sévérité ERROR) | 30 jours | Oui : validée par le RSSI, 90 jours maximum |
| Medium | **Informatif** : non bloquant, et non affiché par le pipeline actuel (filtre `severity: CRITICAL,HIGH`). Revu lors de la revue mensuelle des dépendances. | 90 jours | Oui : validée par le lead développeur, 180 jours maximum |
| Low | **Informatif** : non bloquant, non affiché par le pipeline | Au fil de l'eau (mise à jour suivante de la dépendance) | Non nécessaire |
| CISA KEV / EPSS élevé (≥ 0,1) | Traité comme **Critical**, quelle que soit sa note CVSS. Le pipeline ne le détecte pas automatiquement : identification par la veille de l'équipe sécurité. | 72 heures | Non. Correction, ou retrait de la fonctionnalité exposée |

Précisions sur les options des jobs :
- **Vulnérabilités sans correctif** (`ignore-unfixed: true`) : elles ne bloquent pas, puisque l'équipe ne peut rien appliquer. Elles restent suivies : un ticket est ouvert, le délai court à partir de la publication du correctif, et une mesure compensatoire est étudiée si la vulnérabilité est Critical ou High.
- **Secrets** (`secrets`, Gitleaks, sur tout l'historique) : **toujours bloquant**, sans notion de gravité. Tout secret détecté est considéré comme compromis.
- **Erreurs de configuration** (`image-scan` avec le scanner misconfig, et `iac` à partir du TP 4) : mêmes seuils que les vulnérabilités (Critical et High bloquants).
- Les status checks `build-test`, `sast`, `secrets`, `sca` et `image-scan` sont **obligatoires** sur `main` (ruleset `protect-main`, sans liste de contournement).

## Exceptions

**Où sont-elles déclarées ?** Dans le dépôt, à côté du code, jamais dans la configuration des jobs :

| Outil | Fichier d'exception |
|---|---|
| Trivy (`sca`, `image-scan`) | `.trivyignore` |
| Gitleaks (`secrets`) | `.gitleaksignore` (empreinte exacte du finding) |
| Checkov (`iac`) | `.checkov.yaml` (`skip-check`) |
| Semgrep (`sast`) | commentaire `# nosemgrep: <id-de-règle>` sur la ligne concernée |

**Informations obligatoires**, en commentaire au-dessus de chaque exception :
1. l'identifiant précis (CVE, ID de règle ou empreinte), **jamais de joker** ;
2. la justification : pourquoi la correction est impossible maintenant, et pourquoi le risque est acceptable (exposition réelle, composant non atteignable…) ;
3. la mesure compensatoire, s'il y en a une ;
4. le responsable : la personne nommée qui porte la correction ;
5. le ticket de suivi ;
6. la date d'expiration (`exp:AAAA-MM-JJ` dans `.trivyignore`), dans la limite de la durée maximale du tableau ci-dessus.

**Validation :** une exception n'entre dans `main` que par une pull request. Celle-ci doit être relue par le valideur désigné dans le tableau (le RSSI pour Critical et High). L'approbation est tracée dans la PR.

**À l'expiration :** Trivy ignore automatiquement les entrées dont la date est passée. La vulnérabilité **réapparaît et bloque de nouveau le pipeline**. Une prolongation n'est pas une simple modification de date : elle suit le même circuit qu'une nouvelle exception, avec une justification mise à jour.

Une exception pour un secret (`.gitleaksignore`) n'est admise qu'**après la révocation effective** du secret chez le fournisseur. Elle sert seulement à ne pas bloquer sur une valeur déjà inutilisable qui reste dans l'historique Git.

## Interdits

- Fusionner dans `main` sans pull request, ou contourner le ruleset `protect-main` (push direct, push forcé, ajout à la liste de contournement).
- Désactiver ou affaiblir un contrôle pour faire passer une PR : `continue-on-error: true`, `exit-code: "0"`, `--severity` abaissé, suppression d'un status check obligatoire, `|| true` après un scan.
- Déclarer une exception sans date d'expiration, avec un joker, ou sans justification ni responsable.
- Committer un secret réel (mot de passe, jeton, clé d'API), même dans une branche ou un historique ensuite réécrit.
- Utiliser une action GitHub épinglée par tag ou par branche : **épinglage par SHA de commit obligatoire**, avec la version en commentaire.
- Utiliser une image de base non versionnée (`latest`), ou exécuter le conteneur en `root`.
- Ajouter une dépendance non maintenue (aucune version depuis 2 ans), ou sans version figée dans `requirements.txt`.

## Responsabilités

| Rôle | Responsabilités |
|---|---|
| Développeur auteur de la PR | Corrige les findings bloquants de sa PR. Propose une exception argumentée si la correction est impossible. Ne contourne jamais un contrôle. |
| Lead développeur | Relit les PR. Valide les exceptions Medium. Planifie les mises à jour de dépendances. |
| RSSI / équipe sécurité | Maintient cette politique et la configuration des contrôles. Valide les exceptions Critical et High. Assure la veille KEV/EPSS. Mène la revue mensuelle des exceptions et des vulnérabilités informatives. |
| Responsable d'une exception | Porte la correction avant la date d'expiration. Alerte en amont si l'échéance ne peut pas être tenue. |

Révision de la politique : annuelle, ou après tout incident lié à une vulnérabilité connue.
