"""The slot, schedule and pharmacy views: each Slot or Schedule a search page matched, with the resources
the page holds for it, side by side, each the FHIR resource the API served; and each HealthcareService
a search page matched, as a pharmacy's row.

Read with FHIR's rules for references in a Bundle (`_bundles.resolve_in`), page by page, with no
request: FHIR adds included resources to each page. Nothing is replaced in place, so each resource
stays a FHIR resource. Plain functions, with no client; the clients' methods of the same names call
them, and the search helpers (`search_slot_with_includes`, `search_schedule_with_includes`,
`search_healthcare_service_with_includes`, generated) send the includes these read.

A value of another shape than FHIR gives it (a `physicalType` that is not an object, a code that is
not a string) is read as absent, as TypeScript's optional chaining reads it, so one malformed record
never fails a page.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import ClassVar, Final, Literal, TypeVar, cast, final
from urllib.parse import parse_qs, urlsplit

from ._bundles import matches_in, resolve_in
from ._errors import Haau3Error

# The FHIR types are imported when the module runs, not only for type checkers, so a framework that
# reads the views' annotations at runtime (pydantic, and FastAPI through it) can resolve them.
from .fhir import (
    Address,
    Bundle,
    Coding,
    HealthcareService,
    Location,
    Organization,
    Practitioner,
    PractitionerRole,
    Reference,
    Resource,
    Schedule,
    Slot,
)

# Where SMART Scheduling Links 1.0.0 publishes its extensions. The views read these URLs only.
_SMART_SCHEDULING_LINKS = "http://hl7.org/fhir/uv/smart-scheduling-links/StructureDefinition/"
_BOOKING_DEEP_LINK = f"{_SMART_SCHEDULING_LINKS}booking-deep-link"
_BOOKING_PHONE = f"{_SMART_SCHEDULING_LINKS}booking-phone"
_PATIENT_TYPE = f"{_SMART_SCHEDULING_LINKS}patient-type"

# HL7's code system for whom a provider accepts.
_ACCEPTING_PATIENTS = "http://terminology.hl7.org/CodeSystem/accepting-patients"

# HL7's code system for a Location's physical type, in which `vi` is a virtual location.
_LOCATION_PHYSICAL_TYPE = "http://terminology.hl7.org/CodeSystem/location-physical-type"

PatientType = Literal["newpt", "existptonly", "existptfam", "nopt"]
"""Whom a Slot accepts, as HL7's `accepting-patients` code system names it: `newpt` new and existing
patients, `existptonly` existing patients only, `existptfam` existing patients and their families,
`nopt` none. The API never serves a `nopt` Slot."""

_PATIENT_TYPES: Final[dict[str, PatientType]] = {code: code for code in ("newpt", "existptonly", "existptfam", "nopt")}

# The category a pharmacy's HealthcareService carries, as the API serves it: `pharm` in this code system.
_SERVICE_CATEGORY = "http://terminology.hl7.org/CodeSystem/ndh-healthcare-service-category"

# haau3's Part D Listing extension, on each pharmacy's HealthcareService, and NDH's Network Reference.
_PART_D_LISTING = "https://fhir.haau3.com/platform/StructureDefinition/part-d-listing"
_NETWORK_REFERENCE = "http://hl7.org/fhir/us/ndh/StructureDefinition/base-ext-network-reference"

# The NPI's identifier system, and NUCC's provider taxonomy, the code system of a pharmacy's kind.
_NPI_SYSTEM = "http://hl7.org/fhir/sid/us-npi"
_NUCC = "http://nucc.org/provider-taxonomy"

PartDNetworkKind = Literal["retail", "mail-order", "preferred-retail", "preferred-mail-order"]
"""The kind of one of a Medicare Part D plan's networks, one for each kind of pharmacy CMS's Part D files
flag: `retail`, `mail-order`, `preferred-retail` or `preferred-mail-order`."""

_PART_D_NETWORK_KINDS: Final[dict[str, PartDNetworkKind]] = {
    kind: kind for kind in ("retail", "mail-order", "preferred-retail", "preferred-mail-order")
}

# A Part D network's id, as the API documents it: `Organization-part-d-`, the plan's id as InsurancePlan
# serves it (`H2406-013-000`), a dash and the kind.
_PART_D_NETWORK_ID = re.compile(
    r"Organization-part-d-([A-Z][0-9]{4}-[0-9]{3}-[0-9]{3})-(retail|mail-order|preferred-retail|preferred-mail-order)",
    re.ASCII,
)

# An Organization's id in a reference, relative or absolute, with or without a version.
_ORGANIZATION_ID = re.compile(
    r"(?:^|/)Organization/([A-Za-z0-9\-.]{1,64})(?:/_history/[A-Za-z0-9\-.]{1,64})?\Z", re.ASCII
)


@dataclass(frozen=True)
class ScheduleView:
    """One Schedule of a search page with the resources the page holds for it, side by side, each as the
    FHIR resource it is: the Locations it reaches and its provider, however its publisher named it.

    Each tuple keeps the order the Schedule names them in, holds each resource once, and is empty when
    the page holds none: a Schedule may name a Location and no provider. Views compare by value, and
    cannot be hashed, since the resources they hold are dicts.
    """

    __hash__: ClassVar[None] = None  # type: ignore[assignment]  # pyright: ignore[reportIncompatibleMethodOverride]

    schedule: Schedule
    """The Schedule."""
    locations: tuple[Location, ...]
    """Every Location the Schedule reaches: its Location actors, then the Locations of each
    HealthcareService it names. A PractitionerRole's own locations are not followed."""
    practitioner_roles: tuple[PractitionerRole, ...]
    """The PractitionerRoles the Schedule names."""
    practitioners: tuple[Practitioner, ...]
    """The Practitioners the Schedule names, then the Practitioner behind each of its PractitionerRoles."""
    healthcare_services: tuple[HealthcareService, ...]
    """The HealthcareServices the Schedule names."""
    virtual: bool
    """Whether the place is virtual: True when any of `locations` has the physical type `vi`
    (`http://terminology.hl7.org/CodeSystem/location-physical-type`), and False otherwise. A Location
    is physical unless it says it is virtual, whether it states another physical type or none, and a
    place that is both is two Locations, as SMART Scheduling Links models it."""


