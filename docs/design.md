# DR - Theta · Designdokument

Studieprojekt (IT-udvikling). Casen er debatten under DR-artikler, hvor alle logger ind med **MitID via Theta** og debatterer med deres fulde navn. Ikke et DR-produkt. Alle data er fiktive, og MitID-login er simuleret.

Dokumentet følger metoden fra `Guidelines/`:

| Kilde | Hvad den bidrager med | Hvor i dokumentet |
|---|---|---|
| `prompt.md` | Domænemodel (DDD) implementeret i Python. Output: domænemodel, systemsekvensdiagram, ER-diagram, API-dokumentation, designdokument, README og kode | §3–§7, README, `backend/` |
| `requirement.md` | Krav formuleret som *aktør anmoder → systemet præsenterer resultat*. Simpel case, der udvides gradvist | §1 |
| *Application programming interface (API).pdf* | Kontekstdiagram, DFD level 0/1, flowtabel, procesbeskrivelse (structured English), dataflow-definition, lagdelt arkitektur, REST API med Flask/FastAPI | §2, §6, §7 |
| *NetHttpNote.pdf* | REST-service på en webserver: localhost:port, HTTP request/response, CRUD → POST/GET/PUT/DELETE, JSON, statuskoder | §7 |
| *Visualize JSON with PlantText.pdf* | Visualisering af JSON-svar med `@startjson` | §8 |

---

## 1. Krav

Kravene er skrevet i samme form som `requirement.md` (*aktør anmoder → systemet præsenterer*) og udvidet gradvist fra en MVP.

| # | Krav | Forretningsregel |
|---|---|---|
| K1 | **Læs debat:** En læser anmoder om debatten under en artikel. Systemet præsenterer kommentarerne (nyeste først) med forfatterens fulde navn, tidspunkt og antal likes. Det kræver ikke login. | – |
| K2 | **Log ind:** En læser anmoder om at logge ind med MitID via Theta. Systemet verificerer personen og præsenterer brugeren med fuldt navn og mærket *Verificeret med MitID*. | R5 |
| K3 | **Skriv kommentar:** En verificeret bruger skriver en kommentar. Systemet gemmer den og præsenterer den øverst i debatten med navn og tidspunkt. | R1, R2 |
| K4 | **Rediger / slet:** En bruger retter eller sletter sin egen kommentar. Systemet præsenterer den rettede debat. | R2, R3 |
| K5 | **Synes godt om:** En verificeret bruger liker en andens kommentar. Systemet præsenterer det nye antal likes. | R1, R4 |
| K6 | **Seneste debatter:** En læser anmoder om oversigten på DR - THETA-siden. Systemet præsenterer artiklerne med flest nylige kommentarer først. | – |

**Forretningsregler** (håndhæves i domænelaget, `backend/domain/models.py`):

- **R1** Kun MitID-verificerede brugere kan skrive og like.
- **R2** En kommentar skal indeholde 1–1000 tegn.
- **R3** Kun forfatteren kan redigere eller slette sin kommentar.
- **R4** Man kan ikke like sin egen kommentar, og kun like en kommentar én gang.
- **R5** Et fuldt navn består af mindst fornavn og efternavn.

---

## 2. Dataflow (DFD)

### 2.1 Kontekstdiagram – DFD level 0

```mermaid
flowchart LR
    L["Læser / debattør"]
    M["MitID via Theta<br/>(simuleret)"]
    R["DR-redaktionen"]
    S(("0<br/>DR - Theta<br/>debatsystem"))

    L -- "login-anmodning" --> S
    S -- "session" --> L
    L -- "kommentar · rettelse · sletning · like" --> S
    S -- "artikel · debat · debatoversigt" --> L
    S -- "verifikationsanmodning" --> M
    M -- "verificeret identitet" --> S
    R -- "artikel" --> S
```

**Eksterne entiteter**

| Entitet | Rolle |
|---|---|
| Læser / debattør | Læser artikler og debat. Logger ind, skriver, retter, sletter og liker kommentarer |
| MitID via Theta | Verificerer personen og leverer det fulde navn. Simuleret i `backend/infrastructure/mitid.py` |
| DR-redaktionen | Leverer artiklerne, som debatten hører til. Seed-data i prototypen |

**Flowbeskrivelse**

