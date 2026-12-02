# P08 - Console SOC Graylog Open

Frontend Flask pour la supervision des journaux, alertes, incidents et rapports, avec intégration backend Graylog/OpenSearch via routes configurables.

## Pages

- **Connexion** : `templates/login.html` (inchangée).
- **Supervision** : Tableau de bord, Exploration des journaux, Sources des journaux, Statistiques & rapports.
- **Sécurité** : Alertes de sécurité, Incidents, Flux de données.
- **Administration** : Gestion des utilisateurs, Paramètres, Historique d'activité.

## Configuration

Copier `.env.example` vers `.env` puis renseigner les variables.

Variables principales :

| Variable | Description |
|---|---|
| `FLASK_SECRET_KEY` | Clé secrète Flask |
| `APP_USERNAME` / `APP_PASSWORD` | Compte de connexion application |
| `GRAYLOG_BASE_URL` | URL de base du backend Graylog/API |
| `GRAYLOG_TOKEN` | Token d'API (préféré, côté serveur uniquement) |
| `GRAYLOG_USERNAME` / `GRAYLOG_PASSWORD` | Auth alternative côté serveur |
| `GRAYLOG_ROUTE_*` | Routes réelles fournies par l'IDEV 3 |

> Les secrets Graylog ne sont jamais exposés dans les templates ou fichiers JS.

## API consommées (enveloppe)

```json
{
  "source": "graylog | config | error",
  "demo": false,
  "warning": "... ou null",
  "error": "... ou null",
  "generated_at": "ISO-8601",
  "data": "..."
}
```

## Lancement

```powershell
cd D:\L2-IDEV\projet_de_veille\frontend_graylog
..\.venv\Scripts\Activate.ps1
python app.py
```

## Tests

```powershell
cd D:\L2-IDEV\projet_de_veille\frontend_graylog
..\.venv\Scripts\python.exe smoke_test.py
```