@final
@dataclass(frozen=True)
class SlotView(ScheduleView):
    """One matched Slot of a search page with its Schedule and everything a `ScheduleView` holds, side by
    side as FHIR resources, and three values read from the Slot's SMART Scheduling Links 1.0.0
    extensions."""

    # A dataclass that is frozen and compares by value would get a hash over its fields again.
    __hash__: ClassVar[None] = None

    slot: Slot
    """The Slot."""
    booking_link: str | None
    """The Slot's booking link: its `booking-deep-link` extension's URL."""
    booking_phone: str | None
    """The phone number to book the Slot by: its `booking-phone` extension's value."""
    patient_type: PatientType | None
    """Whom the Slot accepts, from its `patient-type` extension, as a code of HL7's
    `http://terminology.hl7.org/CodeSystem/accepting-patients`. None when the Slot carries none, or one
    from another code system, or a code that system does not have."""


@final
@dataclass(frozen=True)
class PartDListing:
    """What Medicare Part D says of a pharmacy, from haau3's Part D Listing extension, each value as the
    API served it."""

    listed: bool
    """Whether any Medicare Part D plan's pharmacy list names the pharmacy."""
    as_of: str
    """The month CMS's Part D file covers, as a FHIR date: `2026-11`."""
    contract_year: str
    """The year that file's plans are for, as a FHIR date: `2027`. From October it is the coming year."""


@final
@dataclass(frozen=True)
class PharmacyNetwork:
    """A network that lists a pharmacy, from NDH's Network Reference extension on its HealthcareService."""

    id: str
    """The network's Organization id: `Organization-part-d-H2406-013-000-retail`."""
    name: str | None
    """The network's name, as the reference's display gives it."""
    plan: str | None
    """The Part D plan's id (`H2406-013-000`), read from a Part D network's id; None for any other network."""
    kind: PartDNetworkKind | None
    """The Part D network's kind, read from its id; None for any other network."""


