# CommuniqAI

AI-powered real-time English communication and interview practice platform.

## Database development

The current branch provides a PostgreSQL schema, sample exercise data, and a database-only Docker Compose service. The application source trees have not yet been added, so frontend/backend containers are not configured.

Start PostgreSQL from PowerShell with a local-only password:

```powershell
$env:POSTGRES_PASSWORD = Read-Host "Local PostgreSQL password"
docker compose up -d db
docker compose ps
```

PostgreSQL is available at `localhost:5432`; Compose services can connect to `db:5432`. Database data persists in the `postgres_data` volume. Bootstrap SQL is applied only when that volume is first initialized.

See [database documentation](docs/database.md) for the ER diagram, schema decisions, constraints, indexes, seed data, and integration status. Do not commit credentials or local `.env` files.
