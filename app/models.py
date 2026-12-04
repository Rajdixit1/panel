
from typing import Literal
from datetime import date

from pydantic import (
    BaseModel,
    Field,
    EmailStr,
    HttpUrl,
    field_validator,
    model_validator
)


# ==========================================
# LOGIN MODEL
# ==========================================

class Credentials(BaseModel):

    username: str = Field(
        min_length=3,
        max_length=254
    )

    password: str = Field(
        min_length=10,
        max_length=128
    )


# ==========================================
# USER REGISTRATION MODEL
# ==========================================

class Registration(BaseModel):

    # Personal information

    email: EmailStr

    full_name: str = Field(
        min_length=2,
        max_length=100
    )

    phone: str = Field(
        pattern=r"^\+?[0-9 ()-]{10,20}$"
    )

    telegram: str = Field(
        default="",
        max_length=30
    )

    country: str = Field(
        default="",
        max_length=100
    )

    company: str = Field(
        default="",
        max_length=150
    )


    # Affiliate information

    experience: Literal[
        "",
        "beginner",
        "0-6 months",
        "6-12 months",
        "1-2 years",
        "2+ years"
    ] = ""


    traffic_sources: list[
        Literal[
            "Social Media",
            "Google Ads",
            "Facebook Ads",
            "Organic",
            "Email",
            "Other"
        ]
    ] = Field(
        default_factory=list,
        max_length=6
    )


    campaign_types: list[
        Literal[
            "CPI",
            "CPA",
            "CPL",
            "CPS",
            "CPC"
        ]
    ] = Field(
        default_factory=list,
        max_length=5
    )


    website: HttpUrl | None = None

    description: str = Field(
        default="",
        max_length=2000
    )


    # Account security

    password: str = Field(
        min_length=10,
        max_length=128
    )

    confirm_password: str = Field(
        min_length=10,
        max_length=128
    )

    terms_accepted: bool = False


    # ======================================
    # CLEAN TEXT FIELDS
    # ======================================

    @field_validator(
        "full_name",
        "phone",
        "telegram",
        "country",
        "company",
        "description",
        mode="before"
    )
    @classmethod
    def clean_text(cls, value):

        if isinstance(value, str):

            return value.strip()

        return value


    # ======================================
    # EMAIL NORMALIZATION
    # ======================================

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):

        if isinstance(value, str):

            return value.strip().lower()

        return value


    # ======================================
    # PHONE VALIDATION
    # ======================================

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value):

        digits = "".join(
            char for char in value
            if char.isdigit()
        )

        if not 10 <= len(digits) <= 15:

            raise ValueError(
                "Phone number must contain 10 to 15 digits"
            )

        return value


    # ======================================
    # OPTIONAL WEBSITE VALIDATION
    # ======================================

    @field_validator("website", mode="before")
    @classmethod
    def validate_website(cls, value):

        if isinstance(value, str):

            value = value.strip()

            if not value:

                return None

        return value


    # ======================================
    # REMOVE DUPLICATE SELECTIONS
    # ======================================

    @field_validator(
        "traffic_sources",
        "campaign_types"
    )
    @classmethod
    def remove_duplicates(cls, value):

        return list(dict.fromkeys(value))


    # ======================================
    # PASSWORD VALIDATION
    # ======================================

    @model_validator(mode="after")
    def check_password(self):

        if self.password != self.confirm_password:

            raise ValueError(
                "Passwords do not match"
            )

        return self


# ==========================================
# USER STATUS MODEL
# ==========================================

class UserStatusUpdate(BaseModel):

    status: Literal[
        "pending",
        "approved",
        "rejected",
        "blocked"
    ]

    reason: str = Field(
        default="",
        max_length=500
    )


# ==========================================
# USER PROFILE UPDATE MODEL
# ==========================================

class ProfileUpdate(BaseModel):

    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )

    phone: str | None = Field(
        default=None,
        pattern=r"^\+?[0-9 ()-]{10,20}$"
    )

    telegram: str | None = Field(
        default=None,
        max_length=30
    )

    country: str | None = Field(
        default=None,
        max_length=100
    )

    company: str | None = Field(
        default=None,
        max_length=150
    )

    experience: Literal[
        "",
        "beginner",
        "0-6 months",
        "6-12 months",
        "1-2 years",
        "2+ years"
    ] | None = None

    traffic_sources: list[
        Literal[
            "Social Media",
            "Google Ads",
            "Facebook Ads",
            "Organic",
            "Email",
            "Other"
        ]
    ] | None = Field(
        default=None,
        max_length=6
    )

    campaign_types: list[
        Literal[
            "CPI",
            "CPA",
            "CPL",
            "CPS",
            "CPC"
        ]
    ] | None = Field(
        default=None,
        max_length=5
    )

    website: HttpUrl | None = None

    description: str | None = Field(
        default=None,
        max_length=2000
    )


