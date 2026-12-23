"""FinAudit-Benchmark SEC EDGAR ingestion, verification, and Hugging Face export pipeline."""

__version__ = "1.0.0"
__author__ = "Robert Tolan"

from edgar_pipeline.models import (
    ALLOWED_UNITS,
    BenchmarkTask,
    ChunkProvenance,
    EvidenceItem,
    FilingManifest,
    ParsedFiling,
    RestatementFinding,
    TaskVerificationResult,
    VerificationCheck,
    VerificationReport,
    XBRLFact,
    accession_nodash,
    normalize_accession,
    normalize_cik,
)

__all__ = [
    "__version__",
    "__author__",
    "ALLOWED_UNITS",
    "BenchmarkTask",
    "ChunkProvenance",
    "EvidenceItem",
    "FilingManifest",
    "ParsedFiling",
    "RestatementFinding",
    "TaskVerificationResult",
    "VerificationCheck",
    "VerificationReport",
    "XBRLFact",
    "accession_nodash",
    "normalize_accession",
    "normalize_cik",
]
