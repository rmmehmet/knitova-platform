"""Errors raised by the Knit Engine."""


class KnitEngineError(Exception):
    """Base class for every Knit Engine error."""


class DimensionError(KnitEngineError):
    """The requested size cannot be knitted with the given gauge and repeat."""