@final
@dataclass(frozen=True)
class PharmacyView:
    """One matched HealthcareService of a search page, a pharmacy on a pharmacy search: the plain values a
    row shows, read from it and from the Organization and store the page holds for it, what Medicare
    Part D says of it, and the three FHIR resources as the API served them.

    Views compare by value, and cannot be hashed, since the resources they hold are dicts.
    """

    __hash__: ClassVar[None] = None  # type: ignore[assignment]  # pyright: ignore[reportIncompatibleMethodOverride]

    npi: str | None
    """The NPI: the Organization's identifier in `http://hl7.org/fhir/sid/us-npi`."""
    name: str | None
    """The service's name, or else the Organization's."""
    address: Address | None
    """The first of its Locations with an address, the store's, or else the Organization's first address."""
    phone: str | None
    """The first phone number of the service, then of its Locations, then of its Organization."""
    active: bool | None
    """Whether the service is active, as it says; a pharmacy deactivated in NPPES is False."""
    specialties: tuple[Coding, ...]
    """The service's codes in NUCC's provider taxonomy (`http://nucc.org/provider-taxonomy`): its kinds of
    pharmacy."""
    part_d: PartDListing | None
    """What Medicare Part D says of it, from haau3's Part D Listing extension. None means not known, never
    not listed: the API could not read Part D's files, and says so in the page's OperationOutcome
    (`outcomes()`), or the service is not a pharmacy."""
    networks: tuple[PharmacyNetwork, ...]
    """The networks that list it, each once, from NDH's Network Reference extension. On a pharmacy search
    narrowed by `network`, each of that Part D plan's networks that lists it, one to four."""
    preferred: bool | None
    """Whether the plan prefers it: True when one of its Part D networks is `preferred-retail` or
    `preferred-mail-order`, False when Part D networks are named and none is, and None when none is
    named, as on a search not narrowed by `network`."""
    service: HealthcareService
    """The matched HealthcareService."""
    organization: Organization | None
    """The Organization that provides it, which holds the NPI."""
    locations: tuple[Location, ...]
    """Its Locations, the pharmacy's store, each once, in the order the service names them."""


def _objects(value: object) -> list[Mapping[str, object]]:
    """The JSON objects of a JSON array; none when the value is not an array."""
    if not isinstance(value, list):
        return []
    return [cast("Mapping[str, object]", item) for item in cast("list[object]", value) if isinstance(item, dict)]


def _object(value: object) -> Mapping[str, object]:
    """The value as a JSON object; an empty one when it is not one."""
    return cast("Mapping[str, object]", value) if isinstance(value, dict) else {}


def _text(value: object) -> str | None:
    return value if isinstance(value, str) else None


class _Holders:
    """The Bundle entry each resource found so far is held in: itself, or for a contained resource the
    one containing it, which a reference from inside it resolves from. Keyed by identity."""

    def __init__(self) -> None:
        self._by_id: dict[int, Resource] = {}
        self._keep: list[Resource] = []  # The keys are ids, so the resources they name stay alive.

    def get(self, resource: Resource) -> Resource:
        return self._by_id.get(id(resource), resource)

    def note(self, resource: Resource, holder: Resource) -> None:
        if id(resource) not in self._by_id:
            self._by_id[id(resource)] = holder
            self._keep.append(resource)


R = TypeVar("R")
T = TypeVar("T")


def _follow(
    page: Bundle, holders: _Holders, reference: object, start: Resource, types: Sequence[str]
) -> Resource | None:
    """The resource a reference names, of one of `types`, found from `start` by FHIR's rules for a
    Bundle, with no request. A contained resource resolves from the entry that contains it, as FHIR
    says. A resource of another type than the element allows is left out, as one the page does not
    hold is, and so is a reference that is not a Reference object."""
    found = _find(page, holders, reference, start)
    if found is None or _object(found).get("resourceType") not in types:
        return None
    return found


