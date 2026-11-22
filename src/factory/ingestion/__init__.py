"""Existing project ingestion: repository intake, scanner, and AST mapper."""

from factory.ingestion.intake import IGNORED_DIRS, IntakeError, intake_repository, is_git_url
from factory.ingestion.scanner import FileSummary, RepoScan, render_repo_map, scan_repository

__all__ = [
    "FileSummary",
    "IGNORED_DIRS",
    "IntakeError",
    "RepoScan",
    "intake_repository",
    "is_git_url",
    "render_repo_map",
    "scan_repository",
]
