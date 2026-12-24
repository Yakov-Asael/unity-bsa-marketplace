"""Static scan of a metadata payload (Metadata API XML or Tooling/Headless JSON) before it is built.

Usage: python3 scan.py <file> [--metadata-type TYPE]
Prints one line per finding (BLOCK/WARN), then a summary. Exit 2 when anything blocks.
"""

import re
import sys
import json
import argparse
import xml.etree.ElementTree as ET

from common import load_policy

BLOCK = "BLOCK"
WARN = "WARN"

DML_ELEMENTS = ("recordcreates", "recordupdates", "recorddeletes")
FAULTABLE_ELEMENTS = ("recordlookups", "actioncalls")
RESOURCE_KINDS = ("variables", "formulas", "constants", "texttemplates")
LOGGER_NAME = re.compile(r"log_?error|error_?log", re.IGNORECASE)
LITERAL_BOOLEAN_ARG = re.compile(r"[(,]\s*(?:TRUE|FALSE)\s*[,)]", re.IGNORECASE)
SKIP_ID_KEYS = {"id", "attributes", "url", "fullname", "developername", "currentflowid"}
ID_TOKEN = re.compile(r"(?<![A-Za-z0-9])[A-Za-z0-9]{15}(?:[A-Za-z0-9]{3})?(?![A-Za-z0-9])")
FLOW_LABEL = re.compile(r"^[^-]+ - [^-]+ - .+$")
FIELD_API_NAME = re.compile(r"^[A-Z][A-Za-z0-9]*(?:_[A-Z0-9][A-Za-z0-9]*)*__c$")
FIELD_TYPES = {
    "autonumber", "checkbox", "currency", "date", "datetime", "email", "encryptedtext", "html",
    "location", "longtextarea", "lookup", "masterdetail", "multiselectpicklist", "number",
    "percent", "phone", "picklist", "summary", "text", "textarea", "time", "url",
}


class Finding:
    def __init__(self, level, rule, message):
        self.level = level
        self.rule = rule
        self.message = message

    def __str__(self):
        return f"{self.level} {self.rule} {self.message}"


def xml_to_tree(element):
    """
    Converts an XML element to nested dicts with lower-case local tag names.
    @param element An ElementTree element
    @returns dict | str The converted value
    """
    children = list(element)
    if not children:
        return (element.text or "").strip()
    tree = {}
    for child in children:
        key = child.tag.rsplit("}", 1)[-1].lower()
        value = xml_to_tree(child)
        if key not in tree:
            tree[key] = value
            continue
        if not isinstance(tree[key], list):
            tree[key] = [tree[key]]
        tree[key].append(value)
    return tree


def parse_xml(text):
    root = ET.fromstring(text)
    return {root.tag.rsplit("}", 1)[-1].lower(): xml_to_tree(root)}


def normalize(value):
    """
    Lower-cases dict keys, parses embedded JSON and XML strings.
    @param value Any JSON-like value
    @returns The normalized value
    """
    if isinstance(value, dict):
        return {str(key).lower(): normalize(item) for key, item in value.items()}
    if isinstance(value, list):
        return [normalize(item) for item in value]
    if not isinstance(value, str):
        return value
    stripped = value.strip()
    if stripped.startswith("<"):
        try:
            return normalize(parse_xml(stripped))
        except ET.ParseError:
            return value
    if stripped[:1] in ("{", "["):
        try:
            return normalize(json.loads(stripped))
        except ValueError:
            return value
    return value


def load_payload(text):
    """
    Parses payload text as XML or JSON into a normalized tree.
    @param text The raw payload
    @returns The normalized tree, or the raw string when it is neither
    """
    return normalize(text)


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def walk(value, parent=None, key=None):
    """
    Yields (key, value, parent) for every node in the tree.
    @param value The tree
    @returns Iterator of (key, value, parent)
    """
    stack = [(key, value, parent)]
    while stack:
        current_key, current, current_parent = stack.pop()
        yield current_key, current, current_parent
        if isinstance(current, dict):
            stack.extend((child_key, child, current) for child_key, child in current.items())
            continue
        if isinstance(current, list):
            stack.extend((current_key, child, current_parent) for child in current)