def _find(page: Bundle, holders: _Holders, reference: object, start: Resource) -> Resource | None:
    """The resource a reference names, of any type, found from `start` by FHIR's rules for a Bundle; None
    for a reference that is not a Reference object."""
    if not isinstance(reference, dict):
        return None
    given = cast("Mapping[str, object]", reference)
    holder = holders.get(start)
    found = resolve_in(page, cast("Reference", given), from_=holder)
    if found is None:
        return None
    contained = (_text(given.get("reference")) or "").startswith("#")
    holders.note(found, holder if contained else found)
    return found


def _once(items: list[R], item: R) -> None:
    """Adds an item not already there, by identity: two equal resources at two addresses stay two."""
    if not any(existing is item for existing in items):
        items.append(item)


_ACTOR_TYPES = ("Location", "PractitionerRole", "Practitioner", "HealthcareService")


def _reached(page: Bundle, holders: _Holders, schedule: Schedule) -> ScheduleView:
    """What a Schedule names and reaches in one page, found by FHIR's reference rules, with no request."""
    locations: list[Location] = []
    roles: list[PractitionerRole] = []
    practitioners: list[Practitioner] = []
    services: list[HealthcareService] = []
    start = cast("Resource", schedule)
    for actor in _objects(_object(schedule).get("actor")):
        found = _follow(page, holders, actor, start, _ACTOR_TYPES)
        if found is None:
            continue
        kind = _object(found).get("resourceType")
        if kind == "Location":
            _once(locations, cast("Location", found))
        elif kind == "PractitionerRole":
            _once(roles, cast("PractitionerRole", found))
        elif kind == "Practitioner":
            _once(practitioners, cast("Practitioner", found))
        else:
            _once(services, cast("HealthcareService", found))
    for role in roles:
        practitioner = _follow(
            page, holders, _object(role).get("practitioner"), cast("Resource", role), ("Practitioner",)
        )
        if practitioner is not None:
            _once(practitioners, cast("Practitioner", practitioner))
    for service in services:
        for reference in _objects(_object(service).get("location")):
            location = _follow(page, holders, reference, cast("Resource", service), ("Location",))
            if location is not None:
                _once(locations, cast("Location", location))
    return ScheduleView(
        schedule=schedule,
        locations=tuple(locations),
        practitioner_roles=tuple(roles),
        practitioners=tuple(practitioners),
        healthcare_services=tuple(services),
        virtual=any(_is_virtual(location) for location in locations),
    )


def _is_virtual(location: Location) -> bool:
    """Whether a Location says it is virtual: its physical type is HL7's `vi`. Otherwise it is physical."""
    codings = _objects(_object(_object(location).get("physicalType")).get("coding"))
    return any(c.get("system") == _LOCATION_PHYSICAL_TYPE and c.get("code") == "vi" for c in codings)


def _extension_value(holder: object, url: str, read: Callable[[Mapping[str, object]], T | None]) -> T | None:
    """The value of the first extension under `url` that carries the value it is read for."""
    for extension in _objects(_object(holder).get("extension")):
        if extension.get("url") != url:
            continue
        value = read(extension)
        if value is not None:
            return value
    return None


def _booking_link(extension: Mapping[str, object]) -> str | None:
    return _text(extension.get("valueUrl"))


def _booking_phone(extension: Mapping[str, object]) -> str | None:
    return _text(_object(extension.get("valueContactPoint")).get("value"))


def _patient_type(extension: Mapping[str, object]) -> PatientType | None:
    coding = _object(extension.get("valueCoding"))
    if coding.get("system") != _ACCEPTING_PATIENTS:
        return None
    code = _text(coding.get("code"))
    return _PATIENT_TYPES.get(code) if code is not None else None


