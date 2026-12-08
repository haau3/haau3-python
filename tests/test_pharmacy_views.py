"""The pharmacy views: each matched HealthcareService as one row, with the plain values read from it and
from the Organization and store the page holds for it, what Medicare Part D says of it, and the networks
that list it; outcomes(), a search page's own OperationOutcomes; and the HealthcareService search
helper, which sends both includes a pharmacy search serves and nothing else."""

from __future__ import annotations

import dataclasses
import inspect
import re
from typing import Any

import generate
import pytest

import haau3
from haau3 import Haau3Error, PartDListing, PharmacyNetwork, PharmacyView, outcomes, pharmacy_views

from .helpers import REQUEST_ID, Client, Recorder, answer, example_answer, spec_operation, sync_client

BASE = "https://api.haau3.com/v1/fhir/r4"
CATEGORY = "http://terminology.hl7.org/CodeSystem/ndh-healthcare-service-category"
NPI = "http://hl7.org/fhir/sid/us-npi"
NUCC = "http://nucc.org/provider-taxonomy"
LISTING = "https://fhir.haau3.com/platform/StructureDefinition/part-d-listing"
NETWORK = "http://hl7.org/fhir/us/ndh/StructureDefinition/base-ext-network-reference"
EMPTY_SEARCH: Any = {"resourceType": "Bundle", "type": "searchset", "total": 0}
INCLUDES = ["HealthcareService:organization", "HealthcareService:location"]


def page(*entries: tuple[Any, str]) -> Any:
    """A search page: each entry at its address on the base, with its search mode."""

    def entry(resource: Any, mode: str) -> Any:
        found: Any = {"resource": resource, "search": {"mode": mode}}
        if isinstance(resource, dict) and resource.get("id"):
            found["fullUrl"] = f"{BASE}/{resource['resourceType']}/{resource['id']}"
        return found

    return {"resourceType": "Bundle", "type": "searchset", "entry": [entry(r, mode) for r, mode in entries]}


def pharmacy(npi: str, **more: Any) -> Any:
    """A pharmacy's service, naming its Organization and store by the NPI given."""
    return {
        "resourceType": "HealthcareService",
        "id": f"HealthcareService-{npi}",
        "active": True,
        "category": [{"coding": [{"system": CATEGORY, "code": "pharm", "display": "Pharmacy"}]}],
        "providedBy": {"reference": f"Organization/Organization-{npi}"},
        "location": [{"reference": f"Location/Location-{npi}"}],
        "name": f"Corner Pharmacy {npi}",
        **more,
    }


def organization(npi: str, **more: Any) -> Any:
    return {
        "resourceType": "Organization",
        "id": f"Organization-{npi}",
        "identifier": [{"system": NPI, "value": npi}],
        "name": f"Corner Pharmacy LLC {npi}",
        **more,
    }


def store(npi: str, **more: Any) -> Any:
    return {
        "resourceType": "Location",
        "id": f"Location-{npi}",
        "address": {"line": [f"{npi[-3:]} Main St"], "city": "Springfield", "state": "IL", "postalCode": "62701"},
        **more,
    }


def held(service: Any, org: Any, location: Any) -> list[tuple[Any, str]]:
    """A pharmacy with its Organization and store included, as a search with both includes answers it."""
    return [(service, "match"), (org, "include"), (location, "include")]


def one(service: Any, org: Any = None, location: Any = None) -> Any:
    """One pharmacy's page, with its Organization and store."""
    return page(*held(service, org or organization("1000000001"), location or store("1000000001")))


def row(service: Any, org: Any = None, location: Any = None) -> PharmacyView:
    [found] = pharmacy_views(one(service, org, location))
    return found


def listing(*parts: Any) -> Any:
    return {"url": LISTING, "extension": list(parts)}


def listed(value: bool, as_of: str = "2026-11", contract_year: str = "2027") -> Any:
    return listing(
        {"url": "listed", "valueBoolean": value},
        {"url": "asOf", "valueDate": as_of},
        {"url": "contractYear", "valueDate": contract_year},
    )


def network(reference: str, display: str | None = None) -> Any:
    value: Any = {"reference": reference}
    if display is not None:
        value["display"] = display
    return {"url": NETWORK, "valueReference": value}


def spec_pharmacies() -> Any:
    return example_answer(spec_operation("GET", "/v1/fhir/r4/HealthcareService"))


# --- the spec's own example answer -----------------------------------------------------------------