| Dataflow | Fra → Til | Indhold |
|---|---|---|
| Login-anmodning | Læser → System | Brugernavn |
| Verifikationsanmodning | System → MitID | Brugernavn |
| Verificeret identitet | MitID → System | Fuldt navn, fx *Anne Larsen* |
| Session | System → Læser | Token + bruger (navn, initialer, verificeret) |
| Kommentar | Læser → System | Token, artikel-id, tekst |
| Rettelse / sletning | Læser → System | Token, kommentar-id, (ny tekst) |
| Like | Læser → System | Token, kommentar-id |
| Debat | System → Læser | Kommentarer med navn, tid, likes, *er min* og *har jeg liket* |
| Debatoversigt | System → Læser | Artikler med antal kommentarer og seneste aktivitet |
| Artikel | Redaktion → System → Læser | Rubrik, manchet, brødtekst, journalist |

### 2.2 DFD level 1

```mermaid
flowchart LR
    L["Læser / debattør"]
    M["MitID via Theta"]

    P1(["1.1<br/>Log ind<br/>med MitID"])
    P2(["1.2<br/>Hent debat"])
    P3(["1.3<br/>Skriv<br/>kommentar"])
    P4(["1.4<br/>Rediger /<br/>slet"])
    P5(["1.5<br/>Synes<br/>godt om"])
    P6(["1.6<br/>Vis seneste<br/>debatter"])

    D1[("D1 Brugere")]
    D2[("D2 Sessioner")]
    D3[("D3 Artikler")]
    D4[("D4 Kommentarer")]
    D5[("D5 Likes")]

    L -- "brugernavn" --> P1
    P1 -- "verifikationsanmodning" --> M
    M -- "fuldt navn" --> P1
    P1 <--> D1
    P1 --> D2
    P1 -- "session" --> L

    L -- "artikel-id" --> P2
    D3 --> P2
    D4 --> P2
    D5 --> P2
    D1 --> P2
    P2 -- "debat" --> L

    L -- "token + tekst" --> P3
    D2 --> P3
    P3 --> D4
    P3 -- "ny kommentar" --> L

    L -- "token + kommentar-id" --> P4
    P4 <--> D4
    P4 -- "rettet debat" --> L

    L -- "token + kommentar-id" --> P5
    P5 <--> D5
    P5 -- "antal likes" --> L

    D3 --> P6
    D4 --> P6
    P6 -- "debatoversigt" --> L
```

| Proces | Kode (use case) | Endpoint |
|---|---|---|
| 1.1 Log ind med MitID | `AuthService.login` | `POST /api/sessions` |
| 1.2 Hent debat | `DebateService.list_comments` | `GET /api/articles/{id}/comments` |
| 1.3 Skriv kommentar | `DebateService.post_comment` | `POST /api/articles/{id}/comments` |
| 1.4 Rediger / slet | `DebateService.edit_comment` / `delete_comment` | `PUT` / `DELETE /api/comments/{id}` |
| 1.5 Synes godt om | `DebateService.like` / `unlike` | `POST` / `DELETE /api/comments/{id}/likes` |
| 1.6 Vis seneste debatter | `DebateService.list_debates` | `GET /api/debates` |

### 2.3 Procesbeskrivelser (structured English)

```text
Proces 1.1 – Log ind med MitID

Send brugernavnet til MitID via Theta
If MitID ikke kan verificere personen then
    Returnér fejl "Skriv et brugernavn på mindst 2 bogstaver"
Else
    Modtag fuldt navn fra MitID
    Find bruger i D1 Brugere med brugernavnet
    If brugeren ikke findes then
        Opret bruger i D1 med fuldt navn og verificeret = sand
    Endif
    Opret session med tilfældigt token i D2 Sessioner
    Returnér session (token + bruger) til læseren
Endif
```

```text
Proces 1.3 – Skriv kommentar

Find session i D2 Sessioner ud fra token
If sessionen ikke findes then
    Returnér fejl "Du skal være logget ind" (401)
Endif
Find artikel i D3 Artikler
If artiklen ikke findes then
    Returnér fejl (404)
Endif
If brugeren ikke er verificeret med MitID then          (R1)
    Returnér fejl (403)
Endif
Fjern mellemrum før og efter teksten
If teksten er tom eller længere end 1000 tegn then      (R2)
    Returnér fejl (422)
Endif
Gem kommentar i D4 Kommentarer med tidspunkt
Returnér kommentaren med forfatterens fulde navn
```

