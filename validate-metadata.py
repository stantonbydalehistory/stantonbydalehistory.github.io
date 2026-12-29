#!/usr/bin/env python3
"""
Validate metadata in all Hugo content articles.
Checks that residents, buildings, and institutions paths are valid.
"""

import os
import sys
import re
from pathlib import Path
import yaml

# Colors for terminal output
class Colors:
    RED = '\033[91m'
    YELLOW = '\033[93m'
    GREEN = '\033[92m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def extract_frontmatter(file_path):
    """Extract YAML frontmatter from a markdown file."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        match = re.match(r'^---\n(.*?)\n---', content, re.DOTALL)
        if not match:
            return None
        
        return yaml.safe_load(match.group(1))
    except Exception as e:
        print(f"{Colors.RED}Error reading {file_path}: {e}{Colors.RESET}")
        return None

def file_exists(content_dir, relative_path):
    """Check if a referenced file exists."""
    full_path = content_dir / f"{relative_path}.md"
    return full_path.exists()

# Expected fields for records/articles
EXPECTED_ARTICLE_FIELDS = {
    'title', 'date', 'dateAdded', 'sources', 'source', 'summary',
    'residents', 'buildings', 'institutions', 
    'person_building_links',  # maps residents to buildings they're associated with (any relationship type)
    'person_institution_links',  # maps residents to institutions they're associated with (any relationship type)
    'tags', 'themes', 'street', 'resident_role',
    'type', 'draft', 'layout',
    'businesses',  # deprecated, should be 'institutions'
    'categories',  # deprecated or alternative taxonomy
    'event_date_note',  # additional context for dates
    'exclude_from_homepage',  # exclude from random record lists on homepage
    'record_type',  # type of record: "announcement" for births/marriages/deaths
    'announcement_type'  # type of announcement: "birth", "marriage", or "death"
}

# Expected fields for institutions
EXPECTED_INSTITUTION_FIELDS = {
    'title', 'institution_type', 'type', 'location', 'dates',
    'buildings', 'residents', 'notes', 'draft',
    'operating_from', 'operating_to',  # date range fields
    'aliases',  # alternative names
    'premises'  # deprecated, should be 'buildings'
}

# Expected fields for residents
EXPECTED_RESIDENT_FIELDS = {
    'places',
    'title', 'role', 'roles', 'dates', 'birth', 'death',
    'aliases', 'draft',
    'maiden_name', 'former_name',
    'lots', 'lots_possible',  # lots naming them in the 1912 sale book, if not on their census entry
    'possibly_same',  # other resident pages that may be the same person
    'buildings',  # deprecated, should be derived from records
    'institutions',  # deprecated, should be derived from records
    'businesses',  # deprecated, was renamed to institutions
    'notes'  # deprecated, content should be in markdown body only
}

EXPECTED_CENSUS_FIELDS = {
    'title', 'date', 'census_year', 'census_date', 'fields', 'entry_label', 'entries',
    'draft', 'summary'
}

EXPECTED_PHOTOGRAPH_FIELDS = {
    'title', 'photo_date', 'image', 'photographer', 'location', 'source',
    'copyright', 'attribution', 'description', 'draft',
    'institutions', 'buildings', 'residents'
}

# Valid institution types (enum)
VALID_INSTITUTION_TYPES = {
    'business',
    'social',
    'religious',
    'sports',
    'governmental'
}

def validate_article(file_path, content_dir, errors, warnings):
    """Validate a single article's metadata."""
    relative_path = file_path.relative_to(content_dir)
    frontmatter = extract_frontmatter(file_path)
    
    if not frontmatter:
        errors.append(f"{relative_path}: No valid frontmatter found")
        return
    
    # Check for unexpected fields
    for field in frontmatter.keys():
        if field not in EXPECTED_ARTICLE_FIELDS:
            errors.append(f"{relative_path}: Unexpected field '{field}'")
    
    # Check residents
    if 'residents' in frontmatter:
        residents = frontmatter['residents']
        if not isinstance(residents, list):
            errors.append(f"{relative_path}: 'residents' should be an array")
        else:
            for resident in residents:
                if not resident.startswith('resident/'):
                    errors.append(
                        f"{relative_path}: resident path '{resident}' should start with 'resident/'"
                    )
                elif not file_exists(content_dir, resident):
                    errors.append(
                        f"{relative_path}: resident file '{resident}.md' does not exist"
                    )
    
    # Check buildings
    if 'buildings' in frontmatter:
        buildings = frontmatter['buildings']
        if not isinstance(buildings, list):
            errors.append(f"{relative_path}: 'buildings' should be an array")
        else:
            for building in buildings:
                if not building.startswith('building/'):
                    errors.append(
                        f"{relative_path}: building path '{building}' should start with 'building/'"
                    )
                elif not file_exists(content_dir, building):
                    errors.append(
                        f"{relative_path}: building file '{building}.md' does not exist"
                    )
    
    # Check institutions
    if 'institutions' in frontmatter:
        institutions = frontmatter['institutions']
        if not isinstance(institutions, list):
            errors.append(f"{relative_path}: 'institutions' should be an array")
        else:
            for institution in institutions:
                if not institution.startswith('institution/'):
                    errors.append(
                        f"{relative_path}: institution path '{institution}' should start with 'institution/'"
                    )
                elif not file_exists(content_dir, institution):
                    errors.append(
                        f"{relative_path}: institution file '{institution}.md' does not exist"
                    )
    
    # Check person_building_links (maps residents to buildings they're associated with)
    if 'person_building_links' in frontmatter:
        person_building_links = frontmatter['person_building_links']
        if not isinstance(person_building_links, dict):
            errors.append(f"{relative_path}: 'person_building_links' should be a dictionary/object")
        else:
            for resident, building_list in person_building_links.items():
                # Check resident path
                if not resident.startswith('resident/'):
                    errors.append(
                        f"{relative_path}: person_building_links key '{resident}' should start with 'resident/'"
                    )
                elif not file_exists(content_dir, resident):
                    errors.append(
                        f"{relative_path}: person_building_links resident '{resident}.md' does not exist"
                    )
                
                # Check building list
                if not isinstance(building_list, list):
                    errors.append(
                        f"{relative_path}: person_building_links['{resident}'] should be an array of building paths"
                    )
                else:
                    for building in building_list:
                        if not building.startswith('building/'):
                            errors.append(
                                f"{relative_path}: person_building_links building '{building}' should start with 'building/'"
                            )
                        elif not file_exists(content_dir, building):
                            errors.append(
                                f"{relative_path}: person_building_links building '{building}.md' does not exist"
                            )
    
    # Check person_institution_links (maps residents to institutions they're associated with)
    if 'person_institution_links' in frontmatter:
        person_institution_links = frontmatter['person_institution_links']
        if not isinstance(person_institution_links, dict):
            errors.append(f"{relative_path}: 'person_institution_links' should be a dictionary/object")
        else:
            for resident, institution_list in person_institution_links.items():
                # Check resident path
                if not resident.startswith('resident/'):
                    errors.append(
                        f"{relative_path}: person_institution_links key '{resident}' should start with 'resident/'"
                    )
                elif not file_exists(content_dir, resident):
                    errors.append(
                        f"{relative_path}: person_institution_links resident '{resident}.md' does not exist"
                    )
                
                # Check institution list
                if not isinstance(institution_list, list):
                    errors.append(
                        f"{relative_path}: person_institution_links['{resident}'] should be an array of institution paths"
                    )
                else:
                    for institution in institution_list:
                        if not institution.startswith('institution/'):
                            errors.append(
                                f"{relative_path}: person_institution_links institution '{institution}' should start with 'institution/'"
                            )
                        elif not file_exists(content_dir, institution):
                            errors.append(
                                f"{relative_path}: person_institution_links institution '{institution}.md' does not exist"
                            )

    
    # Check for deprecated 'streets' field
    if 'streets' in frontmatter:
        warnings.append(
            f"{relative_path}: Uses deprecated 'streets' field, should be removed"
        )
    
    # Check for deprecated 'people' field
    if 'people' in frontmatter:
        warnings.append(
            f"{relative_path}: Uses deprecated 'people' field, should use 'residents' instead"
        )
    
    # Check for deprecated 'businesses' field
    if 'businesses' in frontmatter:
        warnings.append(
            f"{relative_path}: Uses deprecated 'businesses' field, should use 'institutions' instead"
        )
    
    # Check required fields
    if 'title' not in frontmatter:
        errors.append(f"{relative_path}: Missing 'title' field")
    if 'date' not in frontmatter:
        errors.append(f"{relative_path}: Missing 'date' field")
    if 'dateAdded' not in frontmatter:
        warnings.append(f"{relative_path}: Missing 'dateAdded' field")
    
    # Check for sources
    if 'sources' not in frontmatter and 'source' not in frontmatter:
        warnings.append(f"{relative_path}: Missing 'sources' or 'source' field")
    elif 'sources' in frontmatter:
        sources = frontmatter['sources']
        if not isinstance(sources, list):
            errors.append(f"{relative_path}: 'sources' should be an array")
        elif len(sources) == 0:
            warnings.append(f"{relative_path}: 'sources' field is empty, should have at least one source")
    
    # Check for both source and sources
    if 'source' in frontmatter and 'sources' in frontmatter:
        warnings.append(
            f"{relative_path}: Has both 'source' and 'sources' fields, consolidate to 'sources'"
        )