def test_the_spec_example_gives_each_pharmacy_a_row_with_its_npi_store_and_part_d_listing() -> None:
    answer_page = spec_pharmacies()
    rows = pharmacy_views(answer_page)
    matched = [e for e in answer_page["entry"] if e["search"]["mode"] == "match"]
    assert len(rows) == len(matched) > 1
    held_resources = [e["resource"] for e in answer_page["entry"]]
    for each in rows:
        assert each.npi is not None and len(each.npi) == 10 and each.npi.isdigit()
        assert each.organization is not None and each.organization.get("id") == f"Organization-pharmacy-{each.npi}"
        assert len(each.locations) == 1
        assert each.address is not None and each.address.get("postalCode", "").startswith("33131")
        assert each.name and each.phone and each.active is True
        assert each.specialties and all(coding.get("system") == NUCC for coding in each.specialties)
        assert each.part_d is not None
        assert len(each.part_d.as_of) == 7 and len(each.part_d.contract_year) == 4
        # A search not narrowed by `network` names none.
        assert (each.networks, each.preferred) == ((), None)
        # Each is the resource the page holds, not a copy.
        for resource in (each.service, each.organization, *each.locations):
            assert any(resource is held_resource for held_resource in held_resources)
    assert outcomes(answer_page) == []


# --- the plain values -------------------------------------------------------------------------------


def test_the_npi_is_the_organizations_identifier_in_the_npi_system_only_the_first_with_a_value() -> None:
    identifiers = [
        {"system": "http://example.com/store-number", "value": "42"},
        {"system": NPI},
        {"system": NPI, "value": ""},
        {"system": NPI, "value": "1000000002"},
    ]
    assert row(pharmacy("1000000001"), organization("1000000001", identifier=identifiers)).npi == "1000000002"
    other = [{"system": "http://example.com/store-number", "value": "1000000001"}]
    assert row(pharmacy("1000000001"), organization("1000000001", identifier=other)).npi is None
    blank = [{"system": NPI, "value": "  "}]
    assert row(pharmacy("1000000001"), organization("1000000001", identifier=blank)).npi is None


def test_the_name_is_the_services_or_else_the_organizations() -> None:
    assert row(pharmacy("1000000001")).name == "Corner Pharmacy 1000000001"
    assert row(pharmacy("1000000001", name="")).name == "Corner Pharmacy LLC 1000000001"
    assert row(pharmacy("1000000001", name="   ")).name == "Corner Pharmacy LLC 1000000001"
    unnamed = pharmacy("1000000001")
    del unnamed["name"]
    assert row(unnamed).name == "Corner Pharmacy LLC 1000000001"


def test_the_address_is_the_first_location_with_one_or_else_the_organizations_first() -> None:
    two_stores = pharmacy(
        "1000000001", location=[{"reference": "Location/bare"}, {"reference": "Location/Location-1000000001"}]
    )
    bare = {"resourceType": "Location", "id": "bare"}
    [first] = pharmacy_views(
        page(
            (two_stores, "match"),
            (organization("1000000001"), "include"),
            (bare, "include"),
            (store("1000000001"), "include"),
        )
    )
    assert first.address is not None and first.address.get("line") == ["001 Main St"]
    assert [location.get("id") for location in first.locations] == ["bare", "Location-1000000001"]

    org_address = {"line": ["9 Market Sq"], "city": "Springfield"}
    no_store_address = store("1000000001")
    del no_store_address["address"]
    with_org_address = organization("1000000001", address=[org_address, {"city": "Elsewhere"}])
    assert row(pharmacy("1000000001"), with_org_address, no_store_address).address == org_address
    empty = organization("1000000001", address=[{}, org_address])
    assert row(pharmacy("1000000001"), empty, store("1000000001", address={})).address == org_address
    # Both have one: the store's.
    both = row(pharmacy("1000000001"), organization("1000000001", address=[org_address]), store("1000000001")).address
    assert both is not None and both.get("line") == ["001 Main St"]
    assert row(pharmacy("1000000001"), organization("1000000001"), no_store_address).address is None


def test_the_phone_is_the_first_of_the_service_then_its_locations_then_its_organization() -> None:
    fax = {"system": "fax", "value": "555-0100"}
    service = pharmacy(
        "1000000001", telecom=[fax, {"system": "phone", "value": ""}, {"system": "phone", "value": "555-0101"}]
    )
    location = store("1000000001", telecom=[{"system": "phone", "value": "555-0102"}])
    org = organization("1000000001", telecom=[{"system": "phone", "value": "555-0103"}])
    assert row(service, org, location).phone == "555-0101"
    assert row(pharmacy("1000000001", telecom=[fax]), org, location).phone == "555-0102"
    assert row(pharmacy("1000000001"), org, store("1000000001")).phone == "555-0103"
    assert row(pharmacy("1000000001"), organization("1000000001"), store("1000000001")).phone is None


def test_active_is_what_the_service_says_and_none_when_it_says_nothing() -> None:
    assert row(pharmacy("1000000001", active=False)).active is False
    silent = pharmacy("1000000001")
    del silent["active"]
    assert row(silent).active is None
    assert row(pharmacy("1000000001", active="true")).active is None


def test_the_specialties_are_every_nucc_coding_in_order_and_no_other_systems() -> None:
    retail = {"system": NUCC, "code": "3336C0003X", "display": "Community/Retail Pharmacy"}
    general = {"system": NUCC, "code": "333600000X"}
    specialty = [
        {"coding": [general, {"system": "http://snomed.info/sct", "code": "264372000"}]},
        {"text": "no coding"},
        {"coding": [retail]},
    ]
    assert row(pharmacy("1000000001", specialty=specialty)).specialties == (general, retail)
    assert row(pharmacy("1000000001")).specialties == ()