def scalar(value):
    return value if isinstance(value, str) else ""


def type_hits(tree, names, metadata_type, url):
    """
    Finds which of the given metadata or sObject types a payload, its declared type or its URL targets.
    @param tree The normalized payload
    @param names Type names to look for
    @param metadata_type The declared metadata type, if any
    @param url The request URL, if any
    @returns set The matched type names
    """
    lookup = {name.lower(): name for name in names}
    hits = set()
    if metadata_type and metadata_type.lower() in lookup:
        hits.add(lookup[metadata_type.lower()])
    for name in names:
        if url and re.search(rf"/{name}(?:/|$|\?)", url):
            hits.add(name)
    for key, value, _ in walk(tree):
        if key in lookup and isinstance(value, dict):
            hits.add(lookup[key])
        if key in ("metadatatype", "type") and scalar(value).lower() in lookup:
            hits.add(lookup[scalar(value).lower()])
    return hits


def check_forbidden_types(tree, policy, metadata_type, url):
    hits = type_hits(tree, policy["forbidden_metadata_types"], metadata_type, url)
    return [Finding(BLOCK, "B19", f"{name} is not allowed here: Apex, profiles and workflow rules are out of scope. "
                    "Use a Flow; logic too complex for Flow is a dev ticket.") for name in sorted(hits)]


def check_recommend_only_types(tree, policy, metadata_type, url):
    hits = type_hits(tree, policy["recommend_only_types"], metadata_type, url)
    return [Finding(BLOCK, "B23", f"{name} is recommend-only: put the permission or layout change in the Build Plan "
                    "and the analyst applies it in Setup (references/manual-paths.md).") for name in sorted(hits)]


def check_hardcoded_ids(tree, policy):
    prefixes = tuple(policy["id_key_prefixes"])
    found = set()
    for key, value, _ in walk(tree):
        if key in SKIP_ID_KEYS or not isinstance(value, str):
            continue
        for token in ID_TOKEN.findall(value):
            if token.startswith(prefixes) and sum(ch.isdigit() for ch in token) >= 3:
                found.add(token)
    return [Finding(BLOCK, "B4", f"Hardcoded record ID {token}. Look it up by DeveloperName, or use Custom Metadata, "
                    "a Custom Label or a Custom Setting.") for token in sorted(found)]


def find_flows(tree):
    return [value for key, value, _ in walk(tree)
            if isinstance(value, dict) and "processtype" in value]


