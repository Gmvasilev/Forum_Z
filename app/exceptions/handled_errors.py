from exceptions.app_errors import AppError



"""
Exceptions intended for local handling.

Inherit from AppError to ensure they can fall back to the global
exception handler if not handled locally.
"""
    
    
    
class AccessTokenExpiredError(AppError):
    pass
class AccessTokenInvalidError(AppError):
    pass