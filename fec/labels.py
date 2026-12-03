"""Display labels for the FEC's coded enums."""

from enum import Enum


def label(member: Enum) -> str:
    words = member.name.replace("_", " ").lower().split()
    return " ".join("PAC" if word == "pac" else word.capitalize() for word in words)