def check_flow(flow, policy):
    findings = []
    error_flow = policy["error_subflow"]["name"]
    label = scalar(flow.get("label"))
    name = label or scalar(flow.get("fullname")) or "flow"

    status = scalar(flow.get("status"))
    if status and status.lower() not in ("draft", "inactive", "invaliddraft"):
        findings.append(Finding(BLOCK, "B8", f"{name}: status is {status}. Build it as Draft; you activate it yourself after checking it."))

    process_type = scalar(flow.get("processtype"))
    if process_type in policy["forbidden_process_types"]:
        findings.append(Finding(BLOCK, "B21", f"{name}: processType {process_type} is Process Builder/workflow. Build a record-triggered flow instead."))

    if not scalar(flow.get("description")):
        findings.append(Finding(BLOCK, "A4", f"{name}: no flow description. Add one line on what it does and why."))

    if label and not FLOW_LABEL.match(label):
        findings.append(Finding(WARN, "A5", f"{name}: label should follow the Flow Standards pattern '[Object] - [Trigger Type] - [Description]'."))

    full_name = scalar(flow.get("fullname"))
    if LOGGER_NAME.search(f"{full_name} {label}") and full_name != error_flow:
        findings.append(Finding(BLOCK, "B26", f"{name}: looks like a new error logger. Reuse {error_flow}; never build another."))

    error_calls = {scalar(sub.get("name")): sub for sub in as_list(flow.get("subflows"))
                   if isinstance(sub, dict) and scalar(sub.get("flowname")) == error_flow}
    findings.extend(check_error_calls(name, error_calls.values(), policy))
    findings.extend(check_other_loggers(name, flow, error_flow))
    findings.extend(check_logger_on_success_path(name, flow, error_calls))
    findings.extend(check_leftovers(name, flow))

    start = flow.get("start") if isinstance(flow.get("start"), dict) else {}
    if scalar(start.get("triggertype")) == "RecordBeforeSave":
        return findings

    for kind in DML_ELEMENTS:
        for element in as_list(flow.get(kind)):
            if not isinstance(element, dict):
                continue
            findings.extend(check_fault_path(name, kind, element, error_calls, error_flow))

    for kind in FAULTABLE_ELEMENTS:
        for element in as_list(flow.get(kind)):
            if not isinstance(element, dict):
                continue
            if not element.get("faultconnector"):
                findings.append(Finding(BLOCK, "B24", f"{name}: {scalar(element.get('name')) or kind} has no fault path. "
                                        f"Every Get Records and action (email, Slack) needs one, routed to {error_flow}."))
    return findings


def check_other_loggers(flow_name, flow, error_flow):
    findings = []
    for sub in as_list(flow.get("subflows")):
        target = scalar(sub.get("flowname")) if isinstance(sub, dict) else ""
        if target != error_flow and LOGGER_NAME.search(target):
            findings.append(Finding(BLOCK, "B26", f"{flow_name}: calls '{target}'. Log faults with {error_flow} only."))
    return findings


def connector_targets(element):
    """
    Collects the elements an element continues to, leaving out its fault path.
    @param element A flow element (dict)
    @returns set[str] Target element names
    """
    targets = set()
    stack = [element]
    while stack:
        current = stack.pop()
        if isinstance(current, list):
            stack.extend(current)
            continue
        if not isinstance(current, dict):
            continue
        for key, value in current.items():
            if key == "faultconnector":
                continue
            if key.endswith("connector") and isinstance(value, dict) and scalar(value.get("targetreference")):
                targets.add(scalar(value.get("targetreference")))
            if isinstance(value, (dict, list)):
                stack.append(value)
    return targets


def check_logger_on_success_path(flow_name, flow, error_calls):
    start = flow.get("start")
    if not error_calls or not isinstance(start, dict):
        return []
    elements = {scalar(item.get("name")): item for key, value in flow.items() if key != "start"
                for item in as_list(value) if isinstance(item, dict) and scalar(item.get("name"))}
    seen, queue = set(), list(connector_targets(start) | {scalar(flow.get("startelementreference"))} - {""})
    while queue:
        current = queue.pop()
        if current in seen or current not in elements:
            continue
        seen.add(current)
        queue.extend(connector_targets(elements[current]))
    return [Finding(BLOCK, "B25", f"{flow_name}: {call} is reached on a success path, so it logs when nothing failed. "
                    "Reach the logger only through fault connectors.") for call in sorted(seen & set(error_calls))]


def check_leftovers(flow_name, flow):
    findings = []
    for kind in RESOURCE_KINDS:
        for resource in as_list(flow.get(kind)):
            if not isinstance(resource, dict):
                continue
            resource_name = scalar(resource.get("name"))
            if not resource_name:
                continue
            if "true" not in (scalar(resource.get("isinput")).lower(), scalar(resource.get("isoutput")).lower()):
                rest = {key: [item for item in as_list(value) if item is not resource] if key == kind else value
                        for key, value in flow.items()}
                pattern = rf"(?<![A-Za-z0-9_]){re.escape(resource_name)}(?![A-Za-z0-9_])"
                if not re.search(pattern, json.dumps(rest)):
                    findings.append(Finding(WARN, "W1", f"{flow_name}: {resource_name} is never used. Remove it before saving."))
            if kind == "formulas" and LITERAL_BOOLEAN_ARG.search(scalar(resource.get("expression"))):
                findings.append(Finding(WARN, "W2", f"{flow_name}: formula {resource_name} has a literal TRUE/FALSE argument "
                                        "(template leftover?). Simplify it, or remove it if it is constant."))
    return findings


