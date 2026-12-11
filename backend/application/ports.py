"""Porte til eksterne systemer. Applikationen kender kun interfacet – ikke MitID/Theta selv."""
from __future__ import annotations

from typing import Protocol

from ..domain.models import FullName


class IdentityVerificationError(Exception):
    """Den eksterne identitetsudbyder kunne ikke verificere brugeren."""


class IdentityProvider(Protocol):
    """Ekstern entitet 'MitID via Theta': verificerer en person og returnerer det fulde navn."""

    def verify(self, username: str) -> FullName: ...
