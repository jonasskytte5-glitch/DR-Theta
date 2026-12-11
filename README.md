# DR - Theta

Studieprojekt (IT-udvikling). Projektet er en klikbar prototype af en nyhedsforside i DR-stil, hvor debatten under artiklerne foregår på **Theta**. Alle logger ind med MitID og debatterer med deres fulde navn. Ikke et DR-produkt. Alle data er fiktive, og login er simuleret.

Projektet følger metoden i `Guidelines/`. Det består af en domænemodel (DDD) implementeret i Python, et REST API med FastAPI og en frontend i HTML/CSS/JS, der kalder API'et. Krav, DFD, domænemodel, systemsekvensdiagram, ER-diagram og API-dokumentation står i [docs/design.md](docs/design.md).

## Online på Google Cloud Run

Projektet er klar til [Google Cloud Run](https://cloud.google.com/run). `Dockerfile` beskriver, hvordan serveren bygges og startes. Cloud Runs gratis niveau (2 mio. kald pr. måned) dækker rigeligt et studieprojekt, men Google kræver et betalingskort på kontoen, også når det er gratis.

**Første gang**

1. Læg projektet på GitHub: opret et **tomt** repository på github.com (fx `dr-theta`), og kør i projektmappen:

   ```powershell
   git remote add origin https://github.com/<dit-brugernavn>/dr-theta.git
   git push -u origin main
   ```

2. Gå til [console.cloud.google.com](https://console.cloud.google.com), opret et projekt og tilknyt en betalingskonto.
3. Åbn **Cloud Run** → **Deploy container** → **Service** → **Continuously deploy from a repository (source or function)** → **Set up with Cloud Build**.
4. Forbind din GitHub-konto, vælg repository'et og branch `main`, og vælg **Build type: Dockerfile** (stien er `/Dockerfile`).
5. Vælg region `europe-north1` (Finland) eller `europe-west1` (Belgien).
6. Under **Authentication** vælger du **Allow unauthenticated invocations**, så alle kan åbne siden.
7. Under **Scaling** sætter du **Minimum instances = 0** og **Maximum instances = 1**.
8. Klik **Create**. Efter et par minutter får du en adresse som `https://dr-theta-xxxxx.europe-north1.run.app`.

Herefter bygges og udgives en ny version automatisk, hver gang du skubber til GitHub (`git push`).

**Godt at vide**

- **Databasen er midlertidig.** SQLite ligger i containerens hukommelse (`/tmp/theta.db`). Når siden ikke har haft besøg i et stykke tid, lukker Cloud Run containeren. Ved næste besøg starter den forfra med eksempeldataene, og nye kommentarer og logins er væk. Det er fint til en prototype. Skal data gemmes permanent, kan databasen skiftes til fx Cloud SQL eller Firestore. Det kræver kun en ny implementering af repositories i `backend/infrastructure/`.
- **Første besøg kan tage et par sekunder,** fordi containeren skal starte.
- **Maks. 1 instans:** så ser alle besøgende den samme database.

## Kør lokalt

Det kræver Python 3.11 eller nyere.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python run.py
```

Åbn derefter:

| Adresse | Indhold |
| --- | --- |
| http://localhost:8000 | Forsiden |
| http://localhost:8000/artikel.html?id=1#debat | Artikel med debat |
| http://localhost:8000/index.html#theta | DR - THETA-siden |
| http://localhost:8000/docs | API-dokumentation (Swagger), hvor endpoints kan prøves direkte |

Hvis port 8000 er optaget, vælger `run.py` selv den næste ledige port og skriver adressen i terminalen. Du kan også angive en port: `python run.py 8123`.

Log ind med et vilkårligt brugernavn, fx `anne.larsen`. Det simulerede MitID gør det til det fulde navn **Anne Larsen**.

Databasen oprettes automatisk i `data/theta.db` med fiktive eksempeldata. Vil du starte forfra, så stop serveren og slet filen.

## Test

```powershell
.venv\Scripts\python -m pytest
```

## Struktur

```text
DR - Theta/
├── frontend/                 Klient: HTML, CSS og vanilla JS (fetch mod /api)
│   ├── index.html            Forside + DR - THETA-siden (#theta)
│   ├── artikel.html          Artikel + "Debat på DR - Theta"
│   ├── styles.css
│   └── script.js             REST-klient, login-modal, kommentar-CRUD
├── backend/
│   ├── domain/               Business logic: entiteter, værdiobjekter, regler R1–R5, repository-interfaces
│   ├── application/          Use cases (= DFD level 1-processer) og port til MitID
│   ├── infrastructure/       SQLite, repositories, simuleret MitID, seed-data
│   ├── api/                  FastAPI-routes og JSON-skemaer
│   └── main.py               Samler lagene og serverer også frontend
├── tests/                    pytest: domæne- og API-tests
├── docs/design.md            Designdokument
├── Guidelines/               Kildematerialet (kommer ikke med på GitHub)
├── Dockerfile                Container til Google Cloud Run
├── run.py                    Starter webserveren lokalt (uvicorn)
├── requirements.txt          Pakker til serveren
└── requirements-dev.txt      + testpakker
```
