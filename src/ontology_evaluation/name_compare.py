import pandas as pd
from owlready2 import get_ontology


def compare_names(excel_file, ontology_file):
    # Read Excel
    df = pd.read_excel(excel_file)

    excel_names = (
        df["Variable name"]
        .dropna()
        .astype(str)
        .str.strip()
        .str.lower()
    )

    excel_names = set(excel_names)

    # Load ontology
    onto = get_ontology(ontology_file).load()

    # Collect classes + properties
    ontology_terms = set()

    ontology_terms.update(
        cls.name.strip().lower()
        for cls in onto.classes()
    )

    ontology_terms.update(
        prop.name.strip().lower()
        for prop in onto.object_properties()
    )

    ontology_terms.update(
        prop.name.strip().lower()
        for prop in onto.data_properties()
    )

    # Compare
    matches = excel_names & ontology_terms
    missing_in_ontology = excel_names - ontology_terms

    print(f"\nMatches found: {len(matches)}")
    print(f"Not found: {len(missing_in_ontology)}")

    print("\n=== MATCHES ===")
    for item in sorted(matches):
        print(item)

    print("\n=== EXCEL VARIABLES NOT IN ONTOLOGY ===")
    for item in sorted(missing_in_ontology):
        print(item)

    return matches, missing_in_ontology


def main():
    excel_file = r"C:\Users\75909\Downloads\Data\Data\TEF TSO\Fault Detection and Clasification Data.xlsx"

    ontology_file = r"C:\Users\75909\Desktop\hiwi\hiwi_test\data\input\TEFO_0212.owl"

    compare_names(excel_file, ontology_file)


if __name__ == "__main__":
    main()
