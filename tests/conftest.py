"""Shared fixtures and mock helpers for getem tests."""
import pytest

# OPA row fixture for 4401-11 WALNUT ST / WALNUT 44 LLC
OPA_ROW = {
    "parcel_number": "883110700",
    "location": "4401-11 WALNUT ST",
    "owner_1": "WALNUT 44 LLC",
    "owner_2": None,
    "house_number": 4401,
    "street_name": "WALNUT",
    "market_value": 2650000,
    "year_built": 1925,
    "zoning": "CMX3",
    "livable_area": 18000,
    "mailing_street": "1234 MAIN ST",
    "mailing_city_state": "PHILADELPHIA PA 19103",
}

LICENSE_ROW = {
    "licensenum": "905362",
    "legalname": "WALNUT 44 LLC",
    "licensetype": "Rental",
    "licensestatus": "Inactive",
    "expirationdate": "2025-09-30",
    "address": "4401 WALNUT ST",
    "opa_account_num": "883110700",
    "numberofunits": 32,
    "ownercontact1name": "Lee Silpe",
}

VIOLATION_ROW = {
    "casenumber": "CE-12345",
    "violationdesc": "FAILURE TO MAINTAIN",
    "violationdate": "2022-06-01",
    "status": "COMPLIED",
    "resolutiondate": "2022-08-15",
    "address": "4401-11 WALNUT ST",
    "ownername": "WALNUT 44 LLC",
}

PERMIT_ROW = {
    "permitnumber": "BP-99999",
    "permittype": "BUILDING",
    "permitdescription": "INTERIOR RENOVATION",
    "permitissuedate": "2023-03-10",
    "status": "COMPLETED",
    "address": "4401-11 WALNUT ST",
}


def carto_response(rows: list[dict]) -> dict:
    """Wrap rows in a Carto API response envelope."""
    return {"rows": rows, "time": 0.1, "fields": {}, "total_rows": len(rows)}
