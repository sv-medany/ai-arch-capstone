"""Sign-in for staff. Customers have no account here."""
from ...shared.security.passwords import hash_password, password_matches
from ..domain.models import Staff
from ..domain.repositories import StaffRepository

NOBODY = hash_password("no such person")


class StaffService:
    def __init__(self, staff: StaffRepository):
        self.staff = staff

    def sign_in(self, username: str, password: str) -> Staff | None:
        """Takes as long for an unknown name as for a wrong password, so names can't be guessed."""
        found = self.staff.by_username(username.strip().lower())
        matches = password_matches(password, found[1] if found else NOBODY)
        return found[0] if found and matches else None

    def find(self, staff_id: str) -> Staff | None:
        return self.staff.by_id(staff_id)