def check_fault_path(flow_name, kind, element, error_calls, error_flow):
    element_name = scalar(element.get("name")) or kind
    connector = element.get("faultconnector")
    if not isinstance(connector, dict):
        return [Finding(BLOCK, "ZT2", f"{flow_name}: {element_name} has no fault path. Every DML element needs one, routed to {error_flow}.")]
    target = scalar(connector.get("targetreference"))
    if target in error_calls:
        return []
    return [Finding(BLOCK, "B22", f"{flow_name}: {element_name} fault path goes to '{target}', not a {error_flow} subflow call.")]


def check_error_calls(flow_name, calls, policy):
    required = set(policy["error_subflow"]["inputs"])
    findings = []
    for call in calls:
        assigned = {scalar(item.get("name")) for item in as_list(call.get("inputassignments")) if isinstance(item, dict)}
        missing = sorted(required - assigned)
        if missing:
            findings.append(Finding(BLOCK, "B22", f"{flow_name}: error subflow call '{scalar(call.get('name'))}' doesn't pass {', '.join(missing)}. "
                                    "Pass {!$Flow.FaultMessage}, the flow API name and the record ID."))
    return findings


def find_fields(tree):
    for _, value, parent in walk(tree):
        if not isinstance(value, dict) or "label" not in value:
            continue
        if scalar(value.get("type")).lower() not in FIELD_TYPES:
            continue
        name = scalar(value.get("fullname")) or (scalar(parent.get("fullname")) if isinstance(parent, dict) else "")
        yield name, value


def check_field(name, field):
    findings = []
    display = name or scalar(field.get("label")) or "field"
    api_name = name.rsplit(".", 1)[-1]
    if not scalar(field.get("description")):
        findings.append(Finding(BLOCK, "A4", f"{display}: no description. Say what it stores and who uses it."))
    if not scalar(field.get("inlinehelptext")):
        findings.append(Finding(WARN, "A4", f"{display}: no help text. Users see it as the (i) tooltip; one plain sentence."))
    if api_name.endswith("__c") and not FIELD_API_NAME.match(api_name):
        findings.append(Finding(WARN, "A5", f"{display}: API name should be Snake_Case_Words__c (integration prefixes like WD_ or NS_ only)."))
    return findings


def scan(text, policy, metadata_type=None, url=None):
    """
    Scans one payload.
    @param text The payload text (XML or JSON)
    @param policy The loaded policy
    @param metadata_type Optional metadata type named by the call
    @param url Optional API path named by the call
    @returns list[Finding] Blocks first, then warnings
    """
    tree = load_payload(text) if isinstance(text, str) else normalize(text)
    findings = check_forbidden_types(tree, policy, metadata_type, url)
    findings += check_recommend_only_types(tree, policy, metadata_type, url)
    findings += check_hardcoded_ids(tree, policy)
    for flow in find_flows(tree):
        findings += check_flow(flow, policy)
    for name, field in find_fields(tree):
        findings += check_field(name, field)
    return sorted(findings, key=lambda finding: finding.level != BLOCK)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file")
    parser.add_argument("--metadata-type")
    args = parser.parse_args(argv)

    with open(args.file, encoding="utf-8") as handle:
        findings = scan(handle.read(), load_policy(), args.metadata_type)

    for finding in findings:
        print(finding)
    blocks = sum(finding.level == BLOCK for finding in findings)
    print(f"{'FAIL' if blocks else 'PASS'} {blocks} block, {len(findings) - blocks} warn")
    return 2 if blocks else 0


if __name__ == "__main__":
    sys.exit(main())
