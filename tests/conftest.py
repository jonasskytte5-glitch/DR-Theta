"""Fælles pytest-opsætning.

(Ingen pytest.ini i roden: mappen 'Guidelines ' har et mellemrum til sidst i navnet,
som får pytest til at fejle på Windows, når den scanner rodmappen.)
"""


def pytest_configure(config):
    # Starlettes TestClient advarer om en kommende httpx-ændring – irrelevant for projektet.
    config.addinivalue_line("filterwarnings", "ignore::DeprecationWarning:starlette.*")
    config.addinivalue_line("filterwarnings", "ignore::DeprecationWarning:fastapi.*")
    config.addinivalue_line("filterwarnings", "ignore:.*httpx.*")
