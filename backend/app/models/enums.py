import enum


class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    SHELTER_OWNER = "SHELTER_OWNER"
    ADOPTER = "ADOPTER"


class ShelterStatus(str, enum.Enum):
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"


class AnimalStatus(str, enum.Enum):
    AVAILABLE = "Available"
    RESERVED = "Reserved"
    ADOPTED = "Adopted"
    ARCHIVED = "Archived"


class ApplicationStatus(str, enum.Enum):
    PENDING = "Pending"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    WITHDRAWN = "Withdrawn"