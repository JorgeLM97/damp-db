"""Custom exception hierarchy for damp-db."""


class DampDbError(Exception):
    """Base class for user-facing damp-db errors."""


class MigrationNameError(DampDbError):
    """Raised when a migration filename or description is invalid."""


class MigrationConflictError(DampDbError):
    """Raised when duplicate migrations or ordering conflicts are detected."""


class MigrationApplyError(DampDbError):
    """Raised when applying a migration fails."""