def schedule_views(page: Bundle) -> list[ScheduleView]:
    """Each Schedule a search page matched, in page order, with its Locations and provider, with no request.

    Matches are entries whose search mode is `match` or says none, and of type Schedule. A resource the
    page does not hold is left out, and so is one of another type than its reference's element allows.
    Raises a `Haau3Error` only when two entries could each be the one a reference names.
    """
    holders = _Holders()
    return [_reached(page, holders, cast("Schedule", s)) for s in matches_in(page, "Schedule")]


def slot_views(page: Bundle) -> list[SlotView]:
    """Each Slot a search page matched, in page order, with its Schedule, Locations and provider, with no request.

    Matches are entries whose search mode is `match` or says none, and of type Slot. Raises a
    `Haau3Error` when a Slot names a Schedule the page does not hold, which means the page was searched
    without its includes (every Slot names one), and when two entries could each be the one a
    reference names. Anything else the page does not hold, or of another type than its element allows,
    is left out.
    """
    holders = _Holders()
    views: list[SlotView] = []
    for matched in matches_in(page, "Slot"):
        slot = cast("Slot", matched)
        schedule = _follow(page, holders, _object(slot).get("schedule"), matched, ("Schedule",))
        if schedule is None:
            raise Haau3Error(
                "A Slot in this page names a Schedule the page does not hold. Every Slot names one, and a "
                "search with its includes holds it: search with search_slot_with_includes, or send "
                'include="Slot:schedule".'
            )
        reached = _reached(page, holders, cast("Schedule", schedule))
        views.append(
            SlotView(
                schedule=reached.schedule,
                locations=reached.locations,
                practitioner_roles=reached.practitioner_roles,
                practitioners=reached.practitioners,
                healthcare_services=reached.healthcare_services,
                virtual=reached.virtual,
                slot=slot,
                booking_link=_extension_value(slot, _BOOKING_DEEP_LINK, _booking_link),
                booking_phone=_extension_value(slot, _BOOKING_PHONE, _booking_phone),
                patient_type=_extension_value(slot, _PATIENT_TYPE, _patient_type),
            )
        )
    return views


def _is_pharmacy(service: Mapping[str, object]) -> bool:
    """Whether a HealthcareService says it is a pharmacy: category `pharm`, as the API serves every pharmacy."""
    return any(
        coding.get("system") == _SERVICE_CATEGORY and coding.get("code") == "pharm"
        for concept in _objects(service.get("category"))
        for coding in _objects(concept.get("coding"))
    )


# The include that brings a pharmacy's Organization or its store.
_INCLUDE_OF: Final[dict[str, str]] = {
    "Organization": "HealthcareService:organization",
    "Location": "HealthcareService:location",
}

# A reference's target type and id, when it names an entry by a RESTful address: the last type and id
# of the whole string. `\Z`, since `$` in Python also matches before a final newline.
_TYPED_TARGET = re.compile(
    r"(?:^|/)([A-Z][A-Za-z]+)/([A-Za-z0-9\-.]{1,64})(?:/_history/[A-Za-z0-9\-.]{1,64})?\Z", re.ASCII
)


@dataclass(frozen=True)
class _SearchRun:
    """What a page's self link, FHIR's record of the search that made it, says: whether it was a pharmacy
    search, and the includes it asked for."""

    pharmacy: bool
    includes: tuple[str, ...]


def _search_run(page: Bundle) -> _SearchRun | None:
    """The search run that made the page, from its self link; None when it has none that is a URL."""
    self_link = next((link for link in _objects(_object(page).get("link")) if link.get("relation") == "self"), None)
    url = _text(self_link.get("url")) if self_link is not None else None
    if url is None:
        return None
    try:
        parts = urlsplit(url)
        # Reading the port refuses one out of range, as a URL parser does.
        _ = parts.port
        query = parse_qs(parts.query, keep_blank_values=True)
    except ValueError:
        return None
    return _SearchRun(
        # The API's rule for a pharmacy search, the only search that takes these includes.
        pharmacy="service-category" in query or "specialty" in query,
        includes=tuple(part for value in query.get("_include", []) for part in value.split(",")),
    )


