class FinancialValidation(ValueError):
    """Static failure messages only; never carry source data or identifiers."""


class FinancialConflict(Exception):
    pass


class FinancialAccessDenied(Exception):
    pass
