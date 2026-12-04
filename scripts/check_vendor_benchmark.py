import json
import re
from pathlib import Path

actual_data = json.loads(Path("data/benchmark/test_vendors_extraction.json").read_text(encoding="utf-8"))
expected_data = json.loads(Path("data/benchmark/test_vendors_ground_truth.json").read_text(encoding="utf-8-sig"))

ALIASES = {
    "ram": "ram", "memory": "ram", "memory installed": "ram",
    "storage": "storage", "drive": "storage", "storage capacity": "storage",
    "processor": "processor", "cpu": "processor",
    "operating system": "operating system", "os": "operating system", "software": "operating system",
    "connectivity": "connectivity", "wireless": "connectivity",
    "wireless connectivity": "connectivity",
}

def normalize(value):
    if value is None:
        return None
    value = str(value).strip().casefold()
    value = re.sub(r"\s+", " ", value)
    value = value.replace("solid state drive", "ssd")
    value = re.sub(r"\s+ram$", "", value)
    value = value.replace(" and ", ", ")
    return value.strip(" ,")

def canonical_specs(specs):
    return {
        ALIASES[key.strip().casefold()]: value
        for key, value in specs.items()
        if key.strip().casefold() in ALIASES
    }

def matches(field, expected, actual):
    if expected is None:
        return actual is None
    if actual is None:
        return False
    if field == "quotation_amount":
        return abs(float(expected) - float(actual)) < 0.01
    if field in ("warranty_months", "delivery_days"):
        return float(expected) == float(actual)
    return normalize(expected) == normalize(actual)

fields = ["vendor_name", "product_name", "quotation_amount", "warranty_months", "delivery_days", "payment_terms"]
technical_fields = ["ram", "storage", "processor", "operating system", "connectivity"]

actual_vendors = {
    item["vendor"]["vendor_name"].strip().casefold(): item["vendor"]
    for item in actual_data["vendors"]
}
expected_vendors = {
    item["vendor_name"].strip().casefold(): item
    for item in expected_data
}

total = correct = 0
errors = []

for name, expected in expected_vendors.items():
    actual = actual_vendors.get(name)

    if actual is None:
        errors.append((expected["vendor_name"], "VENDOR", "Missing vendor"))
        total += 11
        continue

    for field in fields:
        total += 1
        expected_value = expected.get(field)
        actual_value = actual.get(field)
        if matches(field, expected_value, actual_value):
            correct += 1
        else:
            errors.append((expected["vendor_name"], field, f"Expected: {expected_value!r}, Got: {actual_value!r}"))

    expected_specs = canonical_specs(expected.get("technical_specifications", {}))
    actual_specs = canonical_specs(actual.get("technical_specifications", {}))

    for field in technical_fields:
        total += 1
        expected_value = expected_specs.get(field)
        actual_value = actual_specs.get(field)
        if matches(field, expected_value, actual_value):
            correct += 1
        else:
            errors.append((expected["vendor_name"], f"technical_specifications.{field}", f"Expected: {expected_value!r}, Got: {actual_value!r}"))

print("\n========== VENDOR EXTRACTION BENCHMARK ==========")
print(f"Expected vendors: {len(expected_vendors)}")
print(f"Extracted vendors: {len(actual_vendors)}")
print(f"Fields checked: {total}")
print(f"Correct fields: {correct}")
print(f"Incorrect fields: {total - correct}")
print(f"Field-level match rate: {correct / total * 100:.2f}%")

if errors:
    print("\n========== MISMATCHES ==========")
    for vendor, field, detail in errors:
        print(f"\n{vendor} | {field}\n{detail}")
else:
    print("\nAll expected fields matched.")