```text
Proces 1.5 – Synes godt om

Find bruger ud fra token (ellers 401)
Find kommentar i D4 (ellers 404)
If brugeren er forfatter til kommentaren then           (R4)
    Returnér fejl "Du kan ikke synes godt om din egen kommentar" (409)
Endif
If brugeren ikke allerede har liket then                (R4 – kun én gang)
    Gem like i D5 Likes
Endif
Returnér kommentaren med nyt antal likes
```

### 2.4 Dataflow-definitioner (algebraisk notation)

```text
Login-anmodning  = Brugernavn
Session          = Token + Bruger
Bruger           = Bruger-id + Fuldt-navn + Initialer + Verificeret
Ny-kommentar     = Token + Artikel-id + Tekst
Rettelse         = Token + Kommentar-id + Tekst
Kommentar        = Kommentar-id + Artikel-id + Forfatter + Tekst + Oprettet
                   + (Redigeret) + Antal-likes + Liket-af-mig + Er-min
Forfatter        = Fuldt-navn + Initialer + Verificeret
Debat            = { Kommentar }
Debatoversigt    = { Artikel-id + Kategori + Rubrik + Antal-kommentarer + (Seneste-kommentar) }
```

`{ }` betyder gentagelse, og `( )` betyder valgfri.

---

## 3. Domænemodel (DDD)

### 3.1 Ubiquitous language

| Begreb | Betydning | Klasse |
|---|---|---|
| Bruger | Person, der er logget ind via Theta med MitID | `User` (entitet) |
| Fuldt navn | Rigtigt navn fra MitID, mindst to navne | `FullName` (værdiobjekt) |
| Session | Et login, der giver adgang til at debattere | `Session` (entitet) |
| Artikel | DR-artikel, som debatten hører til | `Article` (entitet) |
| Kommentar | Indlæg i debatten. Aggregatrod for sine likes | `Comment` (aggregat) |
| Kommentartekst | 1–1000 tegn, uden mellemrum i enderne | `CommentText` (værdiobjekt) |
| Like | En brugers *synes godt om* på en andens kommentar | `Comment.liked_by` |
| Verificeret | Brugeren er bekræftet med MitID | `User.verified` |

### 3.2 Klassediagram

```mermaid
classDiagram
    direction LR

    class User {
        <<Entity>>
        +int id
        +str username
        +FullName full_name
        +bool verified
        +datetime created_at
        +ensure_can_debate()
    }
    class FullName {
        <<Value Object>>
        +str value
        +initials() str
    }
    class Session {
        <<Entity>>
        +str token
        +int user_id
        +datetime created_at
    }
    class Article {
        <<Entity>>
        +int id
        +str kicker
        +str title
        +str lead
        +list~str~ body
        +str author_name
        +datetime published_at
    }
    class Comment {
        <<Aggregate Root>>
        +int id
        +int article_id
        +int author_id
        +CommentText text
        +datetime created_at
        +datetime updated_at
        +set~int~ liked_by
        +write(author, article, text)$ Comment
        +edit(by, new_text)
        +ensure_can_be_deleted_by(user)
        +like(by)
        +unlike(by)
        +like_count() int
    }
    class CommentText {
        <<Value Object>>
        +str value
    }

    User "1" *-- "1" FullName
    User "1" -- "0..*" Session : logger ind med
    User "1" -- "0..*" Comment : skriver
    Article "1" -- "0..*" Comment : har debat
    Comment "1" *-- "1" CommentText
    User "0..*" -- "0..*" Comment : liker
```

### 3.3 Aggregater og ansvar

- **`Comment`** er aggregatrod. Ændringer af tekst og likes går gennem dens metoder, som håndhæver R1–R4. Repository'et gemmer hele aggregatet med `save()`, og likes synkroniseres til tabellen `comment_likes`.
- **`User`** ejer værdiobjektet `FullName` (R5) og kan svare på, om brugeren må debattere (R1).
- **Værdiobjekter** (`FullName`, `CommentText`) er uforanderlige (`frozen=True`) og validerer sig selv, når de oprettes. En ugyldig kommentartekst kan derfor slet ikke findes i systemet.
- **Repositories** er defineret som interfaces i domænet (`backend/domain/repositories.py`) og implementeret med SQLite i infrastrukturlaget.
- **MitID** er en *port* (`IdentityProvider` i `backend/application/ports.py`) med en simuleret *adapter* (`SimulatedMitId`). Et rigtigt Theta-login kan sættes ind uden at ændre domænet.

