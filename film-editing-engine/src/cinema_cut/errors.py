class CinemaCutError(Exception):
    """Base error for expected application failures."""

class ToolMissingError(CinemaCutError):
    pass

class ValidationError(CinemaCutError):
    pass

class RightsGateError(CinemaCutError):
    pass

class RenderError(CinemaCutError):
    pass
