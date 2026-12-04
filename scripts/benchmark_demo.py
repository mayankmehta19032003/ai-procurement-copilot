import argparse
import json
import statistics
import time
from pathlib import Path

from app.services.requirement_pipeline import process_requirement_pdf
from app.services.vendor_pipeline import process_vendor_pdf
from app.services.vendor_comparator import compare_vendors


ROOT = Path(__file__).resolve().parents[1]

REQUIREMENT_PDF = ROOT / "data/demo/demo_requirement.pdf"
VENDOR_PDF = ROOT / "data/demo/demo_vendor_quotations.pdf"

CACHE_DIR = ROOT / "data/benchmark"
CACHE_FILE = CACHE_DIR / "demo_extraction_results.json"

EXPECTED_STATUSES = {
    "Alpha Technologies": "Unknown",
    "Beta Systems": "Fail",
    "Gamma Computers": "Unknown",
    "Delta Technologies": "Fail",
}


def load_or_extract(refresh=False):
    if CACHE_FILE.exists() and not refresh:
        print("Loading cached extraction results...")
        with CACHE_FILE.open("r", encoding="utf-8") as file:
            cached = json.load(file)

        return cached["requirement"], cached["vendors"], None

    print("Running requirement extraction...")
    start = time.perf_counter()
    requirement = process_requirement_pdf(REQUIREMENT_PDF)
    requirement_time = time.perf_counter() - start

    print("Running vendor extraction...")
    start = time.perf_counter()
    vendors = process_vendor_pdf(VENDOR_PDF)
    vendor_time = time.perf_counter() - start

    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    with CACHE_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            {
                "requirement": requirement,
                "vendors": vendors,
            },
            file,
            indent=2,
            ensure_ascii=False,
        )

    return requirement, vendors, {
        "requirement_seconds": requirement_time,
        "vendor_seconds": vendor_time,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Run Gemini extraction again instead of using cached results.",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=100,
        help="Number of comparator runs.",
    )
    args = parser.parse_args()

    if args.iterations < 1:
        parser.error("--iterations must be at least 1")

    requirement, vendors, extraction_times = load_or_extract(args.refresh)

    print("\nRunning deterministic comparison benchmark...")

    durations = []
    result = None

    for _ in range(args.iterations):
        start = time.perf_counter()
        result = compare_vendors(requirement, vendors)
        durations.append(time.perf_counter() - start)

    actual_statuses = {
        item["vendor_name"]: item["overall_status"]
        for item in result["comparisons"]
    }

    correct = 0
    print("\nVENDOR DECISION VALIDATION")
    print("-" * 60)

    for vendor_name, expected in EXPECTED_STATUSES.items():
        actual = actual_statuses.get(vendor_name, "MISSING")
        passed = actual == expected

        if passed:
            correct += 1

        print(
            f"{vendor_name}: expected={expected}, "
            f"actual={actual}, match={passed}"
        )

    accuracy = correct / len(EXPECTED_STATUSES) * 100

    print("\nBENCHMARK SUMMARY")
    print("-" * 60)

    if extraction_times:
        print(
            "Requirement extraction:",
            f"{extraction_times['requirement_seconds']:.2f} seconds",
        )
        print(
            "Vendor extraction:",
            f"{extraction_times['vendor_seconds']:.2f} seconds",
        )
        print(
            "Total extraction:",
            f"{sum(extraction_times.values()):.2f} seconds",
        )
    else:
        print("Extraction: cached results used; Gemini was not called.")

    print("Comparison iterations:", args.iterations)
    print("Median comparison:", f"{statistics.median(durations) * 1000:.4f} ms")
    print("Minimum comparison:", f"{min(durations) * 1000:.4f} ms")
    print("Maximum comparison:", f"{max(durations) * 1000:.4f} ms")
    print(f"Vendor decision matches: {correct}/{len(EXPECTED_STATUSES)}")
    print(f"Decision match rate: {accuracy:.2f}%")

    print("\nNOTE:")
    print("Decision match rate is measured only against this demo dataset.")
    print("It is not a general measure of procurement accuracy.")


if __name__ == "__main__":
    main()