# --- what Medicare Part D says ---------------------------------------------------------------------


def test_part_d_is_the_listings_three_parts_as_served_listed_or_not() -> None:
    assert row(pharmacy("1000000001", extension=[listed(True)])).part_d == PartDListing(
        listed=True, as_of="2026-11", contract_year="2027"
    )
    assert row(pharmacy("1000000001", extension=[listed(False, "2027-01")])).part_d == PartDListing(
        listed=False, as_of="2027-01", contract_year="2027"
    )


def test_part_d_is_none_not_known_when_the_service_carries_no_listing() -> None:
    assert row(pharmacy("1000000001")).part_d is None


def test_part_d_is_none_for_a_listing_missing_a_part_or_of_another_type_and_the_first_whole_one_is_read() -> None:
    missing = listing({"url": "listed", "valueBoolean": True}, {"url": "asOf", "valueDate": "2026-11"})
    wrong_type = listing(
        {"url": "listed", "valueString": "true"},
        {"url": "asOf", "valueDate": "2026-11"},
        {"url": "contractYear", "valueDate": "2027"},
    )
    quoted = listing(
        {"url": "listed", "valueBoolean": "true"},
        {"url": "asOf", "valueDate": "2026-11"},
        {"url": "contractYear", "valueDate": "2027"},
    )
    empty_date = listing(
        {"url": "listed", "valueBoolean": True},
        {"url": "asOf", "valueDate": ""},
        {"url": "contractYear", "valueDate": "2027"},
    )
    for bad in (missing, wrong_type, quoted, empty_date):
        assert row(pharmacy("1000000001", extension=[bad])).part_d is None
    first_whole = row(pharmacy("1000000001", extension=[missing, listed(False)])).part_d
    assert first_whole is not None and first_whole.listed is False
    # Two whole listings: the first.
    assert row(pharmacy("1000000001", extension=[listed(True), listed(False, "2026-12")])).part_d == PartDListing(
        listed=True, as_of="2026-11", contract_year="2027"
    )
    # A part repeated: the first of its url, so a first that is not usable leaves the listing unknown.
    listed_twice = listing(
        {"url": "listed", "valueString": "true"},
        {"url": "listed", "valueBoolean": True},
        {"url": "asOf", "valueDate": "2026-11"},
        {"url": "contractYear", "valueDate": "2027"},
    )
    assert row(pharmacy("1000000001", extension=[listed_twice])).part_d is None


def test_part_d_is_read_under_its_own_url_only() -> None:
    elsewhere = {**listed(True), "url": "https://example.com/StructureDefinition/part-d-listing"}
    assert row(pharmacy("1000000001", extension=[elsewhere])).part_d is None


# --- the networks that list it ---------------------------------------------------------------------


def test_each_part_d_network_is_named_with_its_plan_and_kind_read_from_its_id_and_its_display() -> None:
    service = pharmacy(
        "1000000001",
        extension=[
            listed(True),
            network("Organization/Organization-part-d-H2406-013-000-retail", "A plan: retail pharmacies, 2027"),
            network("Organization/Organization-part-d-H2406-013-000-preferred-retail"),
        ],
    )
    assert row(service).networks == (
        PharmacyNetwork(
            id="Organization-part-d-H2406-013-000-retail",
            name="A plan: retail pharmacies, 2027",
            plan="H2406-013-000",
            kind="retail",
        ),
        PharmacyNetwork(
            id="Organization-part-d-H2406-013-000-preferred-retail",
            name=None,
            plan="H2406-013-000",
            kind="preferred-retail",
        ),
    )


def test_an_absolute_or_versioned_reference_is_read_another_network_has_no_plan_or_kind_and_each_comes_once() -> None:
    service = pharmacy(
        "1000000001",
        extension=[
            network(f"{BASE}/Organization/Organization-part-d-S5743-001-000-mail-order"),
            network("Organization/Organization-part-d-S5743-001-000-mail-order/_history/2", "A plan: mail order, 2027"),
            network("Organization/Organization-ea579d05-454e-4359-8751-900c940a599a", "A directory network"),
            # Ids that only look like a Part D network's: a kind it does not have, a plan id of another shape.
            network("Organization/Organization-part-d-S5743-001-000-specialty"),
            network("Organization/Organization-part-d-S5743-1-0-retail"),
            network("Organization/Organization-part-d-S5743-001-000-retailx"),
            network("Organization/Organization-ea579d05-454e-4359-8751-900c940a599a", "Another name for it"),
            network("https://ehr.example/api/FHIR/R4/Organization/Organization-part-d-S5743-001-000-retail"),
        ],
    )
    assert row(service).networks == (
        PharmacyNetwork(
            id="Organization-part-d-S5743-001-000-mail-order",
            name="A plan: mail order, 2027",
            plan="S5743-001-000",
            kind="mail-order",
        ),
        PharmacyNetwork(
            id="Organization-ea579d05-454e-4359-8751-900c940a599a", name="A directory network", plan=None, kind=None
        ),
        PharmacyNetwork(id="Organization-part-d-S5743-001-000-specialty", name=None, plan=None, kind=None),
        PharmacyNetwork(id="Organization-part-d-S5743-1-0-retail", name=None, plan=None, kind=None),
        PharmacyNetwork(id="Organization-part-d-S5743-001-000-retailx", name=None, plan=None, kind=None),
        PharmacyNetwork(id="Organization-part-d-S5743-001-000-retail", name=None, plan="S5743-001-000", kind="retail"),
    )


