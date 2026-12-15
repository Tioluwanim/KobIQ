from enum import StrEnum


class Category(StrEnum):
    CAMPUS_DEAL = "campus_deal"
    AFFORDABLE_SERVICE = "affordable_service"
    GROUP_PURCHASE = "group_purchase"
    STUDENT_EARNING = "student_earning"
    SCHOLARSHIP_GRANT = "scholarship_grant"
    STUDENT_BUSINESS = "student_business"
    VERIFIED_VENDOR = "verified_vendor"


class Status(StrEnum):
    PENDING_REVIEW = "PENDING_REVIEW"
    PUBLISHED = "PUBLISHED"
    REJECTED = "REJECTED"
    REMOVED = "REMOVED"  # taken down by a moderator; final
    WITHDRAWN = "WITHDRAWN"  # withdrawn by the submitter; final


# States the submitter may still edit or withdraw.
OWNER_OPEN = (Status.PENDING_REVIEW, Status.PUBLISHED, Status.REJECTED)


class ReportReason(StrEnum):
    SCAM = "scam"
    MISLEADING = "misleading"
    OFFENSIVE = "offensive"
    UNAVAILABLE = "unavailable"
    OTHER = "other"


class ReportStatus(StrEnum):
    OPEN = "OPEN"
    DISMISSED = "DISMISSED"
    ACTIONED = "ACTIONED"
