# DataLens

Tool locale per analisi e data cleaning di file CSV.  
Avvia un server FastAPI su `http://127.0.0.1:8550` con interfaccia web integrata e API REST.

Zero cloud — tutto gira sul tuo PC.

---

## Opzione A — Usa l'exe precompilato (niente Python richiesto)

1. Vai alla sezione [**Releases**](../../releases) di questo repository
2. Scarica `DataLens-Server.exe` dall'ultima release
3. Mettilo in una cartella a tua scelta
4. Doppio clic su `DataLens-Server.exe`

Il terminale si apre e mostra:
```
====================================================
   DataLens Server
====================================================
  Server:    http://127.0.0.1:8550
  Swagger:   http://127.0.0.1:8550/api/docs
  Tables:    C:\...\tables
----------------------------------------------------
  Premi CTRL+C per fermare il server
====================================================
```

La cartella `tables/` viene creata automaticamente accanto all'exe al primo avvio,  
con due dataset di esempio già pronti (`sample_students.csv`, `sample_sales.csv`).

---

## Opzione B — Esegui dal codice sorgente

### Prerequisiti
- Python 3.11 o superiore

### Installazione

```bash
git clone https://github.com/TUO-USERNAME/TUO-REPO.git
cd TUO-REPO

# Crea e attiva un ambiente virtuale (consigliato)
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
```

### Avvio server

```bash
python run_server.py
```

Apri il browser su `http://127.0.0.1:8550`

### Build exe (opzionale)

```bash
pyinstaller server.spec --noconfirm
# Output: dist/DataLens-Server.exe
```

### Test

```bash
pytest tests/ -v
```

---

## Struttura del progetto

```
datalens/
├── config.py               # Configurazione (porta, limiti, path)
├── main.py                 # Entry point con auto-apertura browser
├── engine/
│   ├── dataset_manager.py  # Gestione ciclo vita dataset
│   └── analyzer.py         # Statistiche, missing values, value counts
├── server/
│   ├── app.py              # FastAPI app factory
│   ├── routes/             # Endpoint API
│   ├── middleware/         # Sicurezza (localhost-only, rate limit)
│   └── models/             # Pydantic request/response models
├── frontend/static/        # SPA (HTML + CSS + JS vanilla)
└── tables/                 # CSV di default (sample_students, sample_sales)

run_server.py               # Launcher terminale (usato dall'exe)
server.spec                 # Configurazione PyInstaller
requirements.txt
tests/
```

## Endpoint API

| Metodo | Path | Descrizione |
|--------|------|-------------|
| `POST` | `/api/datasets/upload` | Upload CSV |
| `GET` | `/api/datasets` | Lista dataset |
| `GET` | `/api/datasets/{id}` | Metadata dataset |
| `DELETE` | `/api/datasets/{id}` | Elimina dataset |
| `GET` | `/api/datasets/{id}/preview` | Anteprima paginata |
| `GET` | `/api/datasets/{id}/stats` | Statistiche descrittive |
| `GET` | `/api/datasets/{id}/missing` | Valori mancanti |
| `GET` | `/api/datasets/{id}/value-counts/{col}` | Value counts |
| `POST` | `/api/datasets/{id}/filter` | Filtra righe |
| `POST` | `/api/datasets/{id}/sort` | Ordina righe |
| `GET` | `/api/docs` | Swagger UI |
