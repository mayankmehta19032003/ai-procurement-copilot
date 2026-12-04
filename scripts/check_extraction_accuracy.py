import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CACHE_FILE = ROOT / "data/benchmark/demo_extraction_results.json"
GROUND_TRUTH_FILE = ROOT / "data/benchmark/ground_truth.json"


def normalize(value):
    if isinstance(value, str):
        return " ".join(value.strip().lower().split())
    return value


def compare_value(expected, actual):
    return normalize(expected) == normalize(actual)


def main():
    with CACHE_FILE.open("r", encoding="utf-8-sig") as file:
        extracted = json.load(file)

    with GROUND_TRUTH_FILE.open("r", encoding="utf-8-sig") as file:
        truth = json.load(file)

    results = []

    # Requirement fields
    actual_requirement = extracted["requirement"]["requirements"]
    expected_requirement = truth["requirement"]

    for field, expected in expected_requirement.items():
        if field == "additional_requirements":
            for index, expected_item in enumerate(expected):
                actual_item = (
                    actual_requirement[field][index]
                    if index < len(actual_requirement[field])
                    else None
                )
                results.append((
                    f"Requirement: {field}[{index}]",
                    compare_value(expected_item, actual_item),
                    expected_item,
                    actual_item,
                ))
        else:
            actual = actual_requirement.get(field)
            results.append((
                f"Requirement: {field}",
                compare_value(expected, actual),
                expected,
                actual,
            ))

    # Vendor fields
    actual_vendors = extracted["vendors"]["vendors"]
    expected_vendors = truth["vendors"]

    actual_by_name = {
        item["vendor"].get("vendor_name"): item["vendor"]
        for item in actual_vendors
    }

    for expected_vendor in expected_vendors:
        vendor_name = expected_vendor["vendor_name"]
        actual_vendor = actual_by_name.get(vendor_name)

        for field, expected in expected_vendor.items():
            if field == "vendor_name":
                actual = (
                    actual_vendor.get(field)
                    if actual_vendor else None
                )
                results.append((
                    f"{vendor_name}: {field}",
                    compare_value(expected, actual),
                    expected,
                    actual,
                ))

            elif field == "technical_specifications":
                for spec_name, expected_spec in expected.items():
                    actual_spec = (
                        actual_vendor.get(field, {}).get(spec_name)
                        if actual_vendor else None
                    )
                    results.append((
                        f"{vendor_name}: {spec_name}",
                        compare_value(expected_spec, actual_spec),
                        expected_spec,
                        actual_spec,
                    ))

            else:
                actual = (
                    actual_vendor.get(field)
                    if actual_vendor else None
                )
                results.append((
                    f"{vendor_name}: {field}",
                    compare_value(expected, actual),
                    expected,
                    actual,
                ))

    correct = sum(1 for item in results if item[1])
    total = len(results)
    incorrect = total - correct

    print("\nFIELD-LEVEL EXTRACTION VALIDATION")
    print("=" * 75)

    for label, matched, expected, actual in results:
        status = "PASS" if matched else "FAIL"
        print(f"[{status}] {label}")

        if not matched:
            print(f"       Expected: {expected}")
            print(f"       Actual:   {actual}")

    print("\nACCURACY SUMMARY")
    print("=" * 75)
    print(f"Total fields checked: {total}")
    print(f"Correct fields:       {correct}")
    print(f"Incorrect fields:     {incorrect}")
    print(f"Extraction accuracy:  {correct / total * 100:.2f}%")

    if incorrect:
        print("\nSome extracted fields do not match the ground truth.")
    else:
        print("\nAll checked fields match the ground truth.")

    print("\nNOTE: This result applies only to these two demo PDFs.")


if __name__ == "__main__":
    main()