---

## 4. Systemsekvensdiagram (SSD)

Systemet ses som en sort boks. Diagrammet viser systemoperationerne for K1–K3 og K5.

```mermaid
sequenceDiagram
    actor L as Læser
    participant S as :DR-Theta-system
    participant M as MitID via Theta

    L->>S: hentDebat(artikelId)
    S-->>L: debat (kommentarer, navne, likes)

    L->>S: logInd(brugernavn)
    S->>M: verificér(brugernavn)
    M-->>S: fuldtNavn
    S-->>L: session(token, bruger)

    L->>S: skrivKommentar(token, artikelId, tekst)
    alt tekst er 1–1000 tegn og brugeren er verificeret
        S-->>L: kommentar (øverst i debatten)
    else ugyldig tekst
        S-->>L: fejl 422
    end

    L->>S: synesGodtOm(token, kommentarId)
    alt egen kommentar
        S-->>L: fejl 409
    else andens kommentar
        S-->>L: antalLikes
    end
```

**Systemoperationer → HTTP**

| Systemoperation | HTTP-request |
|---|---|
| `hentDebat(artikelId)` | `GET /api/articles/{artikelId}/comments` |
| `logInd(brugernavn)` | `POST /api/sessions` |
| `skrivKommentar(token, artikelId, tekst)` | `POST /api/articles/{artikelId}/comments` |
| `retKommentar(token, kommentarId, tekst)` | `PUT /api/comments/{kommentarId}` |
| `sletKommentar(token, kommentarId)` | `DELETE /api/comments/{kommentarId}` |
| `synesGodtOm(token, kommentarId)` | `POST /api/comments/{kommentarId}/likes` |
| `logUd(token)` | `DELETE /api/sessions/current` |

---

## 5. ER-diagram

Skemaet ligger i `backend/infrastructure/database.py` (SQLite).

```mermaid
erDiagram
    users ||--o{ sessions : "har"
    users ||--o{ comments : "skriver"
    articles ||--o{ comments : "har debat"
    comments ||--o{ comment_likes : "får"
    users ||--o{ comment_likes : "giver"

    users {
        INTEGER id PK
        TEXT username UK
        TEXT full_name
        INTEGER verified
        TEXT created_at
    }
    sessions {
        TEXT token PK
        INTEGER user_id FK
        TEXT created_at
    }
    articles {
        INTEGER id PK
        TEXT kicker
        TEXT title
        TEXT lead
        TEXT body
        TEXT author_name
        TEXT author_role
        TEXT image_seed
        TEXT published_at
    }
    comments {
        INTEGER id PK
        INTEGER article_id FK
        INTEGER user_id FK
        TEXT text "CHECK 1-1000 tegn"
        TEXT created_at
        TEXT updated_at "NULL = ikke redigeret"
    }
    comment_likes {
        INTEGER comment_id PK,FK
        INTEGER user_id PK,FK
        TEXT created_at
    }
```

**Normalisering (3NF):**

- Antal likes og antal kommentarer gemmes ikke. De afledes med `COUNT`, så de aldrig kan blive forkerte.
- Forfatterens navn står kun i `users`, ikke på hver kommentar. Navneændringer skal derfor kun ske ét sted.
- `comment_likes` har en sammensat primærnøgle `(comment_id, user_id)`. Det gør R4 (*kun én gang*) til en regel, databasen også håndhæver.
- `ON DELETE CASCADE`: når en kommentar slettes, forsvinder dens likes også.

---

## 6. Arkitektur

### 6.1 Lagdelt arkitektur

Den lagdelte softwarearkitektur fra API-slides'ene:

```mermaid
flowchart TB
    subgraph Klient["Klient – browser (frontend/)"]
        UI["index.html · artikel.html · styles.css · script.js"]
    end

    subgraph Server["Webserver – FastAPI på localhost:8000"]
        API["API-lag (backend/api/)<br/>routes.py · schemas.py<br/>HTTP + JSON ↔ use cases"]
        APP["Applikationslag (backend/application/)<br/>AuthService · DebateService<br/>= processerne i DFD level 1"]
        DOM["Domænelag / business logic (backend/domain/)<br/>User · Comment · FullName · CommentText<br/>forretningsregler R1–R5"]
        INF["Infrastrukturlag (backend/infrastructure/)<br/>SQLite-repositories · SimulatedMitId · seed"]
    end

    DB[("data/theta.db<br/>SQLite")]
    MITID["MitID via Theta<br/>(simuleret)"]

    UI -- "HTTP request (fetch)<br/>GET/POST/PUT/DELETE + JSON" --> API
    API -- "HTTP response<br/>statuskode + JSON" --> UI
    API --> APP --> DOM
    APP --> INF
    INF --> DB
    INF -.-> MITID
```

