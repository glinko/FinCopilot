# Infrastructure

[Proxmox bootstrap](proxmox/README.md) already provides the private compact
Ubuntu/Docker development VM. Reuse that environment and its approved4GiB RAM /
20GiB disk / owner-deferred backup scope.

P0-02 adds [compose.yaml](../compose.yaml), pinned PostgreSQL/Redis/RabbitMQ/
Keycloak dependencies, generated local secrets, labelled persistent volumes and
health checks. Use the [development runbook](../docs/development/INFRASTRUCTURE.md)
and [environment boundaries](../docs/infrastructure/ENVIRONMENT_ISOLATION.md).
P0-03 adds the API and guarded metadata migration job; P0-04 adds the private web
shell. Worker remains unavailable. See [backend](../docs/development/BACKEND.md)
and [frontend operation](../docs/development/FRONTEND.md). Private inventory, credentials
and actual environment files remain outside Git. `make down` retains volumes;
financial schemas/demo seed/reset remain explicitly unavailable.