def test_networks_are_read_from_ndhs_network_reference_only() -> None:
    elsewhere = {
        **network("Organization/Organization-part-d-H2406-013-000-preferred-retail"),
        "url": "http://example.com/StructureDefinition/network",
    }
    found = row(pharmacy("1000000001", extension=[elsewhere]))
    assert (found.networks, found.preferred) == ((), None)


def test_a_reference_that_names_no_organization_by_id_is_left_out() -> None:
    service = pharmacy(
        "1000000001",
        extension=[
            network("Location/Location-1000000001"),
            network("#contained"),
            network("Organization/Organization-part-d-H2406-013-000-retail\n"),
            {"url": NETWORK, "valueReference": {"identifier": {"value": "network-7"}}},
            {"url": NETWORK, "valueString": "Organization/Organization-part-d-H2406-013-000-retail"},
        ],
    )
    assert row(service).networks == ()


def test_preferred_says_whether_a_part_d_network_is_preferred_retail_or_preferred_mail_order() -> None:
    def preferred_of(*ids: str) -> bool | None:
        return row(pharmacy("1000000001", extension=[network(f"Organization/{i}") for i in ids])).preferred

    assert (
        preferred_of("Organization-part-d-H2406-013-000-retail", "Organization-part-d-H2406-013-000-preferred-retail")
        is True
    )
    assert (
        preferred_of(
            "Organization-part-d-H2406-013-000-mail-order", "Organization-part-d-H2406-013-000-preferred-mail-order"
        )
        is True
    )
    assert preferred_of("Organization-part-d-H2406-013-000-retail") is False
    assert preferred_of("Organization-part-d-H2406-013-000-mail-order") is False
    # Named by no network, or by networks that are not Part D's: not known.
    assert preferred_of() is None
    assert preferred_of("Organization-ea579d05-454e-4359-8751-900c940a599a") is None
    assert (
        preferred_of("Organization-ea579d05-454e-4359-8751-900c940a599a", "Organization-part-d-H2406-013-000-retail")
        is False
    )


# --- what the page holds -------------------------------------------------------------------------


def test_a_pharmacy_naming_an_organization_the_page_does_not_hold_raises_naming_the_helper() -> None:
    bundle = page((pharmacy("1000000001"), "match"), (store("1000000001"), "include"))
    with pytest.raises(
        Haau3Error, match=r"names an Organization the page does not hold.*search_healthcare_service_with_includes"
    ):
        pharmacy_views(bundle)


def test_a_pharmacy_naming_a_location_the_page_does_not_hold_raises_naming_the_helper() -> None:
    bundle = page((pharmacy("1000000001"), "match"), (organization("1000000001"), "include"))
    with pytest.raises(
        Haau3Error, match=r"names a Location the page does not hold.*search_healthcare_service_with_includes"
    ):
        pharmacy_views(bundle)


def test_the_spec_example_searched_without_its_includes_raises() -> None:
    answer_page = spec_pharmacies()
    self_link = next(link["url"] for link in answer_page["link"] if link["relation"] == "self")
    without = re.sub(r"&_include=[^&]*", "", self_link)
    bare: Any = {
        **answer_page,
        "link": [{"relation": "self", "url": without}],
        "entry": [e for e in answer_page["entry"] if e["search"]["mode"] == "match"],
    }
    with pytest.raises(
        Haau3Error, match=r"names an Organization the page does not hold.*search_healthcare_service_with_includes"
    ):
        pharmacy_views(bare)


