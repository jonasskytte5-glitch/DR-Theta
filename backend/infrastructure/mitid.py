"""Simuleret ekstern entitet: 'MitID via Theta'.

I virkeligheden ville Theta returnere personens navn fra MitID. Her laver vi
et fuldt navn ud fra brugernavnet, så prototypen kan køre uden noget rigtigt login:
    "anne.larsen" -> "Anne Larsen"
    "mads"        -> "Mads <fiktivt efternavn>"
"""
from __future__ import annotations

import re

from ..application.ports import IdentityVerificationError
from ..domain.models import FullName

SURNAMES = ["Jensen", "Nielsen", "Hansen", "Pedersen", "Andersen", "Christensen", "Larsen", "Sørensen"]
LETTERS = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]")


def _stable_hash(text: str) -> int:
    h = 0
    for ch in text:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h


class SimulatedMitId:
    def verify(self, username: str) -> FullName:
        if len(LETTERS.findall(username or "")) < 2:
            raise IdentityVerificationError("Skriv et brugernavn på mindst 2 bogstaver.")

        local_part = username.split("@")[0]
        cleaned = re.sub(r"\d+", " ", local_part)
        parts = [p for p in re.split(r"[\s._-]+", cleaned) if LETTERS.search(p)]
        parts = [p[:1].upper() + p[1:].lower() for p in parts]

        if len(parts) == 1:
            parts.append(SURNAMES[_stable_hash(parts[0]) % len(SURNAMES)])
        return FullName(" ".join(parts))
