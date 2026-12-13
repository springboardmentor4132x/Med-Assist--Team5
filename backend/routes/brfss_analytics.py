
from fastapi import APIRouter, Depends, HTTPException, status

from backend.database.models import User
from backend.services.security import get_current_user
from backend.services.brfss_analytics import get_brfss_summary


router = APIRouter(
    prefix="/analytics/brfss",
    tags=["BRFSS Population Health Analytics"],
)


def require_admin(
    current_user: User = Depends(get_current_user),
) -> User:
    if (current_user.role or "").lower() != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access is required.",
        )

    return current_user


@router.get("/summary")
def brfss_summary(
    _admin: User = Depends(require_admin),
):
    """
    Return descriptive population-level BRFSS health indicators.

    Administrator access only.
    This endpoint does not perform individual patient prediction.
    """

    try:
        return get_brfss_summary()

    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="BRFSS dataset is currently unavailable.",
        )

    except (ValueError, OSError):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to process BRFSS analytics.",
        )
