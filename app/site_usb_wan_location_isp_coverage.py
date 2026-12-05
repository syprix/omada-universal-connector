"""Aggregate coverage of the vendor's USB WAN location and ISP choices."""
from __future__ import annotations

MAX_LOCATIONS = 256
MAX_ISP_ROWS = 4096
# OpenAPI documents ispInfo. OC200 6.3 can return the same choices as ispInLocation.
_ISP_LIST_FIELDS = {"ispInfo", "ispInLocation"}
_LOCATION_FIELDS = {"index", "name"} | _ISP_LIST_FIELDS



class UsbWanLocationIspError(ValueError):
    """The controller did not return a location and ISP catalog object."""


def _choice_fields_valid(row: dict) -> bool:
    index = row.get("index")
    return type(index) is int and -(2**31) <= index < 2**31 and isinstance(row.get("name"), str)


def project_usb_wan_location_isp(result: object) -> dict[str, object]:
    if not isinstance(result, dict):
        raise UsbWanLocationIspError("response_invalid")

    locations = result.get("locationAndIsp")
    data: dict[str, object] = {
        "catalog_state": "missing" if "locationAndIsp" not in result else
                         "null" if locations is None else "invalid",
        "location_count": None,
        "examined_location_count": 0,
        "examined_isp_count": 0,
        "invalid_location_count": 0,
        "invalid_isp_list_count": 0,
        "invalid_isp_count": 0,
        "unknown_field_count": len(result.keys() - {"locationAndIsp"}),
        "truncated": False,
    }
    if not isinstance(locations, list):
        return {"data": data, "partial": True}

    locations_examined = locations[:MAX_LOCATIONS]
    invalid_locations = invalid_isp_lists = invalid_isps = examined_isps = 0
    unknown_fields = len(result.keys() - {"locationAndIsp"})
    truncated = len(locations) > MAX_LOCATIONS
    for location in locations_examined:
        if not isinstance(location, dict):
            invalid_locations += 1
            continue
        invalid_locations += not _choice_fields_valid(location)
        unknown_fields += len(location.keys() - _LOCATION_FIELDS)
        isp_list_fields = location.keys() & _ISP_LIST_FIELDS
        if not isp_list_fields:
            continue
        if len(isp_list_fields) != 1:
            invalid_isp_lists += 1
            continue
        isps = location[isp_list_fields.pop()]
        if not isinstance(isps, list):
            invalid_isp_lists += 1
            continue
        remaining = MAX_ISP_ROWS - examined_isps
        truncated |= len(isps) > remaining
        inspected = isps[:remaining]
        examined_isps += len(inspected)
        for isp in inspected:
            if not isinstance(isp, dict):
                invalid_isps += 1
                continue
            invalid_isps += not _choice_fields_valid(isp)
            unknown_fields += len(isp.keys() - {"index", "name"})

    data.update(catalog_state="list", location_count=len(locations),
                examined_location_count=len(locations_examined), examined_isp_count=examined_isps,
                invalid_location_count=invalid_locations, invalid_isp_list_count=invalid_isp_lists,
                invalid_isp_count=invalid_isps, unknown_field_count=unknown_fields, truncated=truncated)
    return {"data": data, "partial": bool(
        truncated or invalid_locations or invalid_isp_lists or invalid_isps or unknown_fields)}
