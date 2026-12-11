"""Fiktive eksempeldata. Indsættes kun, hvis databasen er tom."""
from __future__ import annotations

from datetime import timedelta

from ..domain.models import Article, Comment, CommentText, FullName, User, utc_now
from .database import Database
from .repositories import SqliteArticleRepository, SqliteCommentRepository, SqliteUserRepository

ARTICLES = [
    {
        "kicker": "Indland",
        "title": "Mobilen skal blive hjemme: Flere kommuner vil forbyde telefoner i hele skoletiden",
        "lead": "Elever i op mod 20 kommuner kan fra næste skoleår skulle aflevere mobilen ved skoledagens "
                "start. Tilhængerne taler om mere ro og leg i frikvartererne – kritikerne om symbolpolitik.",
        "body": [
            "På Nørrevang Skole har eleverne i et år lagt deres telefoner i et aflåst skab, når de møder ind "
            "klokken otte. De får dem først igen, når skoleklokken ringer ud. Og ifølge skoleleder Henrik Bech "
            "har det ændret mere end som så.",
            "– Frikvartererne larmer igen. Der bliver spillet bold og snakket på tværs af klasserne. Det havde vi "
            "ærligt talt glemt, hvordan lød, siger han.",
            "## Kommunerne følger trop",
            "Nu overvejer en lang række kommuner at gøre det samme. En rundspørge blandt landets skoleforvaltninger "
            "viser, at mindst 20 kommuner enten har besluttet eller er i gang med at undersøge et forbud, der "
            "gælder hele skoledagen – ikke kun i timerne.",
            "Kritikerne mener dog, at et forbud flytter et ansvar, der burde ligge hos forældrene. Elevrådsformand "
            "Ida Thomsen frygter desuden, at et totalforbud rammer de elever, der bruger telefonen til at holde "
            "styr på hverdagen.",
            "– Nogle af os bruger mobilen til kalender, lektier og til at skrive med vores forældre. Det er ikke "
            "kun TikTok, siger hun. Forslaget skal behandles i flere kommunalbestyrelser i løbet af foråret.",
        ],
        "author_name": "Sofie Lund Kragh",
        "author_role": "Uddannelsesreporter",
        "image_seed": "dr-theta-skole",
        "hours_ago": 4,
    },
    {
        "kicker": "Klima",
        "title": "Regeringen vil plante 250 millioner træer – men hvor skal de stå?",
        "lead": "Planen om ny skov kræver et areal på størrelse med Lolland. Landmænd, kommuner og naturfolk "
                "er uenige om, hvor træerne gør mest gavn.",
        "body": [
            "Det er en af de største naturplaner i nyere tid: 250 millioner nye træer over de næste 20 år.",
            "Men hvor de skal plantes, er langt fra afklaret. Flere kommuner peger på lavbundsjorde, mens "
            "landbruget frygter at miste dyrkningsjord.",
            "– Skov er ikke bare skov. Det betyder meget, om vi planter det rigtige sted, siger skovforsker "
            "Anna Vestergaard.",
        ],
        "author_name": "Jonas Bendtsen",
        "author_role": "Klimakorrespondent",
        "image_seed": "dr-theta-skov",
        "hours_ago": 6,
    },
    {
        "kicker": "Penge",
        "title": "Ny analyse: Hver tredje førstegangskøber får hjælp fra forældrene",
        "lead": "Forældrekøb og lån i familien er blevet almindeligt. Økonomer advarer om, at det skaber "
                "skævhed på boligmarkedet.",
        "body": [
            "En ny analyse viser, at 33 procent af førstegangskøberne har fået økonomisk hjælp fra familien.",
            "Hjælpen spænder fra et mindre beløb til udbetalingen til, at forældrene køber hele boligen.",
            "– Det er forståeligt, men det betyder også, at ens forældres økonomi i stigende grad afgør, hvor "
            "man kan bo, siger boligøkonom Peter Holm.",
        ],
        "author_name": "Mikkel Thorsen",
        "author_role": "Økonomikorrespondent",
        "image_seed": "dr-theta-bolig",
        "hours_ago": 8,
    },
    {
        "kicker": "Udland",
        "title": "Rekordmange europæere tager toget på ferie i år",
        "lead": "Nattog og nye forbindelser får flere til at droppe flyet. Men billetpriserne er stadig en "
                "hindring for mange.",
        "body": [
            "Antallet af solgte togbilletter til ferierejser i Europa er steget med 18 procent på et år.",
            "Især nattogene mellem Nordeuropa og Alperne er populære, og flere ruter er udsolgt måneder i forvejen.",
            "Forbrugerorganisationer efterlyser dog én fælles billetplatform, så det bliver nemmere at rejse på "
            "tværs af landegrænser.",
        ],
        "author_name": "Line Aagaard",
        "author_role": "Europakorrespondent",
        "image_seed": "dr-theta-tog",
        "hours_ago": 10,
    },
    {
        "kicker": "Kultur",
        "title": "Ny dansk dramaserie er solgt til 40 lande før premieren",
        "lead": "Serien er optaget i Vestjylland og har allerede vakt opsigt på internationale festivaler.",
        "body": [
            "Det er sjældent, at en dansk serie bliver solgt så bredt, før den overhovedet har haft premiere.",
            "Instruktøren fortæller, at det lokale miljø har været afgørende for seriens udtryk.",
            "Første afsnit har premiere i januar.",
        ],
        "author_name": "Karoline Due",
        "author_role": "Kulturredaktør",
        "image_seed": "dr-theta-serie",
        "hours_ago": 12,
    },
]