def validate_institution(file_path, content_dir, errors, warnings):
    """Validate a single institution's metadata."""
    relative_path = file_path.relative_to(content_dir)
    frontmatter = extract_frontmatter(file_path)
    
    if not frontmatter:
        errors.append(f"{relative_path}: No valid frontmatter found")
        return
    
    # Check for unexpected fields
    for field in frontmatter.keys():
        if field not in EXPECTED_INSTITUTION_FIELDS:
            errors.append(f"{relative_path}: Unexpected field '{field}'")
    
    # Check institution_type is set
    if 'institution_type' not in frontmatter:
        errors.append(f"{relative_path}: Missing 'institution_type' field")
    elif not frontmatter['institution_type']:
        errors.append(f"{relative_path}: 'institution_type' field is empty")
    else:
        # Check institution_type is a valid value
        institution_type = frontmatter['institution_type'].lower()
        if institution_type not in VALID_INSTITUTION_TYPES:
            valid_types = ', '.join(sorted([t.capitalize() for t in VALID_INSTITUTION_TYPES]))
            errors.append(
                f"{relative_path}: Invalid institution_type '{frontmatter['institution_type']}'. "
                f"Must be one of: {valid_types}"
            )
    
    # Check for deprecated 'premises' field
    if 'premises' in frontmatter:
        warnings.append(
            f"{relative_path}: Uses deprecated 'premises' field, should use 'buildings' instead"
        )

