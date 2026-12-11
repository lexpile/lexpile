"""patents: write an office action response as a short Python script.

The record is loaded once into a ``Matter``. Facts about it are built from
pincites and checked as they are built. A strategy is a few lines that attack
the examiner's points or amend the claims. ``check`` says what still stands,
and ``compile`` produces an Lexpile document if nothing is wrong.
"""
from .compare import compare, table
from .errors import (DoesNotCompile, InsufficientArgument, NotOfRecord, NotSupported, PatentsError,
                     QuoteNotFound)
from .estimators import Estimate, Evidence, base_rate, register as register_estimator, wilson
from .exegize import Exegesis, check_citations, exegize
from .facts import Definition  # noqa: E402  lane FIXES: claim construction only by verbatim definition
from .facts import Inference  # noqa: E402  lane INFER: the author's own reasoning, counted and judged
from .facts import (NAMED, Absent, AmendSpecification, Argue, Asserted, ByAmendment, ClaimConstruction,
                    CorrectedDrawings, CureByAmendment, DefeatsReference, DefiniteAsWritten, Depicts,
                    EligibleNoException, EligiblePracticalApplication, EligibleSignificantlyMore, EnablementShown,
                    Filed, FinalityPremature, ObjectionNotInRecord, HoldInAbeyance, IndefinitenessCured, MeansPlusFunctionSupported,
                    Mischaracterized, MissingElement, MissingLimitation, NoRationale, ObjectionCured,
                    ObjectionTraversed, PatentablyDistinct, PrimaFacieNotMade, Rebuts, Recites, Teaches, TeachesAway,
                    TerminalDisclaimer, TerminalDisclaimerFiled, Traverse, WrittenDescriptionShown)
from .judge import KINDS, LOOKUPS, Question, TrackRecord, Verdict, lenient, use_judge, use_record
from .model import (Claim, Element, Record, ExaminerReply, ExaminerSays, Feature, Finding, Item, Mapping, Matter,
                    Pincite, PriorArgument, PriorRound, Rationale, Reference, Rejection, StageRecord,
                    Translation, pincite)
from .parse import NotClaimWording, coverage, parse, parse_claims
from .prose import prose
from .response import Issue, Report, Response, SurveyResult, pull_up_options
from .review import REVIEW_CERTIFICATE_WORDING, Review, normalize_reply, review  # noqa: E402  lane REVIEW

__version__ = "0.3.1"

__all__ = [
    "Absent", "Asserted", "ByAmendment", "Claim", "DefeatsReference", "DoesNotCompile", "Element",
    "Estimate", "Evidence", "ExaminerSays", "InsufficientArgument", "Issue", "Mapping", "Matter",
    "Mischaracterized", "MissingElement", "MissingLimitation", "NoRationale", "NotOfRecord",
    "NotSupported", "PatentsError", "Pincite", "Question", "Rationale", "Reference", "Rejection",
    "Report", "Response", "QuoteNotFound", "Teaches", "TeachesAway", "TrackRecord", "Verdict", "base_rate",
    "AmendSpecification", "CorrectedDrawings", "CureByAmendment", "Depicts", "ExaminerReply", "Feature",
    "Finding", "SurveyResult", "HoldInAbeyance", "Item", "KINDS", "PriorArgument", "PriorRound", "Rebuts", "Recites",
    "StageRecord", "TerminalDisclaimer", "Translation", "Traverse", "pull_up_options",
    "Argue", "Filed", "LOOKUPS", "Record", "use_record", "NAMED", "ClaimConstruction", "DefiniteAsWritten", "EligibleNoException",
    "EligiblePracticalApplication", "EligibleSignificantlyMore", "EnablementShown", "FinalityPremature", "ObjectionNotInRecord",
    "IndefinitenessCured", "MeansPlusFunctionSupported", "ObjectionCured", "ObjectionTraversed", "PatentablyDistinct",
    "PrimaFacieNotMade", "TerminalDisclaimerFiled", "WrittenDescriptionShown", "Definition", "Inference",
    "check_citations", "compare", "coverage", "exegize", "Exegesis", "lenient", "NotClaimWording", "parse", "parse_claims", "pincite", "prose", "register_estimator", "table", "use_judge", "wilson",
    "review", "Review", "normalize_reply", "REVIEW_CERTIFICATE_WORDING",
]