def _typed_target(reference: object) -> re.Match[str] | None:
    """A reference's target type and id, read from the whole of its RESTful address."""
    target = _text(_object(reference).get("reference"))
    return _TYPED_TARGET.search(target) if target is not None else None


def _names_an_entry_of(reference: object, type: str) -> bool:
    """Whether a reference names an entry of `type` by its address, which a search's include brings: not
    `#id`, not an identifier alone, not an entry of another type. A target whose type cannot be read from
    its address, such as `urn:uuid:`, counts."""
    target = _text(_object(reference).get("reference"))
    if target is None or target.strip() == "" or target.startswith("#"):
        return False
    named = _typed_target(reference)
    return named is None or named.group(1) == type


def _holds_anywhere(page: Bundle, reference: object, type: str) -> bool:
    """Whether the page holds a resource of `type` with the id a reference names, at any address."""
    named = _typed_target(reference)
    if named is None:
        return False
    return any(
        _object(entry.get("resource")).get("resourceType") == type
        and _object(entry.get("resource")).get("id") == named.group(2)
        for entry in _objects(_object(page).get("entry"))
    )


def _reach(
    page: Bundle,
    holders: _Holders,
    run: _SearchRun | None,
    reference: object,
    service: Resource,
    type: str,
    pharmacy: bool,
) -> Resource | None:
    """The resource a pharmacy names, of `type`.

    When a pharmacy names one the page holds no entry for, and the search that made the page was a
    pharmacy search that did not ask for its include (or the page does not say what search made it), the
    page was searched without its includes, and that raises, naming the fix. A page that holds the
    resource where FHIR's rules for a Bundle do not resolve the reference raises, saying so. Anything else
    is left out: a resource of another type, a service that is not a pharmacy, and a page from any other
    search, which cannot ask for includes.
    """
    found = _find(page, holders, reference, service)
    if found is None and pharmacy and (run is None or run.pharmacy) and _names_an_entry_of(reference, type):
        named = "an Organization" if type == "Organization" else "a Location"
        if _holds_anywhere(page, reference, type):
            raise Haau3Error(
                f"A pharmacy in this page names {named} the page holds, but not where FHIR's rules for a Bundle "
                "find it from the reference: each entry needs its full URL, on the same base as the entry that "
                "names it, and the version a reference names, as the API serves them. resolve() follows the same rules."
            )
        if run is None or _INCLUDE_OF[type] not in run.includes:
            raise Haau3Error(
                f"A pharmacy in this page names {named} the page does not hold. A pharmacy search with its "
                "includes holds each pharmacy's Organization and store: search with "
                "search_healthcare_service_with_includes, or send "
                'include=["HealthcareService:organization", "HealthcareService:location"].'
            )
    if found is None or _object(found).get("resourceType") != type:
        return None
    return found


def _non_empty(value: object) -> str | None:
    """A string with something in it besides spaces, as served; None for anything else."""
    return value if isinstance(value, str) and value.strip() != "" else None


def _first_phone(*holders: object) -> str | None:
    """The first phone number among the holders' telecoms, in order."""
    for holder in holders:
        for point in _objects(_object(holder).get("telecom")):
            value = _non_empty(point.get("value"))
            if point.get("system") == "phone" and value is not None:
                return value
    return None


def _part_d_listing(extension: Mapping[str, object]) -> PartDListing | None:
    """The Part D Listing's three parts, when the extension carries all three."""
    parts = _objects(extension.get("extension"))

    def part(url: str) -> Mapping[str, object]:
        return next((sub for sub in parts if sub.get("url") == url), _object(None))

    listed = part("listed").get("valueBoolean")
    as_of = _non_empty(part("asOf").get("valueDate"))
    contract_year = _non_empty(part("contractYear").get("valueDate"))
    if not isinstance(listed, bool) or as_of is None or contract_year is None:
        return None
    return PartDListing(listed=listed, as_of=as_of, contract_year=contract_year)