def validate_resident(file_path, content_dir, errors, warnings):
    """Validate a single resident's metadata."""
    relative_path = file_path.relative_to(content_dir)
    frontmatter = extract_frontmatter(file_path)
    
    if not frontmatter:
        errors.append(f"{relative_path}: No valid frontmatter found")
        return
    
    # Check for unexpected fields
    for field in frontmatter.keys():
        if field not in EXPECTED_RESIDENT_FIELDS:
            errors.append(f"{relative_path}: Unexpected field '{field}'")
    
    for key in ('lots', 'lots_possible'):
        for lot in frontmatter.get(key) or []:
            if lot not in sale_lots(content_dir):
                errors.append(f"{relative_path}: {key} '{lot}' is not a lot in the sale book")

    for other in frontmatter.get('possibly_same') or []:
        if not other.startswith('resident/') or not file_exists(content_dir, other):
            errors.append(f"{relative_path}: possibly_same '{other}' does not exist")

    for spot in frontmatter.get('places') or []:
        if spot.get('place') not in known_places(content_dir):
            errors.append(f"{relative_path}: place '{spot.get('place')}' is not in data/places.yaml")
        if spot.get('building') and not (
                file_exists(content_dir, spot['building'])
                and (extract_frontmatter(content_dir / (spot['building'] + '.md')) or {}).get('position')):
            errors.append(f"{relative_path}: building '{spot['building']}' has no page with a 'position'")
        for key in ('what', 'source'):
            if not spot.get(key):
                errors.append(f"{relative_path}: place '{spot.get('place')}' has no '{key}'")

    # Check for deprecated 'notes' field
    if 'notes' in frontmatter:
        errors.append(
            f"{relative_path}: Uses 'notes' field. Content should be in markdown body only, not in frontmatter"
        )
    
    # Check for deprecated 'businesses' field
    if 'businesses' in frontmatter:
        warnings.append(
            f"{relative_path}: Uses deprecated 'businesses' field, should use 'institutions' instead"
        )
    
    # Check for deprecated 'buildings' field
    if 'buildings' in frontmatter:
        warnings.append(
            f"{relative_path}: Resident should not have 'buildings' field. Buildings are derived from records"
        )
    
    # Check for deprecated 'institutions' field
    if 'institutions' in frontmatter:
        warnings.append(
            f"{relative_path}: Resident should not have 'institutions' field. Institutions are derived from records"
        )

_places = None