def test_whether_a_missing_record_was_asked_for_is_read_from_the_pages_self_link() -> None:
    def missing_store(self_link: str | None = None) -> Any:
        bundle = page((pharmacy("1000000001"), "match"), (organization("1000000001"), "include"))
        if self_link is not None:
            bundle["link"] = [{"relation": "self", "url": self_link}]
        return bundle

    search = f"{BASE}/HealthcareService?service-category=pharm&location.address-postalcode=62701"
    # A pharmacy search that did not ask for the store's include, or a page that does not say: searched
    # without its includes.
    for self_link in (
        f"{search}&_include=HealthcareService%3Aorganization",
        f"{BASE}/HealthcareService?specialty=3336C0003X",
        None,
        "http://[not a url",
    ):
        with pytest.raises(Haau3Error, match="names a Location the page does not hold"):
            pharmacy_views(missing_store(self_link))
    # Asked for and still missing: left out, since the fix the message names would change nothing.
    [asked] = pharmacy_views(
        missing_store(f"{search}&_include=HealthcareService%3Aorganization&_include=HealthcareService%3Alocation")
    )
    assert (asked.locations, asked.npi) == ((), "1000000001")
    # A page from the directory's own search, which cannot ask for includes, never raises, whatever it holds.
    [directory] = pharmacy_views(missing_store(f"{BASE}/HealthcareService?location=Location/Location-6e138dc1"))
    assert directory.locations == ()
    # Both includes asked for in one value, separated by a comma.
    [comma_joined] = pharmacy_views(
        missing_store(f"{search}&_include=HealthcareService%3Aorganization%2CHealthcareService%3Alocation")
    )
    assert comma_joined.locations == ()
    # A self link a URL parser refuses, here for a port out of range, says nothing: today's rule.
    with pytest.raises(Haau3Error, match="names a Location the page does not hold"):
        pharmacy_views(missing_store("http://x:99999/HealthcareService?location=Location/x"))


def test_a_blank_reference_names_nothing_so_a_pharmacy_whose_reference_is_blank_does_not_raise() -> None:
    for blank in ("", "   "):
        service = pharmacy("1000000001", providedBy={"reference": blank})
        [found] = pharmacy_views(page((service, "match"), (store("1000000001"), "include")))
        assert found.organization is None


def test_a_record_held_where_fhirs_rules_do_not_find_it_is_said_so_rather_than_blamed_on_the_includes() -> None:
    # The store is held at another base than the service that names it relatively.
    elsewhere = page((pharmacy("1000000001"), "match"), (organization("1000000001"), "include"))
    elsewhere["entry"].append(
        {
            "fullUrl": "https://mirror.example/fhir/Location/Location-1000000001",
            "resource": store("1000000001"),
            "search": {"mode": "include"},
        }
    )
    with pytest.raises(Haau3Error, match="names a Location the page holds, but not where FHIR's rules for a Bundle"):
        pharmacy_views(elsewhere)
    # The service at no address of its own: a relative reference resolves against nothing.
    unaddressed = one(pharmacy("1000000001"))
    del unaddressed["entry"][0]["fullUrl"]
    with pytest.raises(Haau3Error, match="names an Organization the page holds, but not where"):
        pharmacy_views(unaddressed)
    # A version the page does not hold.
    versioned = one(
        pharmacy("1000000001", providedBy={"reference": "Organization/Organization-1000000001/_history/2"}),
        organization("1000000001", meta={"versionId": "1"}),
    )
    with pytest.raises(Haau3Error, match=r"the page holds, but not where .* and the version a reference names"):
        pharmacy_views(versioned)
    # An absolute reference on another server whose path holds a capitalised segment before the type.
    deep_base = page(
        (
            pharmacy(
                "1000000001",
                providedBy={"reference": "https://ehr.example/api/FHIR/R4/Organization/Organization-1000000001"},
            ),
            "match",
        ),
        (organization("1000000001"), "include"),
        (store("1000000001"), "include"),
    )
    deep_base["link"] = [
        {
            "relation": "self",
            "url": f"{BASE}/HealthcareService?service-category=pharm"
            "&_include=HealthcareService:organization&_include=HealthcareService:location",
        }
    ]
    with pytest.raises(Haau3Error, match="names an Organization the page holds, but not where"):
        pharmacy_views(deep_base)


def test_the_includes_are_blamed_not_the_addresses_when_the_page_holds_another_type_with_the_id() -> None:
    # The page holds a Location whose id is the one the Organization reference names.
    lookalike = page((pharmacy("1000000001"), "match"), (store("1000000001", id="Organization-1000000001"), "include"))
    with pytest.raises(Haau3Error, match="names an Organization the page does not hold"):
        pharmacy_views(lookalike)


def test_a_reference_to_another_type_the_page_does_not_hold_is_left_out_rather_than_raised_for() -> None:
    wrong_type = pharmacy(
        "1000000001",
        providedBy={"reference": "Practitioner/Practitioner-1"},
        location=[{"reference": "Organization/Organization-elsewhere"}, {"reference": "Location/Location-1000000001"}],
    )
    found = row(wrong_type)
    assert found.organization is None
    assert [location.get("id") for location in found.locations] == ["Location-1000000001"]
    # An absolute reference to another type, on a server whose path holds a capitalised segment: left out.
    absolute_wrong_type = pharmacy(
        "1000000001", providedBy={"reference": "https://ehr.example/api/FHIR/R4/Location/L9"}
    )
    [found_absolute] = pharmacy_views(page((absolute_wrong_type, "match"), (store("1000000001"), "include")))
    assert found_absolute.organization is None
    # A type name with something before it is no type: taken as the one it should be.
    glued = pharmacy("1000000001", providedBy={"reference": "https://example.org/fhir/xLocation/abc"})
    with pytest.raises(Haau3Error, match="names an Organization the page does not hold"):
        pharmacy_views(page((glued, "match"), (store("1000000001"), "include")))
    # A target whose type its address does not say is taken as the one it should be.
    by_uuid = pharmacy("1000000001", providedBy={"reference": "urn:uuid:3f2504e0-4f89-11d3-9a0c-0305e82c3301"})
    with pytest.raises(Haau3Error, match="names an Organization the page does not hold"):
        pharmacy_views(page((by_uuid, "match"), (store("1000000001"), "include")))


