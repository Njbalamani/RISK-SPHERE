# RiskSphere

RiskSphere is an enterprise Governance, Risk, and Compliance (GRC) platform for managing risks, controls, audits, policies, vendors, incidents, corrective actions, approvals, tasks, notifications, documents, and executive analytics in one tenant-isolated workspace.

The deployable application lives in [`Risk-Sphere/`](Risk-Sphere/README.md).

## Repository layout

```text
RISK-SPHERE/
├── Risk-Sphere/          # Complete Django + React application
│   ├── backend/          # Django REST Framework API
│   ├── frontend/         # React + TypeScript SPA
│   ├── docs/             # Architecture, API, deployment, security, user guide
│   ├── docker-compose.yml
│   ├── verify.ps1
│   └── README.md
├── LICENSE
└── README.md
```

## Quick start

```powershell
git clone https://github.com/Njbalamani/RISK-SPHERE.git
cd RISK-SPHERE/Risk-Sphere
copy .env.example .env
docker compose up --build -d
```

Open `http://127.0.0.1:8080`.

## Documentation

- [Application README](Risk-Sphere/README.md)
- [Architecture](Risk-Sphere/docs/architecture.md)
- [API reference](Risk-Sphere/docs/api.md)
- [Deployment guide](Risk-Sphere/docs/deployment.md)
- [Development guide](Risk-Sphere/docs/development.md)
- [Security guide](Risk-Sphere/docs/security.md)
- [User guide](Risk-Sphere/docs/user-guide.md)

## Verification

```powershell
cd RISK-SPHERE/Risk-Sphere
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\verify.ps1
```

## License

MIT License. Copyright (c) 2026 n j bala manikantan. See [LICENSE](LICENSE).
