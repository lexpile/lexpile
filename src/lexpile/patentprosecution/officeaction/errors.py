"""Errors raised while building facts and arguments. They play the part of compile errors."""


class PatentsError(Exception):
    """Base class. A strategy that raises one of these does not compile."""


class QuoteNotFound(PatentsError):
    """The quoted words are not at the cited place (mechanical check)."""


class NotOfRecord(PatentsError):
    """A fact cites a document that is not part of the matter's record."""


class NotSupported(PatentsError):
    """The judge found that the passage does not support the statement."""


class InsufficientArgument(PatentsError):
    """The judge found that the premises do not make out the argument."""


class DoesNotCompile(PatentsError):
    """The response has errors, so no document is produced."""

    def __init__(self, report):
        self.report = report
        super().__init__(str(report))


class WrongPinpoint(QuoteNotFound):
    """The quoted words are at another passage of the reference (e.g. the neighbouring one), not at the cited one."""


class ElisionDropsNegation(QuoteNotFound):
    """An elision leaves out a negation that the source's own gap text holds (model.ELISION_NEGATIONS)."""