def _networks(service: Mapping[str, object]) -> tuple[PharmacyNetwork, ...]:
    """The networks a service's Network References name, each once; a reference naming no Organization by id
    is left out."""
    networks: list[PharmacyNetwork] = []
    for extension in _objects(service.get("extension")):
        if extension.get("url") != _NETWORK_REFERENCE:
            continue
        reference = _object(extension.get("valueReference"))
        target = _text(reference.get("reference"))
        found = _ORGANIZATION_ID.search(target) if target is not None else None
        if found is None:
            continue
        network_id = found.group(1)
        name = _non_empty(reference.get("display"))
        known = next((i for i, network in enumerate(networks) if network.id == network_id), None)
        if known is not None:
            # A network named once without a display takes the name a later reference gives.
            if networks[known].name is None and name is not None:
                networks[known] = replace(networks[known], name=name)
            continue
        part_d = _PART_D_NETWORK_ID.fullmatch(network_id)
        networks.append(
            PharmacyNetwork(
                id=network_id,
                name=name,
                plan=part_d.group(1) if part_d else None,
                kind=_PART_D_NETWORK_KINDS[part_d.group(2)] if part_d else None,
            )
        )
    return tuple(networks)


def pharmacy_views(page: Bundle) -> list[PharmacyView]:
    """Each HealthcareService a search page matched, in page order, as a pharmacy's row, with no request.

    Matches are entries whose search mode is `match` or says none, and of type HealthcareService. Raises a
    `Haau3Error` when a pharmacy (category `pharm`) names an Organization or Location the page does not
    hold on a pharmacy search that did not ask for its include, which means the page was searched without
    its includes (the page's self link says what was asked; a page without one is read as a search that
    asked for nothing); when the page holds it but not where FHIR's rules for a Bundle find it from the
    reference; and when two entries could each be the one a reference names. Anything else is left out: a
    resource of another type than its element allows, one a search asked for and the page still lacks, and
    whatever a service that is not a pharmacy, or a page from the directory's own search, names and the
    page does not hold.
    """
    holders = _Holders()
    run = _search_run(page)
    views: list[PharmacyView] = []
    for matched in matches_in(page, "HealthcareService"):
        service = cast("HealthcareService", matched)
        fields = _object(service)
        pharmacy = _is_pharmacy(fields)
        organization = cast(
            "Organization | None",
            _reach(page, holders, run, fields.get("providedBy"), matched, "Organization", pharmacy),
        )
        locations: list[Location] = []
        for reference in _objects(fields.get("location")):
            location = _reach(page, holders, run, reference, matched, "Location", pharmacy)
            if location is not None:
                _once(locations, cast("Location", location))
        org = _object(organization)
        npi = next(
            (
                value
                for identifier in _objects(org.get("identifier"))
                if identifier.get("system") == _NPI_SYSTEM
                and (value := _non_empty(identifier.get("value"))) is not None
            ),
            None,
        )
        address = next(
            (
                cast("Address", place)
                for place in (
                    *(_object(location).get("address") for location in locations),
                    *_objects(org.get("address")),
                )
                if isinstance(place, dict) and place
            ),
            None,
        )
        networks = _networks(fields)
        kinds = [network.kind for network in networks if network.kind is not None]
        active = fields.get("active")
        views.append(
            PharmacyView(
                npi=npi,
                name=_non_empty(fields.get("name")) or _non_empty(org.get("name")),
                address=address,
                phone=_first_phone(service, *locations, organization),
                active=active if isinstance(active, bool) else None,
                specialties=tuple(
                    cast("Coding", coding)
                    for concept in _objects(fields.get("specialty"))
                    for coding in _objects(concept.get("coding"))
                    if coding.get("system") == _NUCC
                ),
                part_d=_extension_value(service, _PART_D_LISTING, _part_d_listing),
                networks=networks,
                preferred=None if not kinds else any(kind.startswith("preferred-") for kind in kinds),
                service=service,
                organization=organization,
                locations=tuple(locations),
            )
        )
    return views
