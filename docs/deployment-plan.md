# Cloud-Native Deployment Plan

**AmbuLink — ING-06 | Platform for 500+ Ambulances**

> **Proposition d'architecture future, non implémentée.** Tous les chiffres sont des hypothèses à valider.

![Architecture proposée](architecture.svg)

## 1. Environnements de déploiement

|            | DEV                       | STAGING                        | PROD                        |
|------------|---------------------------|--------------------------------|-----------------------------|
| Plateforme | Docker Compose (existant) | EKS · compte AWS dédié         | EKS sur 3 AZ · compte dédié |
| Base       | PostgreSQL 17 (conteneur) | RDS Single-AZ                  | RDS Multi-AZ                |
| Données    | Fictives                  | Fictives                       | Réelles                     |
| Validation | 29 tests d'intégration    | Fumée, sécurité, charge (k6)   | Après approbation manuelle  |

**Isolation :** comptes AWS, VPC, bases et secrets séparés : une erreur ou une fuite en staging ne peut pas atteindre la production. Même chart Helm partout, avec des valeurs propres à chaque environnement.

**Livraison (Jenkins, rôle IAM sans clé stockée) :** tests → build → Trivy (bloquant si critique) → ECR (tags immuables) → Helm staging → tests de fumée → approbation manuelle → Helm prod avec **la même image** (digest). Mises à jour progressives, retour arrière par `helm rollback` ; infrastructure Terraform.

## 2. Scalabilité et haute disponibilité

- **API sans état :** 3 réplicas (au moins un par AZ), HPA de 3 à 10 à 70 % de CPU, requêtes 250m / 256 Mi, limites 500m / 512 Mi, Cluster Autoscaler, PDB ≥ 2.
- **Sondes existantes :** `/health` (liveness) ; `/ready` (readiness) écarte du trafic un pod sans base.
- **ALB** HTTPS multi-AZ ; **RDS Multi-AZ** (basculement).
- **Connexions :** réplicas × 15 < `max_connections` (avec marge) ; RDS Proxy si saturation mesurée.
- **k6 en staging** (débit, P95, connexions, HPA) : 500 ambulances ≠ 500 requêtes simultanées ; **aucune capacité démontrée.**

## 3. Supervision et alertes

Prometheus, Grafana, Alertmanager, Loki ; RDS via CloudWatch. **Prérequis :** exposer `/metrics` (absent aujourd'hui).

**Indicateurs :** disponibilité, débit, 5xx, P95, CPU, mémoire, redémarrages, connexions et stockage DB. Seuils initiaux, à ajuster après mesure :

| Alerte       | Seuil initial      | Gravité   |
|--------------|--------------------|-----------|
| CPU          | > 80 % (5 min)     | Attention |
| Erreurs 5xx  | > 1 % (5 min)      | Critique  |
| Latence P95  | > 500 ms (10 min)  | Attention |
| Base RDS     | Indisponible 2 min | Critique  |

## 4. Sauvegarde et reprise après sinistre

- **RDS :** sauvegardes quotidiennes et journaux de transactions continus (PITR), rétention de 30 jours, chiffrement KMS ; snapshot avant chaque migration.
- **Option :** export `pg_dump` vers S3 chiffré (SSE-KMS), accès IAM restreint.
- **Haute disponibilité ≠ reprise :** Multi-AZ réplique aussi une suppression accidentelle ; seules les sauvegardes permettent de revenir en arrière.
- **Objectifs proposés : RPO 5 min, RTO 30 min.** Cibles non garanties, à valider par des restaurations régulières en staging et à convenir avec AmbuLink.
- **Procédure :** PITR → vérification → secret → redéploiement Helm → `/ready`.

---

**Sécurité :** TLS (ALB, RDS) · sous-réseaux privés · security groups minimaux · IAM au moindre privilège · Secrets Manager · KMS · Trivy · RBAC · NetworkPolicies · pods non-root en lecture seule. **Avant la production :** authentification, autorisation, limitation de débit. Aucune donnée réelle hors production ; aucune conformité réglementaire revendiquée sans évaluation formelle.
