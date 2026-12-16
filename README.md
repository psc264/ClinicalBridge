# ClinicalBridge

A full-stack healthcare interoperability demonstration simulating HL7 v2.5.1 message exchange between an Electronic Health Record (EHR) and an external research platform.

## Features

- Generate synthetic ADT, ORM, and ORU messages
- Transmit HL7 messages using MLLP over TCP
- Parse, validate, and transform HL7 into normalized JSON
- Store clinical records in PostgreSQL
- Browse, search, and inspect messages through a React dashboard
- Run the complete application using Docker Compose

## Technology Stack

- **EHR Simulator:** C# / ASP.NET Core (.NET 10)
- **HL7 Middleware:** Python / FastAPI / hl7apy
- **Research Backend:** Python / FastAPI / SQLAlchemy
- **Database:** PostgreSQL 18
- **Frontend:** React / TypeScript / Vite / Nginx
- **Deployment:** Docker Compose

## Prerequisites

- Git
- Docker Desktop with Docker Compose
- PowerShell (for the optional data seeder)

## Quick Start

### 1. Clone the Repository

```powershell
git clone <repository-url>
cd ClinicalBridge
```

### 2. Configure PostgreSQL

Set a password for the local development database:

```powershell
$env:POSTGRES_PASSWORD = "YourLocalPassword"
```

### 3. Build and Start

```powershell
docker compose up -d --build --wait
```

Docker Compose starts all five services and automatically applies the database migrations.

### 4. Open ClinicalBridge

Open the dashboard:

[ClinicalBridge Dashboard](http://localhost:8085)

### 5. Generate Clinical Messages

Use the dashboard buttons:

- **Generate ADT:** Simulate a patient admission
- **Generate ORM:** Simulate a laboratory order
- **Generate ORU:** Simulate a laboratory result

Select a message to inspect its original HL7 content and normalized JSON.

### 6. Optional: Seed Synthetic Data

From PowerShell:

```powershell
.\scripts\Seed-ClinicalData.ps1 -Count 10 -OnlyIfEmpty
```

This generates 10 synthetic ADT messages if the database is empty.

## Service Endpoints

| Service | Local Address |
|---|---|
| React Dashboard | http://localhost:8085 |
| EHR Simulator | http://localhost:5001 |
| HL7 Middleware | http://localhost:8001 |
| Research Backend | http://localhost:8002 |
| PostgreSQL | localhost:5432 |
| MLLP Listener | localhost:2575 |

## Useful Commands

Check running services:

```powershell
docker compose ps
```

View logs:

```powershell
docker compose logs --tail 50
```

Stop ClinicalBridge without deleting data:

```powershell
docker compose down
```

Completely reset the development environment:

```powershell
docker compose down -v
```

**Warning:** The reset command permanently deletes the PostgreSQL development database.

## Architecture

Clinical data flows through:

**EHR Simulator → HL7 Middleware → Research Backend → PostgreSQL**

The React dashboard provides an interactive interface for generating and inspecting messages.

## Disclaimer

ClinicalBridge is an educational demonstration.

All patient information and clinical data are synthetic. The application does not connect to real healthcare systems and is not intended for clinical use.

The default Docker configuration is intended for local development, not public production deployment.

## License

See the repository's LICENSE file, if provided