USERS = [
    ("mette.holm", "Mette Kjærgaard Holm"),
    ("jakob.andersen", "Jakob Riis Andersen"),
    ("fatima.el-amin", "Fatima El-Amin"),
    ("lars.ostergaard", "Lars Østergaard"),
    ("camilla.norgaard", "Camilla Brask Nørgaard"),
    ("henrik.bach", "Henrik Bach"),
    ("sara.lindholm", "Sara Lindholm"),
]

# (artikel-nr, bruger-nr, minutter siden, tekst, [bruger-nr der har liket])
COMMENTS = [
    (1, 0, 8, "Som lærer i udskolingen kan jeg kun bakke op. Vi har prøvet det i to måneder, og jeg har ikke set "
              "eleverne snakke så meget sammen i årevis.", [1, 2, 3, 4, 5, 6]),
    (1, 1, 14, "Jeg forstår tanken, men burde det ikke være forældrenes opgave? Skolen kan ikke løse alt, og et "
               "forbud lærer ikke børnene at bruge telefonen fornuftigt.", [3, 5]),
    (1, 2, 23, "Min datter går på en skole, der har haft forbud i et år. Hun var imod i starten, men i dag siger hun "
               "selv, at det er rart ikke at skulle holde øje med gruppechatten hele dagen.", [0, 1, 3, 4, 5, 6]),
    (1, 3, 31, "Hvad med elever med diabetes, der måler blodsukker via telefonen? Jeg håber, kommunerne husker "
               "undtagelserne, før de vedtager noget.", [0, 2, 4, 6]),
    (1, 4, 60, "Det bedste ved debatten her er faktisk, at man kan se, hvem man taler med. Man er uenige, men man er "
               "det ordentligt.", [0, 1, 2, 3, 5]),
    (2, 5, 21, "Plant dem på de lavbundsjorde, der alligevel ikke kan dyrkes ordentligt. Så får vi både skov og "
               "mindre udledning.", [6, 0]),
    (2, 6, 45, "Spændende plan, men jeg savner en plan for, hvem der skal passe skoven bagefter.", [5]),
    (3, 3, 70, "Vi fik selv hjælp til udbetalingen. Det føles uretfærdigt over for dem, der ikke har den mulighed.", [1]),
    (3, 1, 95, "Det har altid været sådan, at familien hjælper. Nu er beløbene bare større.", []),
    (4, 4, 130, "Tog til Wien i sommer med to børn. Langsomt, men en fantastisk oplevelse.", [0, 2]),
    (5, 6, 180, "Glæder mig! Dejligt at se Vestjylland på skærmen.", [3]),
]


def seed_database(db: Database) -> None:
    articles = SqliteArticleRepository(db)
    if articles.list():
        return

    users = SqliteUserRepository(db)
    comments = SqliteCommentRepository(db)
    now = utc_now()

    article_ids = []
    for a in ARTICLES:
        saved = articles.add(Article(
            id=0, kicker=a["kicker"], title=a["title"], lead=a["lead"], body=a["body"],
            author_name=a["author_name"], author_role=a["author_role"], image_seed=a["image_seed"],
            published_at=now - timedelta(hours=a["hours_ago"]),
        ))
        article_ids.append(saved.id)

    user_ids = [users.add(User(id=None, username=u, full_name=FullName(n), verified=True)).id for u, n in USERS]

    for article_no, user_no, minutes_ago, text, likers in COMMENTS:
        comments.add(Comment(
            id=None,
            article_id=article_ids[article_no - 1],
            author_id=user_ids[user_no],
            text=CommentText(text),
            created_at=now - timedelta(minutes=minutes_ago),
            liked_by={user_ids[i] for i in likers if i != user_no},
        ))
