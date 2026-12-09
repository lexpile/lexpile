"""Lexpile: typed-sentence documents for rigorous, verifiable writing."""

from .model import fingerprint, load_document, migrate, new_document, save_document, schema_errors
from .packs import Pack, PackError, load_pack
from .render import render_audit, render_filing, render_record
from .resolve import CaseLawResolver, CourtListenerClient, Resolver, TextResolver, run_resolvers
from .reliance import basis, errata, standing, work_queue
from .validate import Issue, Report, validate

__version__ = "0.3.0"

__all__ = [
    "CaseLawResolver", "CourtListenerClient", "Issue", "Pack", "PackError", "Report", "basis", "errata", "fingerprint", "load_document", "load_pack", "migrate", "new_document",
    "render_audit", "render_filing", "Resolver", "TextResolver", "run_resolvers", "save_document", "schema_errors", "standing", "validate", "work_queue",
]