def test_a_service_that_is_not_a_pharmacy_leaves_out_what_the_page_does_not_hold() -> None:
    directory = {
        "resourceType": "HealthcareService",
        "id": "HealthcareService-0009bcae",
        "active": True,
        "location": [{"reference": "Location/Location-6e138dc1"}],
        "extension": [network("Organization/Organization-ea579d05-454e-4359-8751-900c940a599a")],
    }
    other_category = pharmacy("1000000003", category=[{"coding": [{"system": CATEGORY, "code": "prov"}]}])
    elsewhere = pharmacy(
        "1000000004", category=[{"coding": [{"system": "http://example.com/categories", "code": "pharm"}]}]
    )
    rows = pharmacy_views(page((directory, "match"), (other_category, "match"), (elsewhere, "match")))
    assert [(r.organization, r.locations, r.npi, r.address, r.part_d) for r in rows] == [
        (None, (), None, None, None)
    ] * 3
    assert [n.id for n in rows[0].networks] == ["Organization-ea579d05-454e-4359-8751-900c940a599a"]
    assert rows[0].preferred is None


def test_a_target_of_another_type_than_its_element_allows_is_left_out_and_the_page_kept() -> None:
    crossed = pharmacy(
        "1000000001",
        providedBy={"reference": "Location/Location-1000000001"},
        location=[{"reference": "Organization/Organization-1000000001"}],
    )
    first, second = pharmacy_views(
        page(
            *held(crossed, organization("1000000001"), store("1000000001")),
            *held(pharmacy("1000000002"), organization("1000000002"), store("1000000002")),
        )
    )
    assert (first.organization, first.locations, first.npi) == (None, (), None)
    assert second.npi == "1000000002"


def test_a_reference_by_identifier_alone_names_no_entry_and_does_not_raise() -> None:
    by_identifier = pharmacy("1000000001", providedBy={"identifier": {"system": NPI, "value": "1000000001"}})
    [found] = pharmacy_views(page((by_identifier, "match"), (store("1000000001"), "include")))
    assert found.organization is None
    assert found.address is not None and found.address.get("city") == "Springfield"


def test_a_contained_organization_and_store_are_found_in_the_service_and_a_contained_one_it_lacks_left_out() -> None:
    contained = pharmacy(
        "1000000001",
        contained=[organization("1000000001", id="org"), store("1000000001", id="store")],
        providedBy={"reference": "#org"},
        location=[{"reference": "#store"}, {"reference": "#gone"}],
    )
    [found] = pharmacy_views(page((contained, "match")))
    assert found.npi == "1000000001"
    assert [location.get("id") for location in found.locations] == ["store"]


def test_each_location_comes_once_in_the_order_the_service_names_them() -> None:
    service = pharmacy(
        "1000000001",
        location=[{"reference": "Location/b"}, {"reference": "Location/a"}, {"reference": f"{BASE}/Location/b"}],
    )
    [found] = pharmacy_views(
        page(
            (service, "match"),
            (organization("1000000001"), "include"),
            (store("1", id="a"), "include"),
            (store("2", id="b"), "include"),
        )
    )
    assert [location.get("id") for location in found.locations] == ["b", "a"]


def test_two_entries_a_reference_could_name_raise_as_resolve_does() -> None:
    twice = one(pharmacy("1000000001"))
    twice["entry"].append(
        {
            "fullUrl": f"{BASE}/Organization/Organization-1000000001",
            "resource": organization("1000000001"),
            "search": {"mode": "include"},
        }
    )
    with pytest.raises(Haau3Error, match="ambiguous"):
        pharmacy_views(twice)


def test_a_value_of_another_shape_than_fhir_gives_reads_as_absent_and_never_fails_the_page() -> None:
    odd = pharmacy(
        "1000000001",
        name=["Corner Pharmacy"],
        telecom="305-555-0100",
        specialty={"coding": []},
        category=None,
        extension=[listing("not a part"), {"url": NETWORK, "valueReference": "Organization/x"}, "not an extension"],
        location=["Location/Location-1000000001", None],
    )
    bundle = page(
        *held(odd, organization("1000000001", identifier="1000000001", address="1 Main St"), store("1000000001"))
    )
    bundle["entry"].append(None)
    bundle["entry"].append({"resource": "not a resource", "search": None})
    [found] = pharmacy_views(bundle)
    assert (found.name, found.phone, found.specialties, found.part_d, found.networks, found.locations, found.npi) == (
        "Corner Pharmacy LLC 1000000001",
        None,
        (),
        None,
        (),
        (),
        None,
    )
    assert found.address is None
    no_entries: Any = {"resourceType": "Bundle", "entry": None}
    assert pharmacy_views(no_entries) == []
    assert outcomes(no_entries) == []