def known_places(content_dir):
    """Places that have a position in data/places.yaml."""
    global _places
    if _places is None:
        _places = set(yaml.safe_load((content_dir.parent / 'data' / 'places.yaml').read_text()))
    return _places


_sale_lots = None


def sale_lots(content_dir):
    """Lot numbers that have a heading in the 1912 sale book."""
    global _sale_lots
    if _sale_lots is None:
        text = (content_dir / 'records' / '1912-07-10-stanhope-estate-sale.md').read_text()
        _sale_lots = set(re.findall(r'^#+ .*?Lot (\d+a?)', text, re.M))
    return _sale_lots


def validate_census(file_path, content_dir, errors, warnings):
    """Validate a single census record's metadata."""
    relative_path = file_path.relative_to(content_dir)
    frontmatter = extract_frontmatter(file_path)

    if not frontmatter:
        errors.append(f"{relative_path}: No valid frontmatter found")
        return

    # Check for unexpected fields
    for field in frontmatter.keys():
        if field not in EXPECTED_CENSUS_FIELDS:
            warnings.append(f"{relative_path}: Unexpected field '{field}'")
    
    # Check required fields
    if 'title' not in frontmatter:
        errors.append(f"{relative_path}: Missing 'title' field")
    if 'census_year' not in frontmatter:
        errors.append(f"{relative_path}: Missing 'census_year' field")
    if 'census_date' not in frontmatter:
        warnings.append(f"{relative_path}: Missing 'census_date' field")
    if 'fields' not in frontmatter:
        errors.append(f"{relative_path}: Missing 'fields' field")
    if 'entries' not in frontmatter:
        errors.append(f"{relative_path}: Missing 'entries' field")
    
    # Validate fields structure
    if 'fields' in frontmatter:
        fields = frontmatter['fields']
        if not isinstance(fields, list):
            errors.append(f"{relative_path}: 'fields' should be an array")
        else:
            for i, field in enumerate(fields):
                if not isinstance(field, dict):
                    errors.append(f"{relative_path}: fields[{i}] should be a dictionary")
                    continue
                if 'key' not in field:
                    errors.append(f"{relative_path}: fields[{i}] missing 'key' field")
                if 'label' not in field:
                    errors.append(f"{relative_path}: fields[{i}] missing 'label' field")
    
    # Validate entries structure
    if 'entries' in frontmatter:
        entries = frontmatter['entries']
        if not isinstance(entries, list):
            errors.append(f"{relative_path}: 'entries' should be an array")
        else:
            for i, entry in enumerate(entries):
                if not isinstance(entry, dict):
                    errors.append(f"{relative_path}: entries[{i}] should be a dictionary")
                    continue
                
                # Check schedule number exists
                if 'schedule' not in entry:
                    errors.append(f"{relative_path}: entries[{i}] missing 'schedule' field")
                
                # Check household array exists
                if 'household' not in entry:
                    errors.append(f"{relative_path}: entries[{i}] missing 'household' array")
                elif not isinstance(entry['household'], list):
                    errors.append(f"{relative_path}: entries[{i}].household should be an array")
                else:
                    # Validate each person in household
                    for j, person in enumerate(entry['household']):
                        if not isinstance(person, dict):
                            errors.append(f"{relative_path}: entries[{i}].household[{j}] should be a dictionary")
                            continue
                        
                        # Check resident links if present ("resident_possible" is an unconfirmed match)
                        for key in ('resident', 'resident_possible'):
                            resident_path = person.get(key)
                            if not resident_path:
                                continue
                            if not resident_path.startswith('resident/'):
                                errors.append(
                                    f"{relative_path}: entries[{i}].household[{j}].{key} '{resident_path}' "
                                    "should start with 'resident/'"
                                )
                            elif not file_exists(content_dir, resident_path):
                                errors.append(
                                    f"{relative_path}: entries[{i}].household[{j}].{key} '{resident_path}.md' does not exist"
                                )
                
                # Check the house's 1912 sale lot ("_possible" is an unconfirmed match)
                if entry.get('home_lot') and entry.get('home_lot_possible'):
                    errors.append(f"{relative_path}: entries[{i}] has both 'home_lot' and 'home_lot_possible'")
                for key in ('home_lot', 'home_lot_possible'):
                    lot = entry.get(key)
                    if lot and lot not in sale_lots(content_dir):
                        errors.append(f"{relative_path}: entries[{i}].{key} '{lot}' is not a lot in the sale book")

                # Check building links if present
                for key in ('building', 'building_possible'):
                    building_path = entry.get(key)
                    if not building_path:
                        continue
                    if not building_path.startswith('building/'):
                        errors.append(
                            f"{relative_path}: entries[{i}].{key} '{building_path}' should start with 'building/'"
                        )
                    elif not file_exists(content_dir, building_path):
                        errors.append(
                            f"{relative_path}: entries[{i}].{key} '{building_path}.md' does not exist"
                        )

