"""Export strict-PASS VCF alternate alleles to CSV using cyvcf2."""
import argparse
import csv
from pathlib import Path
from cyvcf2 import VCF


def export_pass(input_path, output_path):
    if Path(input_path).resolve() == Path(output_path).resolve():
        raise ValueError("Input and output must be different files")
    vcf = VCF(str(input_path))
    rows = 0
    try:
        with open(output_path, "x", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["chromosome", "position", "reference", "alternate", "quality"])
            for variant in vcf:
                # FILTER alone is None for both PASS and missing '.'.
                if variant.FILTERS != ["PASS"]:
                    continue
                for alt in variant.ALT:
                    if alt not in (None, "."):
                        writer.writerow([variant.CHROM, variant.POS, variant.REF, alt,
                                         variant.QUAL if variant.QUAL is not None else ""])
                        rows += 1
    finally:
        vcf.close()
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_vcf")
    parser.add_argument("output_csv")
    args = parser.parse_args()
    print(f"Exported {export_pass(args.input_vcf, args.output_csv)} alternate alleles")


if __name__ == "__main__":
    main()
