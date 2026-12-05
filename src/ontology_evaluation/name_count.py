from owlready2 import get_ontology
from collections import defaultdict


def main():
    onto = get_ontology(r"C:\Users\75909\Desktop\hiwi\hiwi_test\data\input\TEFO_0212.owl").load()

    class_map = defaultdict(list)

    for cls in onto.classes():
        class_map[cls.name].append(cls)

    duplicate_count = 0

    print("=== DUPLICATE CLASSES ===")

    for class_name, classes in class_map.items():
        if len(classes) > 1:
            duplicate_count += 1

            print(f"\nClass: {class_name}")
            print(f"Count: {len(classes)}")

            for cls in classes:
                print(f"  Namespace: {cls.namespace.base_iri}")
                print(f"  IRI      : {cls.iri}")

    print(f"\nDuplicate class names found: {duplicate_count}")


if __name__ == "__main__":
    main()