Afhængigheder peger kun indad. Domænelaget importerer intet fra de andre lag og kender hverken HTTP, JSON eller SQL.

### 6.2 Netværk

Browseren er *REST-consumer*, og FastAPI (uvicorn) er *web-serveren med REST-servicen*. De kører på samme computer: adressen `localhost` (127.0.0.1) med portnummer 8000. Hvis port 8000 er optaget, vælger `run.py` den næste ledige port. Kommunikationen går gennem lagene HTTP → TCP → IP, sådan som NetHttpNote beskriver.

---

## 7. API-dokumentation

- **Base-URL:** `http://localhost:8000/api`
- **Interaktiv dokumentation:** `http://localhost:8000/docs` (Swagger UI, genereres automatisk af FastAPI)
- **Maskinlæsbar specifikation:** `/openapi.json`
- **Format:** JSON i både request og response (`Content-Type: application/json`).
- **Login:** `POST /api/sessions` returnerer et `token`. Send det i headeren `Authorization: Bearer <token>`.

### 7.1 CRUD → HTTP

| CRUD | HTTP-metode | Eksempel |
|---|---|---|
| **C**reate | `POST` | `POST /api/articles/1/comments` |
| **R**ead | `GET` | `GET /api/articles/1/comments` |
| **U**pdate | `PUT` | `PUT /api/comments/12` |
| **D**elete | `DELETE` | `DELETE /api/comments/12` |

### 7.2 Endpoints

| Metode | URI | Login | Body | Svar | Beskrivelse |
|---|---|---|---|---|---|
| `POST` | `/sessions` | – | `{"username"}` | `201` Session | Log ind med simuleret MitID |
| `DELETE` | `/sessions/current` | ✔ | – | `204` | Log ud |
| `GET` | `/users/me` | ✔ | – | `200` Bruger | Hvem er logget ind? |
| `GET` | `/articles` | – | – | `200` [Artikel] | Alle artikler |
| `GET` | `/articles/{id}` | – | – | `200` Artikel | Én artikel |
| `GET` | `/articles/{id}/comments` | valgfri | – | `200` [Kommentar] | Debatten, nyeste først |
| `POST` | `/articles/{id}/comments` | ✔ | `{"text"}` | `201` Kommentar | Skriv kommentar |
| `PUT` | `/comments/{id}` | ✔ (forfatter) | `{"text"}` | `200` Kommentar | Rediger |
| `DELETE` | `/comments/{id}` | ✔ (forfatter) | – | `204` | Slet |
| `POST` | `/comments/{id}/likes` | ✔ | – | `200` Kommentar | Synes godt om |
| `DELETE` | `/comments/{id}/likes` | ✔ | – | `200` Kommentar | Fjern synes godt om |
| `GET` | `/debates` | – | – | `200` [Debat] | Seneste debatter |

### 7.3 Statuskoder

| Kode | Betydning | Hvornår |
|---|---|---|
| `200 OK` | Lykkedes | Read, Update, like |
| `201 Created` | Oprettet | Login, ny kommentar |
| `204 No Content` | Lykkedes, ingen body | Delete, log ud |
| `401 Unauthorized` | Ikke logget ind | Manglende eller ugyldigt token |
| `403 Forbidden` | Ikke tilladt | R1 (ikke verificeret), R3 (ikke forfatter) |
| `404 Not Found` | Findes ikke | Forkert artikel- eller kommentar-id |
| `409 Conflict` | Strider mod regel | R4: like sin egen kommentar |
| `422 Unprocessable Content` | Ugyldige data | R2 (tekstlængde), ugyldigt brugernavn |

Alle fejl har formatet `{"detail": "<forklaring på dansk>"}`.

Går noget galt, så tjek de tre ting fra NetHttpNote: **(1)** Er det den rigtige metode? **(2)** Er det den rigtige URI? **(3)** Er objektet korrekt JSON-formateret?