def test_a_row_cannot_be_hashed_compares_by_value_and_is_frozen() -> None:
    bundle = one(pharmacy("1000000001", extension=[listed(True)]))
    [first] = pharmacy_views(bundle)
    [same] = pharmacy_views(bundle)
    assert first == same
    assert type(first).__hash__ is None
    with pytest.raises(TypeError, match="unhashable type: 'PharmacyView'"):
        hash(first)
    with pytest.raises(dataclasses.FrozenInstanceError):
        first.npi = "x"  # type: ignore[misc]  # pyright: ignore[reportAttributeAccessIssue]


def test_a_fastapi_route_returning_pharmacy_views_serializes_them() -> None:
    """pydantic reads the rows' annotations at runtime, so FastAPI can serve them as a response model."""
    pytest.importorskip("fastapi")
    from fastapi import FastAPI

    try:
        from fastapi.testclient import TestClient
    except RuntimeError:  # An older Starlette's test client needs httpx, which the lowest dependencies lack.
        pytest.skip("this FastAPI's test client needs httpx")

    rows = pharmacy_views(spec_pharmacies())
    app = FastAPI()

    @app.get("/pharmacies")
    def pharmacies() -> list[PharmacyView]:
        return rows

    served = TestClient(app).get("/pharmacies")
    assert served.status_code == 200
    first = served.json()[0]
    assert first["npi"] == rows[0].npi
    assert rows[0].part_d is not None, "the spec's example carries each pharmacy's Part D listing"
    assert first["part_d"]["as_of"] == rows[0].part_d.as_of


# --- which entries are rows ------------------------------------------------------------------------


def test_rows_are_only_the_pages_healthcare_service_matches() -> None:
    included = pharmacy("1000000009")
    rows = pharmacy_views(
        page(
            *held(pharmacy("1000000001"), organization("1000000001"), store("1000000001")),
            (included, "include"),
            (organization("1000000005"), "match"),
            ({"resourceType": "OperationOutcome", "issue": []}, "outcome"),
        )
    )
    assert [r.service.get("id") for r in rows] == ["HealthcareService-1000000001"]
    empty: Any = EMPTY_SEARCH
    assert pharmacy_views(empty) == []


@pytest.mark.anyio
async def test_the_clients_rows_are_what_the_plain_function_gives_and_ask_nothing(kind: str) -> None:
    recorder = Recorder(AssertionError("a view sends nothing"))
    client = Client(kind, recorder)
    bundle = one(pharmacy("1000000001", extension=[listed(True)]))
    assert client.inner.pharmacy_views(bundle) == pharmacy_views(bundle)
    assert client.inner.outcomes(bundle) == outcomes(bundle)
    assert recorder.requests == []


# --- a search page's own OperationOutcomes ---------------------------------------------------------

INFORMATION: Any = {
    "resourceType": "OperationOutcome",
    "issue": [
        {"severity": "information", "code": "informational", "details": {"text": "No preferred retail pharmacy."}}
    ],
}
WARNING: Any = {
    "resourceType": "OperationOutcome",
    "issue": [{"severity": "warning", "code": "incomplete", "details": {"text": "Part D's files could not be read."}}],
}


def test_outcomes_are_each_entry_whose_search_mode_is_outcome_in_order() -> None:
    bundle = page(
        *held(pharmacy("1000000001"), organization("1000000001"), store("1000000001")),
        (WARNING, "outcome"),
        (INFORMATION, "outcome"),
    )
    found = outcomes(bundle)
    assert found == [WARNING, INFORMATION]
    assert found[0] is WARNING


def test_outcomes_are_none_without_one_and_never_a_match_or_an_include() -> None:
    assert outcomes(one(pharmacy("1000000001"))) == []
    assert outcomes(EMPTY_SEARCH) == []
    assert outcomes(page((WARNING, "match"), (INFORMATION, "include"))) == []
    # An entry marked outcome that holds another resource, or none, is not an OperationOutcome.
    odd = page((organization("1000000001"), "outcome"))
    odd["entry"].append({"search": {"mode": "outcome"}})
    assert outcomes(odd) == []


def test_outcomes_are_what_matches_leaves_out() -> None:
    client = sync_client(Recorder(AssertionError("nothing is sent")))
    bundle = page((INFORMATION, "outcome"))
    assert client.matches(bundle) == []
    assert client.outcomes(bundle) == [INFORMATION]


# --- the search helper -----------------------------------------------------------------------------


def _query(recorder: Recorder) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for name, value in recorder.query():
        found.setdefault(name, []).append(value)
    return found


