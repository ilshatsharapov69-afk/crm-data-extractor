"""Data models for CRM extraction — mirrors client's data model."""

from datetime import datetime

from pydantic import BaseModel, Field


class ScheduleOfWork(BaseModel):
    """A single Schedule of Work record within a claim."""

    subject: str = ""
    status: str = ""
    schedule_name: str = ""
    scheduled_survey_date: str = ""
    detail_of_damage: str = ""
    contractor_net: str = ""
    contractor_gross: str = ""
    sell_net: str = ""
    sell_gross: str = ""


class ReferralInfo(BaseModel):
    """Referral partner details for a claim."""

    referred_by: str = ""
    lead_source: str = ""
    referral_partner_reference: str = ""
    referral_partners: str = ""
    referral_fee_value: str = ""
    referral_fee_paid: str = ""


class Claim(BaseModel):
    """A single CRM claim record with nested SOW and referral data."""

    ref_no: str
    status: str = ""
    claim_type: str = ""
    cancellation_reason: str = ""
    assigned_to: str = ""
    date_created: str = ""
    date_of_loss: str = ""
    peril: str = ""
    escape_of_water: str = ""
    survey_visit_date: str = ""
    letter_of_authority_signed: str = ""

    # Nested records
    schedules: list[ScheduleOfWork] = Field(default_factory=list)
    referral: ReferralInfo = Field(default_factory=ReferralInfo)

    # Metadata
    scraped_at: datetime = Field(default_factory=datetime.utcnow)


class FlatRow(BaseModel):
    """Flattened output row: one row per Schedule of Work."""

    claim_ref_no: str
    claim_status: str
    claim_type: str
    cancellation_reason: str
    assigned_to: str
    date_created: str
    date_of_loss: str
    peril: str
    escape_of_water: str
    survey_visit_date: str
    letter_of_authority_signed: str
    sow_subject: str
    sow_status: str
    schedule_name: str
    scheduled_survey_date: str
    detail_of_damage: str
    contractor_net: str
    contractor_gross: str
    sell_net: str
    sell_gross: str
    referred_by: str
    lead_source: str
    referral_partner_reference: str
    referral_partners: str
    referral_fee_value: str
    referral_fee_paid: str
    last_scraped: str


def flatten_claims(claims: list[Claim]) -> list[FlatRow]:
    """Flatten claims with nested SOW into one row per SOW."""
    rows: list[FlatRow] = []
    for claim in claims:
        if not claim.schedules:
            # Claim with no SOW — still include with empty SOW fields
            rows.append(_make_row(claim, ScheduleOfWork()))
        else:
            for sow in claim.schedules:
                rows.append(_make_row(claim, sow))
    return rows


def _make_row(claim: Claim, sow: ScheduleOfWork) -> FlatRow:
    return FlatRow(
        claim_ref_no=claim.ref_no,
        claim_status=claim.status,
        claim_type=claim.claim_type,
        cancellation_reason=claim.cancellation_reason,
        assigned_to=claim.assigned_to,
        date_created=claim.date_created,
        date_of_loss=claim.date_of_loss,
        peril=claim.peril,
        escape_of_water=claim.escape_of_water,
        survey_visit_date=claim.survey_visit_date,
        letter_of_authority_signed=claim.letter_of_authority_signed,
        sow_subject=sow.subject,
        sow_status=sow.status,
        schedule_name=sow.schedule_name,
        scheduled_survey_date=sow.scheduled_survey_date,
        detail_of_damage=sow.detail_of_damage,
        contractor_net=sow.contractor_net,
        contractor_gross=sow.contractor_gross,
        sell_net=sow.sell_net,
        sell_gross=sow.sell_gross,
        referred_by=claim.referral.referred_by,
        lead_source=claim.referral.lead_source,
        referral_partner_reference=claim.referral.referral_partner_reference,
        referral_partners=claim.referral.referral_partners,
        referral_fee_value=claim.referral.referral_fee_value,
        referral_fee_paid=claim.referral.referral_fee_paid,
        last_scraped=claim.scraped_at.isoformat(),
    )


# Column headers matching client's specification
SHEET_HEADERS = [
    "Claim Ref No", "Claim Status", "Claim Type", "Cancellation Reason",
    "Assigned To", "Date Created", "Date of Loss", "Peril",
    "Escape of Water", "Survey Visit Date", "Letter of Authority Signed",
    "SOW Subject", "SOW Status", "Schedule Name", "Scheduled Survey Date",
    "Detail of the Damage", "Contractor Net", "Contractor Gross",
    "Sell Net", "Sell Gross", "Referred By", "Lead Source",
    "Referral Partner Reference", "Referral Partners",
    "Referral Fee Value", "Referral Fee Paid", "Last Scraped Timestamp",
]