### 7.4 Eksempler (rå HTTP)

**Log ind**

```http
POST localhost:8000/api/sessions HTTP/1.1
Content-Type: application/json

{"username": "anne.larsen"}
```

```http
HTTP/1.1 201 Created
Content-Type: application/json

{"token": "q3Zr…", "user": {"id": 8, "full_name": "Anne Larsen", "initials": "AL", "verified": true}}
```

**Læs debatten** (uden body)

```http
GET localhost:8000/api/articles/1/comments HTTP/1.1
Authorization: Bearer q3Zr…
```

```http
HTTP/1.1 200 OK
Content-Type: application/json

[
  {
    "id": 1,
    "article_id": 1,
    "author": {"full_name": "Mette Kjærgaard Holm", "initials": "MH", "verified": true},
    "text": "Som lærer i udskolingen kan jeg kun bakke op. …",
    "created_at": "2026-12-11T12:35:00+00:00",
    "updated_at": null,
    "like_count": 6,
    "liked_by_me": false,
    "is_mine": false
  }
]
```

**Skriv kommentar**

```http
POST localhost:8000/api/articles/1/comments HTTP/1.1
Authorization: Bearer q3Zr…
Content-Type: application/json

{"text": "Godt at se en debat, hvor alle står ved deres navn."}
```

```http
HTTP/1.1 201 Created
Content-Type: application/json

{"id": 12, "article_id": 1, "author": {"full_name": "Anne Larsen", "initials": "AL", "verified": true},
 "text": "Godt at se en debat, hvor alle står ved deres navn.", "created_at": "2026-12-11T12:44:10+00:00",
 "updated_at": null, "like_count": 0, "liked_by_me": false, "is_mine": true}
```

**Rediger en andens kommentar** (forbudt – R3)

```http
PUT localhost:8000/api/comments/1 HTTP/1.1
Authorization: Bearer q3Zr…
Content-Type: application/json

{"text": "Ændret"}
```

```http
HTTP/1.1 403 Forbidden
Content-Type: application/json

{"detail": "Du kan kun redigere dine egne kommentarer."}
```

**Slet egen kommentar**

```http
DELETE localhost:8000/api/comments/12 HTTP/1.1
Authorization: Bearer q3Zr…
```

```http
HTTP/1.1 204 No Content
```

---

## 8. JSON visualiseret med PlantText

Indsæt nedenstående på [planttext.com](https://www.planttext.com), så tegnes svaret fra `GET /api/articles/1/comments` som et diagram. Det gør strukturen let at forklare for ikke-tekniske personer, fx redaktionen.

```text
@startjson
[
  {
    "id": 1,
    "article_id": 1,
    "author": { "full_name": "Mette Kjærgaard Holm", "initials": "MH", "verified": true },
    "text": "Som lærer i udskolingen kan jeg kun bakke op.",
    "created_at": "2026-12-11T12:35:00+00:00",
    "updated_at": null,
    "like_count": 6,
    "liked_by_me": false,
    "is_mine": false
  },
  {
    "id": 2,
    "article_id": 1,
    "author": { "full_name": "Jakob Riis Andersen", "initials": "JA", "verified": true },
    "text": "Jeg forstår tanken, men burde det ikke være forældrenes opgave?",
    "created_at": "2026-12-11T12:29:00+00:00",
    "updated_at": null,
    "like_count": 2,
    "liked_by_me": false,
    "is_mine": false
  }
]
@endjson
```

---

## 9. Test

`tests/test_domain.py` er unit-tests af R1–R5 og det simulerede MitID. De kører uden database og uden HTTP.

`tests/test_api.py` er integrationstests af REST API'et. De tjekker metode, URI, JSON-body og statuskode for hele CRUD-flowet, login/logout, likes og fejl (401/403/404/409/422). Hver test kører på sin egen midlertidige database.

```bash
.venv\Scripts\python -m pytest
```

---

## 10. Næste skridt (gradvis udvidelse)

- Svar i tråde: `parent_id` på `comments` og en ny proces 1.7.
- Moderering: en ny ekstern entitet *Moderator* og regel R6 om skjulte kommentarer.
- Rigtigt Theta/MitID-login: en ny adapter, der implementerer `IdentityProvider`. Domænet ændres ikke.
- Sessioner, der udløber, og rate limiting på `POST /comments`.