def validate_photograph(file_path, content_dir, errors, warnings):
    """Validate a single photograph's metadata."""
    relative_path = file_path.relative_to(content_dir)
    frontmatter = extract_frontmatter(file_path)

    if not frontmatter:
        errors.append(f"{relative_path}: No valid frontmatter found")
        return

    # Check for unexpected fields
    for field in frontmatter.keys():
        if field not in EXPECTED_PHOTOGRAPH_FIELDS:
            errors.append(f"{relative_path}: Unexpected field '{field}'")

    # Check required fields
    if 'title' not in frontmatter:
        errors.append(f"{relative_path}: Missing 'title' field")
    if 'photo_date' not in frontmatter:
        warnings.append(f"{relative_path}: Missing 'photo_date' field")
    if 'image' not in frontmatter:
        errors.append(f"{relative_path}: Missing 'image' field")
    if 'photographer' not in frontmatter:
        warnings.append(f"{relative_path}: Missing 'photographer' field")
    if 'location' not in frontmatter:
        warnings.append(f"{relative_path}: Missing 'location' field")

    # Check residents
    if 'residents' in frontmatter:
        residents = frontmatter['residents']
        if not isinstance(residents, list):
            errors.append(f"{relative_path}: 'residents' should be an array")
        else:
            for resident in residents:
                if not resident.startswith('resident/'):
                    errors.append(
                        f"{relative_path}: resident path '{resident}' should start with 'resident/'"
                    )
                elif not file_exists(content_dir, resident):
                    errors.append(
                        f"{relative_path}: resident file '{resident}.md' does not exist"
                    )

    # Check buildings
    if 'buildings' in frontmatter:
        buildings = frontmatter['buildings']
        if not isinstance(buildings, list):
            errors.append(f"{relative_path}: 'buildings' should be an array")
        else:
            for building in buildings:
                if not building.startswith('building/'):
                    errors.append(
                        f"{relative_path}: building path '{building}' should start with 'building/'"
                    )
                elif not file_exists(content_dir, building):
                    errors.append(
                        f"{relative_path}: building file '{building}.md' does not exist"
                    )

    # Check institutions
    if 'institutions' in frontmatter:
        institutions = frontmatter['institutions']
        if not isinstance(institutions, list):
            errors.append(f"{relative_path}: 'institutions' should be an array")
        else:
            for institution in institutions:
                if not institution.startswith('institution/'):
                    errors.append(
                        f"{relative_path}: institution path '{institution}' should start with 'institution/'"
                    )
                elif not file_exists(content_dir, institution):
                    errors.append(
                        f"{relative_path}: institution file '{institution}.md' does not exist"
                    )


def get_file_context(file_path, content_dir):
    """Get the frontmatter context of a file for LLM fixing."""
    frontmatter = extract_frontmatter(file_path)
    if not frontmatter:
        return "No frontmatter found"
    
    relative_path = file_path.relative_to(content_dir)
    return yaml.dump(frontmatter, default_flow_style=False, allow_unicode=True)