# ==========================================
# CAMPAIGN MODEL
# ==========================================

# ==========================================
# CAMPAIGN EVENT MODEL
# ==========================================

class CampaignEvent(BaseModel):

    code: Literal[
        "CONV",
        "E1",
        "E2",
        "E3",
        "E4",
        "E5",
        "E6"
    ]

    name: str = Field(
        min_length=1,
        max_length=100
    )

    revenue: float = Field(
        default=0,
        ge=0,
        le=1000000,
        allow_inf_nan=False
    )

    payout: float = Field(
        default=0,
        ge=0,
        le=1000000,
        allow_inf_nan=False
    )

    enabled: bool = True

    description: str = Field(
        default="",
        max_length=500
    )


# ==========================================
# ADVANCED CAMPAIGN MODEL
# ==========================================

class Campaign(BaseModel):

    # ======================================
    # BASIC INFORMATION
    # ======================================

    slug: str = Field(
        pattern=r"^[A-Za-z0-9_-]{1,64}$"
    )

    name: str = Field(
        min_length=1,
        max_length=150
    )

    advertiser: str = Field(
        default="",
        max_length=150
    )

    campaign_type: Literal[
        "CPI",
        "CPA",
        "CPL",
        "CPS",
        "CPC"
    ] = "CPA"

    description: str = Field(
        default="",
        max_length=5000
    )


    # ======================================
    # TRACKING CONFIGURATION
    # ======================================

    url: HttpUrl

    preview_url: HttpUrl | None = None


    # ======================================
    # REVENUE AND PAYOUT
    # ======================================

    revenue: float = Field(
        default=0,
        ge=0,
        le=1000000,
        allow_inf_nan=False
    )

    reward: float = Field(
        default=0,
        ge=0,
        le=1000000,
        allow_inf_nan=False
    )

    referral_reward: float = Field(
        ge=0,
        le=1000000,
        allow_inf_nan=False
    )

    currency: Literal[
        "INR",
        "USD",
        "EUR",
        "GBP",
        "AED"
    ] = "INR"


    # ======================================
    # COUNTRY TARGETING
    # ======================================

    countries: list[str] = Field(
        default_factory=list,
        max_length=250
    )


    # ======================================
    # OPERATING SYSTEM TARGETING
    # ======================================

    operating_systems: list[
        Literal[
            "Android",
            "iOS",
            "Windows",
            "macOS",
            "Linux",
            "Other"
        ]
    ] = Field(
        default_factory=list,
        max_length=6
    )


    # ======================================
    # DEVICE TARGETING
    # ======================================

    devices: list[
        Literal[
            "Mobile",
            "Desktop",
            "Tablet",
            "Other"
        ]
    ] = Field(
        default_factory=list,
        max_length=4
    )


    # ======================================
    # TRAFFIC SOURCE TARGETING
    # ======================================

    traffic_sources: list[
        Literal[
            "Social Media",
            "Google Ads",
            "Facebook Ads",
            "Organic",
            "Email",
            "Native Ads",
            "Display Ads",
            "Push Ads",
            "Incentivized",
            "Non-Incentivized",
            "Other"
        ]
    ] = Field(
        default_factory=list,
        max_length=11
    )


    # ======================================
    # CAMPAIGN CAPS
    # 0 = Unlimited
    # ======================================

    daily_click_cap: int = Field(
        default=0,
        ge=0,
        le=1000000000
    )

    daily_conversion_cap: int = Field(
        default=0,
        ge=0,
        le=1000000000
    )

    monthly_conversion_cap: int = Field(
        default=0,
        ge=0,
        le=1000000000
    )

    total_conversion_cap: int = Field(
        default=0,
        ge=0,
        le=1000000000
    )


    # ======================================
    # CAMPAIGN SCHEDULING
    # ======================================

    start_date: date | None = None

    end_date: date | None = None


    # ======================================
    # CONVERSION EVENTS
    # ======================================

    events: list[CampaignEvent] = Field(
        default_factory=list,
        max_length=7
    )


    # ======================================
    # AFFILIATE ACCESS CONTROL
    # ======================================

    access_type: Literal[
        "approval",
        "public",
        "private"
    ] = "approval"


    # ======================================
    # CAMPAIGN STATUS
    # ======================================

    campaign_status: Literal[
        "active",
        "paused",
        "draft",
        "archived"
    ] = "active"


    # ======================================
    # LEGACY CAMPAIGN FEATURES
    # ======================================

    telegram: str = Field(
        default="",
        max_length=150
    )

    steps: list[str] = Field(
        default_factory=list,
        max_length=4
    )


    # ======================================
    # CLEAN TEXT FIELDS
    # ======================================

    @field_validator(
        "slug",
        "name",
        "advertiser",
        "description",
        "telegram",
        mode="before"
    )
    @classmethod
    def clean_campaign_text(cls, value):

        if isinstance(value, str):

            return value.strip()

        return value


    # ======================================
    # NORMALIZE CAMPAIGN TYPE AND CURRENCY
    # ======================================

    @field_validator(
        "campaign_type",
        "currency",
        mode="before"
    )
    @classmethod
    def normalize_uppercase(cls, value):

        if isinstance(value, str):

            return value.strip().upper()

        return value


    # ======================================
    # NORMALIZE STATUS AND ACCESS TYPE
    # ======================================

    @field_validator(
        "campaign_status",
        "access_type",
        mode="before"
    )
    @classmethod
    def normalize_lowercase(cls, value):

        if isinstance(value, str):

            return value.strip().lower()

        return value


    # ======================================
    # OPTIONAL PREVIEW URL
    # ======================================

    @field_validator(
        "preview_url",
        mode="before"
    )
    @classmethod
    def validate_preview_url(cls, value):

        if isinstance(value, str):

            value = value.strip()

            if not value:

                return None

        return value


    # ======================================
    # OPTIONAL CAMPAIGN DATES
    # ======================================

    @field_validator(
        "start_date",
        "end_date",
        mode="before"
    )
    @classmethod
    def normalize_dates(cls, value):

        if isinstance(value, str):

            value = value.strip()

            if not value:

                return None

        return value


    # ======================================
    # COUNTRY CODE VALIDATION
    # ======================================

    @field_validator("countries")
    @classmethod
    def validate_countries(cls, values):

        countries = []

        for value in values:

            code = value.strip().upper()

            if (
                len(code) != 2
                or not code.isascii()
                or not code.isalpha()
            ):

                raise ValueError(
                    f"Invalid country code: {value}. "
                    "Use IN, US, GB etc."
                )

            countries.append(code)

        return list(dict.fromkeys(countries))


    # ======================================
    # REMOVE DUPLICATE TARGETING OPTIONS
    # ======================================

    @field_validator(
        "operating_systems",
        "devices",
        "traffic_sources"
    )
    @classmethod
    def remove_duplicates(cls, values):

        return list(dict.fromkeys(values))


    # ======================================
    # CLEAN CAMPAIGN STEPS
    # ======================================

    @field_validator("steps")
    @classmethod
    def validate_steps(cls, values):

        steps = []

        for value in values:

            value = value.strip()

            if len(value) > 500:

                raise ValueError(
                    "Campaign step cannot exceed 500 characters"
                )

            if value:

                steps.append(value)

        return steps


    # ======================================
    # VALIDATE CAMPAIGN CONFIGURATION
    # ======================================

    @model_validator(mode="after")
    def validate_campaign(self):

        # Validate campaign dates

        if (
            self.start_date
            and self.end_date
            and self.end_date < self.start_date
        ):

            raise ValueError(
                "End date cannot be before start date"
            )


        # Validate duplicate event codes

        event_codes = [
            event.code
            for event in self.events
        ]

        if len(event_codes) != len(set(event_codes)):

            raise ValueError(
                "Duplicate conversion event codes are not allowed"
            )


        # Validate conversion caps

        if (
            self.daily_conversion_cap > 0
            and self.monthly_conversion_cap > 0
            and self.daily_conversion_cap
                > self.monthly_conversion_cap
        ):

            raise ValueError(
                "Daily conversion cap cannot exceed monthly cap"
            )


        if (
            self.monthly_conversion_cap > 0
            and self.total_conversion_cap > 0
            and self.monthly_conversion_cap
                > self.total_conversion_cap
        ):

            raise ValueError(
                "Monthly conversion cap cannot exceed total cap"
            )


        if (
            self.daily_conversion_cap > 0
            and self.total_conversion_cap > 0
            and self.daily_conversion_cap
                > self.total_conversion_cap
        ):

            raise ValueError(
                "Daily conversion cap cannot exceed total cap"
            )


        return self
