"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take what you can from this tray and pass the rest to ``self.next``.
        If the rest of the chain fails, take one note fewer and try again
        (so 60 from one 50 and three 20s becomes 20 + 20 + 20).
        Raise CannotDispenseError if the chain cannot make the amount.
        """
        if amount == 0:
            return {}
        for notes in range(min(self.count, amount // self.denomination), -1, -1):
            rest = amount - notes * self.denomination
            if rest == 0:
                rest_plan: dict[int, int] = {}
            elif self.next is None:
                continue
            else:
                try:
                    rest_plan = self.next.plan(rest)
                except CannotDispenseError:
                    continue
            result = {self.denomination: notes} if notes else {}
            result.update(rest_plan)
            return result
        raise CannotDispenseError(f"cannot make {amount} from the notes left")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        self._trays: dict[int, Tray] = {
            denomination: Tray(denomination, count)
            for denomination, count in sorted(cash.items(), reverse=True)
        }
        self._head: Tray | None = None
        previous: Tray | None = None
        for tray in self._trays.values():
            if previous is None:
                self._head = tray
            else:
                previous.set_next(tray)
            previous = tray

    @property
    def balance(self) -> int:
        return sum(t.denomination * t.count for t in self._trays.values())

    def notes(self) -> dict[int, int]:
        return {denomination: tray.count for denomination, tray in self._trays.items()}

    def withdraw(self, amount: int) -> dict[int, int]:
        if not isinstance(amount, int) or isinstance(amount, bool) or amount <= 0:
            raise ValueError("amount must be a positive integer")
        if amount > self.balance:
            raise InsufficientFundsError(f"requested {amount}, but the ATM holds {self.balance}")
        if self._head is None:
            raise CannotDispenseError(f"cannot make {amount}")
        plan = self._head.plan(amount)  # raises CannotDispenseError before anything is taken
        for denomination, notes in plan.items():
            self._trays[denomination].count -= notes
        return plan
