from openai import OpenAI
import pandas as pd
from pathlib import Path
import json
import re

from rdflib import Graph, RDF, RDFS, OWL, URIRef


def load_data(input_file, sheet_name=0):

    data = pd.read_excel(
        input_file,
        sheet_name=sheet_name
    )

    column_names = (
        data.iloc[:, 1]
        .dropna()
        .astype(str)
        .str.strip()
        .tolist()
    )

    return column_names

# ==========================================
# 2. LOAD ONTOLOGY CLASSES
# ==========================================


def load_ontology_classes(ontology_file):

    graph = Graph()
    graph.parse(ontology_file)

    classes = set()

    # Extract OWL classes
    for subject in graph.subjects(RDF.type, OWL.Class):
        if isinstance(subject, URIRef):
            classes.add(subject)

    # Extract RDFS classes
    for subject in graph.subjects(RDF.type, RDFS.Class):
        if isinstance(subject, URIRef):
            classes.add(subject)

    ontology_classes = []

    for class_uri in sorted(classes, key=str):

        class_name = re.split(r"[/#]", str(class_uri))[-1]

        labels = list(graph.objects(class_uri, RDFS.label))

        label = str(labels[0]) if labels else class_name

        ontology_classes.append({
            "class_name": class_name,
            "label": label,
            "uri": str(class_uri)
        })

    return ontology_classes

# ==========================================
# 3. GENERATE PROMPT
# ==========================================

def get_prompt(column_names, ontology_classes):

    return f"""
You are an expert in ontology matching and semantic similarity.

Your task is to compare Excel column names with ontology classes.

Excel Columns:
{json.dumps(column_names, indent=2)}

Ontology Classes:
{json.dumps(ontology_classes, indent=2)}

Instructions:

1. Compare every Excel column name with all ontology classes.

2. Identify exact matches and semantically similar classes.

3. Consider:
   - Similar names
   - Similar meanings
   - Synonyms
   - Abbreviations
   - Different naming conventions

4. For each Excel column, return up to 5 relevant
   ontology classes, return not found if no matches.

Return ONLY valid JSON in this format:

{{
    "columns": [
        {{
            "column": "building address",
            "matches": [
                {{
                    "class_name": "BuildingAddress",
                    "uri": "http://example.org/BuildingAddress"
                }}
            ]
        }}
    ]
}}

Do not return markdown.
Do not return explanations outside JSON.
"""


# ==========================================
# 4. MODEL ANALYSIS
# ==========================================

def analyze_with_model(client, model_name, prompt):

    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0
    )

    return response.choices[0].message.content


# ==========================================
# 5. EXTRACT JSON
# ==========================================

def extract_json(text):

    text = text.strip()

    if text.startswith("```json"):
        text = text[7:]

    elif text.startswith("```"):
        text = text[3:]

    if text.endswith("```"):
        text = text[:-3]

    return json.loads(text.strip())


# ==========================================
# 6. COMPARE USING LLM
# ==========================================

def compare_columns(
    input_file,
    ontology_file,
    base_url,
    api_key,
    models
):

    column_names = load_data(input_file)

    ontology_classes = load_ontology_classes(
        ontology_file
    )

    print(f"Excel columns: {len(column_names)}")
    print(f"Ontology classes: {len(ontology_classes)}")

    prompt = get_prompt(
        column_names,
        ontology_classes
    )

    client = OpenAI(
        base_url=base_url,
        api_key=api_key
    )

    results = []

    for model in models:

        print(f"Running model: {model}")

        try:
            answer = analyze_with_model(
                client,
                model,
                prompt
            )

            parsed_answer = extract_json(answer)

            results.append({
                "model": model,
                "response": parsed_answer
            })

        except Exception as e:

            results.append({
                "model": model,
                "error": str(e)
            })

    return results


# ==========================================
# 7. SAVE RESULTS
# ==========================================

def save_results(results, output_file):

    Path(output_file).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            results,
            f,
            ensure_ascii=False,
            indent=4
        )

    print(f"Results saved to: {output_file}")


# ==========================================
# 8. MAIN
# ==========================================

def main():

    INPUT_FILE = r"C:\Users\75909\Downloads\Knowledge_Search_updated.xlsx"

    ONTOLOGY_FILE = r"C:\Users\75909\Desktop\hiwi\hiwi_test\data\input\TEFO_0212.owl"

    OUTPUT_FILE = (
        "data/output"
        "ontology_matches.json"
    )

    MODELS = [
        "gpt-oss-120b"
    ]

    BASE_URL = "https://chat.kiconnect.nrw/api/v1"
    API_KEY = "6accc00f0e6d635d72fb716c:+EZitVoIXtGMayhAle8wKzGvzx3Uy/+yVT1hA0Sx8yY="

    results = compare_columns(
        input_file=INPUT_FILE,
        ontology_file=ONTOLOGY_FILE,
        base_url=BASE_URL,
        api_key=API_KEY,
        models=MODELS
    )

    save_results(
        results,
        OUTPUT_FILE
    )


if __name__ == "__main__":
    main()