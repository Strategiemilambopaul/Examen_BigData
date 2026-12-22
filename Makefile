# RDC Education Analytics — commandes standardisées
# Usage: make help

SHELL := powershell.exe
.SHELLFLAGS := -NoProfile -Command

ROOT := $(CURDIR)
KEYS := $(ROOT)/keys/sa-bigdata.json

.PHONY: help up down terraform-init terraform-apply terraform-destroy ingest dbt-deps dbt-build dbt-test pipeline dashboard clean docker-build

help:
	@Write-Host "Targets:"
	@Write-Host "  make up                 - Demarre Kestra (docker compose)"
	@Write-Host "  make down               - Stoppe Kestra"
	@Write-Host "  make terraform-init     - terraform init"
	@Write-Host "  make terraform-apply    - Provisionne GCS + BigQuery"
	@Write-Host "  make ingest             - Banque mondiale -> Parquet -> GCS -> BQ raw"
	@Write-Host "  make dbt-deps           - dbt deps"
	@Write-Host "  make dbt-build          - dbt build (run + test)"
	@Write-Host "  make pipeline           - ingest + dbt-build"
	@Write-Host "  make dashboard          - Lance Streamlit"
	@Write-Host "  make clean              - Nettoie artefacts locaux"

docker-build:
	docker build -t rdc-education-ingest:1.0 -f orchestration/docker/ingest.Dockerfile orchestration/docker

up: docker-build
	docker compose up -d

down:
	docker compose down

terraform-init:
	cd terraform; terraform init

terraform-apply:
	cd terraform; terraform apply -auto-approve

terraform-destroy:
	cd terraform; terraform destroy -auto-approve

ingest:
	python orchestration/scripts/run_local_pipeline.py --step ingest

dbt-deps:
	cd dbt; dbt deps --profiles-dir .

dbt-build:
	cd dbt; dbt build --profiles-dir .

dbt-test:
	cd dbt; dbt test --profiles-dir .

pipeline:
	python orchestration/scripts/run_local_pipeline.py --step all

dashboard:
	streamlit run dashboard/app.py --server.port 8501

clean:
	@if (Test-Path data) { Remove-Item -Recurse -Force data }
	@if (Test-Path dbt/target) { Remove-Item -Recurse -Force dbt/target }
	@if (Test-Path dbt/logs) { Remove-Item -Recurse -Force dbt/logs }