@pytest.mark.anyio
async def test_the_helper_sends_the_callers_parameters_and_both_includes_and_nothing_else(kind: str) -> None:
    recorder = Recorder(answer(200, EMPTY_SEARCH))
    got = await Client(kind, recorder)(
        "search_healthcare_service_with_includes",
        service_category="pharm",
        network="Organization-part-d-H2406-013-000-retail",
        location_address_postalcode="33131",
        count=5,
    )
    assert got == EMPTY_SEARCH
    assert recorder.last.url.path == "/v1/fhir/r4/HealthcareService"
    assert _query(recorder) == {
        "service-category": ["pharm"],
        "network": ["Organization-part-d-H2406-013-000-retail"],
        "location.address-postalcode": ["33131"],
        "_include": INCLUDES,
        "_count": ["5"],
    }


@pytest.mark.anyio
async def test_the_helpers_request_is_the_search_with_both_includes(kind: str) -> None:
    helped, plain = Recorder(answer(200, EMPTY_SEARCH)), Recorder(answer(200, EMPTY_SEARCH))
    await Client(kind, helped)("search_healthcare_service_with_includes", service_category="pharm", active="true")
    await Client(kind, plain)("search_healthcare_service", service_category="pharm", include=INCLUDES, active="true")
    assert str(helped.last.url) == str(plain.last.url)


@pytest.mark.anyio
async def test_the_helper_passes_a_calls_options_on_and_answers_through_with_response(kind: str) -> None:
    recorder = Recorder(answer(200, EMPTY_SEARCH), answer(200, EMPTY_SEARCH))
    client = Client(kind, recorder)
    await client(
        "search_healthcare_service_with_includes", service_category="pharm", extra_headers={"x-extra": "pharmacy"}
    )
    assert recorder.last.headers["x-extra"] == "pharmacy"
    response = await client.with_response("search_healthcare_service_with_includes", service_category="pharm")
    assert (response.data, response.status, response.request_id) == (EMPTY_SEARCH, 200, REQUEST_ID)
    assert _query(recorder)["_include"] == INCLUDES


@pytest.mark.anyio
async def test_python_refuses_summary_which_the_api_does_not_combine_with_an_include(kind: str) -> None:
    recorder = Recorder(answer(200, EMPTY_SEARCH))
    client = Client(kind, recorder)
    error = await client.raises("search_healthcare_service_with_includes", service_category="pharm", summary="count")
    assert isinstance(error, TypeError)
    assert "unexpected keyword argument 'summary'" in str(error)
    assert recorder.requests == []


def test_outcomes_is_named_as_the_package_exports_it() -> None:
    assert haau3.outcomes.__name__ == "outcomes"
    assert haau3.pharmacy_views.__name__ == "pharmacy_views"


@pytest.mark.anyio
@pytest.mark.parametrize("value", [["HealthcareService:organization"], "HealthcareService:location", [], None])
async def test_python_refuses_an_include_passed_to_the_helper_and_nothing_is_sent(kind: str, value: object) -> None:
    recorder = Recorder(answer(200, EMPTY_SEARCH))
    client = Client(kind, recorder)
    error = await client.raises("search_healthcare_service_with_includes", service_category="pharm", include=value)
    assert isinstance(error, TypeError)
    assert "unexpected keyword argument 'include'" in str(error)
    with pytest.raises(TypeError, match="unexpected keyword argument 'include'"):
        await client.with_response("search_healthcare_service_with_includes", include=value)
    assert recorder.requests == []


def test_the_helper_sends_both_includes_the_search_serves_as_the_spec_lists_them() -> None:
    op = spec_operation("GET", "/v1/fhir/r4/HealthcareService")
    served = sorted(
        {
            value
            for p in op["parameters"]
            if p.get("name") in ("_include", "_include:iterate")
            for value in (p["schema"].get("items", {}).get("enum") or p["schema"].get("enum") or [])
        }
    )
    include, iterate = generate.WITH_INCLUDES["searchHealthcareService"]
    assert (sorted(include), iterate) == (served, ())
    assert len(served) == 2


def test_the_helper_takes_the_searchs_keywords_but_include_and_summary_on_every_client() -> None:
    # The API does not combine _summary with an include, so the helper, which always sends one, takes none.
    expected = set(inspect.signature(haau3.Haau3.search_healthcare_service).parameters) - {"include", "summary"}
    assert "summary" in inspect.signature(haau3.Haau3.search_healthcare_service).parameters
    for cls in (haau3.Haau3, haau3.AsyncHaau3, haau3.SyncWithResponse, haau3.AsyncWithResponse):
        assert set(inspect.signature(cls.search_healthcare_service_with_includes).parameters) == expected, cls


def test_the_helper_is_awaited_from_async_code_and_the_readers_are_not() -> None:
    assert inspect.iscoroutinefunction(haau3.AsyncHaau3.search_healthcare_service_with_includes)
    assert not inspect.iscoroutinefunction(haau3.Haau3.search_healthcare_service_with_includes)
    for name in ("pharmacy_views", "outcomes"):
        assert not inspect.iscoroutinefunction(getattr(haau3.AsyncHaau3, name))