def validate_marriages(file_path, content_dir, errors, warnings):
    """Validate a marriage register page: numbering, and that every link target exists."""
    relative_path = file_path.relative_to(content_dir)
    frontmatter = extract_frontmatter(file_path)
    if not frontmatter:
        errors.append(f"{relative_path}: No valid frontmatter found")
        return
    for field in ('title', 'date', 'period', 'source', 'entries'):
        if field not in frontmatter:
            errors.append(f"{relative_path}: Missing '{field}' field")
    census = {}
    numbers = set()
    for entry in frontmatter.get('entries') or []:
        where = f"{relative_path}: entry {entry.get('number')}"
        key = (entry.get('register'), entry.get('number'))
        if key in numbers:
            errors.append(f"{where} appears twice")
        numbers.add(key)
        for field in ('number', 'page', 'date', 'year', 'groom', 'bride', 'officiant', 'witnesses'):
            if not entry.get(field):
                errors.append(f"{where}: Missing '{field}'")
        people = [entry.get('groom') or {}, entry.get('bride') or {}, entry.get('officiant') or {}]
        for person in people + (entry.get('witnesses') or []):
            if not person.get('name'):
                errors.append(f"{where}: person without a name")
            for key in ('resident', 'resident_possible', 'father_resident', 'father_resident_possible'):
                if person.get(key) and not file_exists(content_dir, person[key]):
                    errors.append(f"{where}: {key} not found: {person[key]}")
            for ref in [r for key in ('census', 'census_possible', 'father_census', 'father_census_possible') for r in person.get(key) or []]:
                year = ref['year']
                if year not in census:
                    page = extract_frontmatter(content_dir / 'census' / f'{year}.md') or {}
                    census[year] = {str(e['schedule']): len(e.get('household') or []) for e in page.get('entries') or []}
                if ref['person'] >= census[year].get(str(ref['schedule']), 0):
                    errors.append(f"{where}: census link not found: {ref}")
        if entry.get('record') and not file_exists(content_dir, entry['record']):
            errors.append(f"{where}: record not found: {entry['record']}")

    banns = set()
    weddings = {number for register, number in numbers if not register}
    for entry in frontmatter.get('banns') or []:
        where = f"{relative_path}: banns {entry.get('series', 1)}-{entry.get('number')}"
        key = (entry.get('series'), entry.get('number'))
        if key in banns:
            errors.append(f"{where} appears twice")
        banns.add(key)
        for field in ('number', 'page', 'year', 'groom', 'bride', 'dates', 'readers'):
            if not entry.get(field):
                errors.append(f"{where}: Missing '{field}'")
        for person in [entry.get('groom') or {}, entry.get('bride') or {}] + (entry.get('readers') or []):
            if not person.get('name') or not person.get('resident'):
                errors.append(f"{where}: person without a name or resident")
            elif not file_exists(content_dir, person['resident']):
                errors.append(f"{where}: resident not found: {person['resident']}")
        for day in entry.get('dates') or []:
            if day.weekday() != 6:
                errors.append(f"{where}: {day} is not a Sunday")
        if entry.get('marriage') and entry['marriage'] not in weddings:
            errors.append(f"{where}: marriage not found: {entry['marriage']}")

EXPECTED_SOURCE_FIELDS = {
    'title', 'date', 'record_kind', 'place', 'reference', 'seen_at', 'read_from', 'url_original', 'residents', 'draft'
}

def validate_source(file_path, content_dir, errors, warnings):
    """Validate a record from elsewhere (content/source)."""
    where = file_path.relative_to(content_dir)
    data = extract_frontmatter(file_path)
    if not data:
        errors.append(f"{where}: No valid frontmatter found")
        return
    for field in data:
        if field not in EXPECTED_SOURCE_FIELDS:
            errors.append(f"{where}: Unexpected field '{field}'")
    for field in ('title', 'date', 'record_kind', 'place', 'reference', 'seen_at'):
        if not data.get(field):
            errors.append(f"{where}: Missing '{field}'")
    if data.get('read_from') not in ('page', 'index'):
        errors.append(f"{where}: 'read_from' should be 'page' or 'index'")
    for resident in data.get('residents') or []:
        if not resident.startswith('resident/') or not file_exists(content_dir, resident):
            errors.append(f"{where}: resident not found: {resident}")

def validate_baptisms(file_path, content_dir, errors, warnings):
    """Validate the baptism register page."""
    where = file_path.relative_to(content_dir)
    data = extract_frontmatter(file_path) or {}
    seen = set()
    for entry in data.get('entries') or []:
        key = (entry.get('register'), entry.get('number'))
        here = f"{where}: baptism {key[0]}-{key[1]}"
        if key in seen:
            errors.append(f"{here}: number used twice")
        seen.add(key)
        for field in ('number', 'register', 'page', 'date', 'year', 'child', 'surname', 'officiant'):
            if not entry.get(field):
                errors.append(f"{here}: missing '{field}'")
        if str(entry.get('year')) not in str(entry.get('date')):
            errors.append(f"{here}: year does not match date")
        for role in ('child', 'father', 'mother', 'officiant'):
            resident = (entry.get(role) or {}).get('resident')
            if resident and not (resident.startswith('resident/') and file_exists(content_dir, resident)):
                errors.append(f"{here}: resident not found: {resident}")

