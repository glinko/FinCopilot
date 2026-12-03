PYTHON ?= python3
UV ?= uv
PNPM ?= pnpm

.PHONY: help bootstrap-tools doctor check lint test check-locks verify install typecheck generate-api-client check-api-client
help:
	@echo "Available: bootstrap-tools install doctor check lint typecheck test check-locks verify"
	@echo "Services: bootstrap configure-identity configure-oidc config build up down logs status migrate verify-infra test-integration test-browser"
	@echo "Contracts: generate-api-client check-api-client; demo seed/reset/security workflows remain unavailable."

bootstrap-tools:
	$(PYTHON) scripts/bootstrap-tools.py --expected-hostname fincopilot-dev

install:
	$(UV) sync --frozen --all-packages
	$(PNPM) install --frozen-lockfile --ignore-scripts

doctor:
	$(PYTHON) scripts/check_repository.py --doctor

check:
	$(PYTHON) scripts/check_repository.py

lint: check
	$(PYTHON) scripts/check_repository.py --syntax
	$(UV) run --frozen --no-sync ruff check apps/api/src packages/financial-domain/src tests/backend
	$(PNPM) --filter @fincopilot/web run lint

typecheck:
	$(UV) run --frozen --no-sync mypy
	$(PNPM) --filter @fincopilot/api-client run typecheck
	$(PNPM) --filter @fincopilot/web run typecheck

test:
	$(PYTHON) -m unittest discover -s tests/repository -p 'test_*.py' -v
	$(PYTHON) -m unittest discover -s infrastructure/proxmox -p 'test_bootstrap.py' -v
	$(PYTHON) -m unittest discover -s tests/infrastructure -p 'test_*.py' -v
	$(UV) run --frozen --no-sync pytest -q tests/backend/unit
	$(PNPM) --filter @fincopilot/web run test

check-locks:
	$(UV) lock --check --offline
	$(PNPM) install --frozen-lockfile --offline --ignore-scripts

verify: doctor lint test check-locks typecheck check-api-client

.PHONY: bootstrap configure-identity configure-oidc config up down logs status verify-infra build migrate seed reset-demo test-integration test-security generate-api-client
bootstrap configure-identity config build up down logs status migrate seed reset-demo:
	$(PYTHON) scripts/dev-stack.py $@

verify-infra:
	$(PYTHON) scripts/verify-infra.py

configure-oidc:
	$(PYTHON) scripts/configure-oidc.py

generate-api-client:
	$(UV) run --frozen --no-sync python scripts/export-openapi.py
	$(PNPM) --filter @fincopilot/api-client run generate

check-api-client:
	$(UV) run --frozen --no-sync python scripts/export-openapi.py --check
	$(PNPM) --filter @fincopilot/api-client run check:generated

test-integration:
	$(PYTHON) scripts/verify-backend.py

.PHONY: test-browser
test-browser:
	$(PYTHON) scripts/verify-identity.py

test-security:
	@echo "$@ is unavailable: its application interfaces and checks are not implemented yet." >&2
	@exit 2
