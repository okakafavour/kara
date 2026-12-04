
from dataclasses import dataclass
from enum import Enum


class ContactMatchStatus(Enum):
    FOUND = "found"
    AMBIGUOUS = "ambiguous"
    NOT_FOUND = "not_found"


@dataclass(frozen=True)
class ContactMatchResult:
    status: ContactMatchStatus
    contact_name: str | None = None
    candidates: tuple[str, ...] = ()


class ContactMatcher:
    """
    Matches a requested recipient against WhatsApp contact names.

    Matching is deliberately conservative:
    - Exact case-insensitive matches take precedence.
    - Partial matches are only suggestions.
    - Multiple partial matches are ambiguous.
    - No match never produces a guessed recipient.

    This class does not interact with WhatsApp or send messages.
    """

    def match(
        self,
        requested_name: str,
        contacts: list[str],
    ) -> ContactMatchResult:

        requested = self._normalize(requested_name)

        if not requested:
            return ContactMatchResult(
                status=ContactMatchStatus.NOT_FOUND,
            )

        valid_contacts = [
            contact.strip()
            for contact in contacts
            if isinstance(contact, str) and contact.strip()
        ]

        # Exact match takes precedence.
        exact_matches = [
            contact
            for contact in valid_contacts
            if self._normalize(contact) == requested
        ]

        if len(exact_matches) == 1:
            return ContactMatchResult(
                status=ContactMatchStatus.FOUND,
                contact_name=exact_matches[0],
            )

        if len(exact_matches) > 1:
            return ContactMatchResult(
                status=ContactMatchStatus.AMBIGUOUS,
                candidates=tuple(exact_matches),
            )

        # Search for partial matches without selecting one.
        partial_matches = [
            contact
            for contact in valid_contacts
            if requested in self._normalize(contact)
        ]

        if partial_matches:
            return ContactMatchResult(
                status=ContactMatchStatus.AMBIGUOUS,
                candidates=tuple(partial_matches),
            )

        return ContactMatchResult(
            status=ContactMatchStatus.NOT_FOUND,
        )

    @staticmethod
    def _normalize(value: str) -> str:
        return " ".join(value.casefold().split())