def validate_burials(file_path, content_dir, errors, warnings):
    """Validate the burial register page."""
    where = file_path.relative_to(content_dir)
    data = extract_frontmatter(file_path) or {}
    seen = set()
    for entry in data.get('entries') or []:
        key = (entry.get('register'), entry.get('number'))
        here = f"{where}: burial {key[0]}-{key[1]}"
        if key in seen:
            errors.append(f"{here}: number used twice")
        seen.add(key)
        for field in ('number', 'register', 'page', 'date', 'year', 'person', 'abode', 'age', 'officiant'):
            if not entry.get(field):
                errors.append(f"{here}: missing '{field}'")
        if str(entry.get('year')) not in str(entry.get('date')):
            errors.append(f"{here}: year does not match date")
        person, officiant = entry.get('person') or {}, entry.get('officiant') or {}
        for resident in (person.get('resident'), person.get('possibly'), officiant.get('resident')):
            if resident and not (resident.startswith('resident/') and file_exists(content_dir, resident)):
                errors.append(f"{here}: resident not found: {resident}")

def validate_directory(file_path, content_dir, errors, warnings):
    """Validate one trade directory page."""
    where = file_path.relative_to(content_dir)
    data = extract_frontmatter(file_path) or {}
    if data.get('draft'):
        return
    seen = set()
    for group in data.get('groups') or []:
        for entry in group.get('entries') or []:
            here = f"{where}: entry {entry.get('number')}"
            if entry.get('number') in seen:
                errors.append(f"{here}: number used twice")
            seen.add(entry.get('number'))
            if not entry.get('name'):
                errors.append(f"{here}: missing 'name'")
            for link in (entry.get('resident'), entry.get('possibly'), entry.get('building')):
                if link and not file_exists(content_dir, link):
                    errors.append(f"{here}: not found: {link}")
    if not seen:
        errors.append(f"{where}: no entries")

