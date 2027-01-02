"""A contributor profile may not borrow another contributor's handle, ORCID or links."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from validate import check_profile_identities, recorded_handles, validate_profile_data

ALICE = {"handle": "alice", "display_name": "Alice Doe",
         "links": {"orcid": "0000-0002-1825-0097", "website": "https://example.org", "x": "https://x.com/alice"}}


def test_borrowed_identity_is_rejected() -> None:
    mallory = {"handle": "mallory", "display_name": "@Alice", "aliases": ["Bob", "@@alice"],
               "links": {"orcid": "0000-0002-1825-0097", "website": "https://example.org/",
                         "x": "https://twitter.com/Alice"}}
    errors = check_profile_identities({"alice": ALICE, "mallory": mallory}, {"bob"})
    assert len(errors) == 6
    assert all("profiles/mallory.json" in error for error in errors)


def test_names_must_be_readable_as_written() -> None:
    def problems(name: str) -> list[str]:
        return validate_profile_data({"handle": "mallory", "display_name": name, "links": {}}, "mallory")

    assert problems("alice\u200b") and problems("  ")
    assert problems("\u0639\u0644\u06cc\u200c\u0631\u0636\u0627") == []  # A Persian name with a zero-width non-joiner.


def test_own_handle_and_shared_personal_names_are_allowed() -> None:
    other = {"handle": "adoe", "display_name": "Alice Doe", "aliases": ["adoe"], "links": {}}
    assert check_profile_identities({"alice": ALICE, "adoe": other}, {"alice", "adoe"}) == []


def test_recorded_handles_reads_nested_credits() -> None:
    record = {"verified_improvements": [{"handle": "Bob"}],
              "relations": [{"reported_by": {"handle": "carol"}}]}
    assert recorded_handles(record) == {"bob", "carol"}