def main():
    """Main validation routine."""
    # Get content directory
    script_dir = Path(__file__).parent
    content_dir = script_dir / 'content'
    records_dir = content_dir / 'records'
    institution_dir = content_dir / 'institution'
    resident_dir = content_dir / 'resident'
    census_dir = content_dir / 'census'
    photograph_dir = content_dir / 'photograph'
    
    if not records_dir.exists():
        print(f"{Colors.RED}❌ Records directory not found: {records_dir}{Colors.RESET}")
        sys.exit(1)
    
    print(f"{Colors.BLUE}🔍 Validating metadata in all articles, institutions, residents, and photographs...{Colors.RESET}\n")
    
    # Get all markdown files
    article_files = list(records_dir.rglob('*.md'))
    print(f"Found {len(article_files)} articles to validate")
    
    institution_files = []
    if institution_dir.exists():
        institution_files = list(institution_dir.glob('*.md'))
        print(f"Found {len(institution_files)} institutions to validate")
    
    resident_files = []
    if resident_dir.exists():
        resident_files = list(resident_dir.glob('*.md'))
        print(f"Found {len(resident_files)} residents to validate")
    print()

    census_files = []
    if census_dir.exists():
        census_files = [f for f in census_dir.rglob('*.md') if f.name != '_index.md']
        print(f"Found {len(census_files)} census records to validate")

    photograph_files = []
    if photograph_dir.exists():
        photograph_files = [f for f in photograph_dir.glob('*.md') if f.name != '_index.md']
        print(f"Found {len(photograph_files)} photographs to validate")
    print()
    
    errors = []
    warnings = []
    error_contexts = {}  # Store file contexts for errors
    
    # Validate each article
    for article_file in article_files:
        validate_article(article_file, content_dir, errors, warnings)
    
    # Validate each institution
    for institution_file in institution_files:
        validate_institution(institution_file, content_dir, errors, warnings)
    
    # Validate each resident
    for resident_file in resident_files:
        validate_resident(resident_file, content_dir, errors, warnings)
    
    # Validate each census record
    for census_file in census_files:
        validate_census(census_file, content_dir, errors, warnings)

    # Validate each marriage register page
    marriage_files = list((content_dir / 'marriage').glob('*.md'))
    print(f"Found {len(marriage_files)} marriage register pages to validate")
    for marriage_file in marriage_files:
        validate_marriages(marriage_file, content_dir, errors, warnings)

    # Validate the baptism register
    for baptism_file in (content_dir / 'baptism').glob('*.md'):
        validate_baptisms(baptism_file, content_dir, errors, warnings)

    # Validate the burial register
    for burial_file in (content_dir / 'burial').glob('*.md'):
        validate_burials(burial_file, content_dir, errors, warnings)

    # Validate the trade directories
    for directory_file in (content_dir / 'trade-directory').glob('[0-9]*.md'):
        validate_directory(directory_file, content_dir, errors, warnings)

    # Validate each record from elsewhere
    source_files = [f for f in (content_dir / 'source').glob('*.md') if f.name != '_index.md']
    print(f"Found {len(source_files)} records from elsewhere to validate")
    for source_file in source_files:
        validate_source(source_file, content_dir, errors, warnings)

    # Validate each photograph
    for photograph_file in photograph_files:
        validate_photograph(photograph_file, content_dir, errors, warnings)

    # Collect context for files with errors
    for error in errors:
        file_match = re.match(r'^(.*?):', error)
        if file_match:
            relative_path = file_match.group(1)
            full_path = content_dir / relative_path
            if full_path.exists() and relative_path not in error_contexts:
                error_contexts[relative_path] = get_file_context(full_path, content_dir)
    
    # Report results
    print("=" * 60)
    print(f"{Colors.BOLD}VALIDATION RESULTS{Colors.RESET}")
    print("=" * 60)
    
    if not errors and not warnings:
        print(f"{Colors.GREEN}✅ All metadata is valid!{Colors.RESET}")
    else:
        if errors:
            print(f"\n{Colors.RED}❌ ERRORS ({len(errors)}):{Colors.RESET}")
            print("-" * 60)
            for error in errors:
                print(f"  {error}")
        
        if warnings:
            print(f"\n{Colors.YELLOW}⚠️  WARNINGS ({len(warnings)}):{Colors.RESET}")
            print("-" * 60)
            for warning in warnings:
                print(f"  {warning}")
        
        print("\n" + "=" * 60)
        print(f"Total: {Colors.RED}{len(errors)} error(s){Colors.RESET}, "
              f"{Colors.YELLOW}{len(warnings)} warning(s){Colors.RESET}")
        
        # Generate LLM-friendly output
        if errors:
            print("\n" + "=" * 60)
            print(f"{Colors.BOLD}LLM CONTEXT (Copy this to fix errors):{Colors.RESET}")
            print("=" * 60)
            print("\n```")
            print("TASK: Fix the following metadata validation errors in Hugo content files.")
            print(f"Repository: stantonbydalehistory.github.io")
            print(f"Content directory: {content_dir}")
            print()
            print("ERRORS TO FIX:")
            for i, error in enumerate(errors, 1):
                print(f"{i}. {error}")
            
            print("\n" + "-" * 60)
            print("FILE CONTEXTS (Current frontmatter of files with errors):")
            print("-" * 60)
            
            for file_path, context in sorted(error_contexts.items()):
                print(f"\nFile: {file_path}")
                print("---")
                print(context)
                print("---")
            
            print("\n" + "-" * 60)
            print("AVAILABLE REFERENCE FILES:")
            print("-" * 60)
            
            # List available residents
            resident_dir = content_dir / 'resident'
            if resident_dir.exists():
                residents = sorted([f.stem for f in resident_dir.glob('*.md')])
                print(f"\nResidents ({len(residents)}):")
                for r in residents[:20]:  # Show first 20
                    print(f"  - resident/{r}")
                if len(residents) > 20:
                    print(f"  ... and {len(residents) - 20} more")
            
            # List available buildings
            building_dir = content_dir / 'building'
            if building_dir.exists():
                buildings = sorted([str(f.relative_to(building_dir).with_suffix('')) 
                                  for f in building_dir.rglob('*.md')])
                print(f"\nBuildings ({len(buildings)}):")
                for b in buildings[:20]:  # Show first 20
                    print(f"  - building/{b}")
                if len(buildings) > 20:
                    print(f"  ... and {len(buildings) - 20} more")
            
            # List available institutions
            institution_dir = content_dir / 'institution'
            if institution_dir.exists():
                institutions = sorted([f.stem for f in institution_dir.glob('*.md')])
                print(f"\nInstitutions ({len(institutions)}):")
                for inst in institutions:
                    print(f"  - institution/{inst}")
            
            print("\n" + "-" * 60)
            print("INSTRUCTIONS:")
            print("-" * 60)
            print("1. Fix incorrect path formats (e.g., 'institution//stanhope-arms' → 'building/stanhope-street/stanhope-arms')")
            print("2. Create missing resident/building/institution files if they should exist")
            print("3. Remove references to non-existent files if they're not needed")
            print("4. Ensure all paths use the correct prefix (resident/, building/, institution/)")
            print("5. Update the frontmatter in the affected files using replace_string_in_file tool")
            print("```")
            
            sys.exit(1)

if __name__ == '__main__':
    main()
