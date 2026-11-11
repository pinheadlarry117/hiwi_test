from openai import OpenAI
import pandas as pd
from pathlib import Path
import json
import re


def load_schema(input_file):
    df = pd.read_excel(input_file)

    df["table name"] = df["table name"].ffill()
    df = df.dropna(how="all")

    return df


def extract_json(text):
    # Remove markdown code fences
    text = text.strip()

    text = re.sub(
        r"^```json\s*",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"\s*```$",
        "",
        text
    )

    # Extract JSON object
    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1:
        raise ValueError("No JSON object found")

    json_text = text[start:end + 1]

    return json.loads(json_text)


def load_data(input_file, nrows_preview=10):
    data = pd.read_csv(input_file)

    preview = pd.read_csv(
        input_file,
        nrows=nrows_preview
    )

    return data, preview

def build_schema_text(df):
    schema_text = []

    for table_name, group in df.groupby("table name"):
        schema_text.append(f"Table: {table_name}")

        for _, row in group.iterrows():
            column_name = row["column name"]

            if pd.notna(column_name):
                schema_text.append(f"  - {column_name}")

        schema_text.append("")

    return "\n".join(schema_text)


def get_prompt(schema_text):
    return f"""
You are a knowledgeable assistant who helps determine which columns should be anonymized.

You have expert knowledge of:

- Data Catalog Vocabulary (DCAT)
- Data Privacy Vocabulary (DPV)

Dataset Schema:

{schema_text}

Instructions:

1. Review every table and column.
2. For every column provide:
   - anonymization_need (Yes/No)
3. Consider direct identifiers, quasi-identifiers, location data, timestamps, sensor identifiers and personal information.
4. Return ALL columns.

Return ONLY valid JSON.

{{
  "columns": [
    {{
      "table": "table_name",
      "column": "column_name",
      "anonymization_need": "Yes",
      "reasoning": "reason"
      ]
    }}
  ]
}}
"""
    


def analyze_with_model(
    client,
    model_name,
    prompt
):
    try:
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

    except Exception as e:
        return f"ERROR: {e}"


def analyze_columns(
    input_file,
    base_url,
    api_key,
    models
):
    df = load_schema(input_file)
    df = df.head(100)

    schema_text = build_schema_text(df)

    prompt = get_prompt(schema_text)

    client = OpenAI(
        base_url=base_url,
        api_key=api_key
    )

    results = []

    for model in models:

        print(f"Running {model}...")

        answer = analyze_with_model(
            client=client,
            model_name=model,
            prompt=prompt
        )

        try:
            parsed_answer = extract_json(answer)
        except Exception:
            parsed_answer = {
                "raw_response": answer
            }

        results.append(
            {
                "model": model,
                "response": parsed_answer
            }
        )

    return pd.DataFrame(results)


def save_results(
    df,
    output_file
):
    Path(output_file).parent.mkdir(
        parents=True,
        exist_ok=True
    )

    records = df.to_dict(
        orient="records"
    )

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            records,
            f,
            indent=4,
            ensure_ascii=False
        )

    print(f"Results saved to: {output_file}")


def main():

    INPUT_FILE = r"C:\Users\75909\Downloads\data_10_lines_complete_data.xlsx"

    OUTPUT_FILE = (
        "data/output/excel/"
        "anonymization_analysis1.json"
    )

    MODELS = [
        "mistral-small-4-119b-2603"
    ]

    BASE_URL = "https://chat.kiconnect.nrw/api/v1"
    API_KEY = "6accc00f0e6d635d72fb716c:+EZitVoIXtGMayhAle8wKzGvzx3Uy/+yVT1hA0Sx8yY="

    results_df = analyze_columns(
        input_file=INPUT_FILE,
        base_url=BASE_URL,
        api_key=API_KEY,
        models=MODELS
    )

    save_results(
        results_df,
        OUTPUT_FILE
    )

    print(results_df)


if __name__ == "__main__":
    main()




"""
You are a knowledgeable assistant who helps decide which columns should be anonymized.

Columns:
{column_names}

Table Preview:
{table_preview}

For every column provide:
- confidence_score (0-100)
- anonymization_need (Yes/No)
- reasoning

Return ONLY valid JSON in this format:

{{
  "columns": [
    {{
      "column": "column_name",
      "confidence_score": 95,
      "anonymization_need": "Yes",
      "reasoning": "reason"
    }}
  ]
}}

Do not return markdown.
Do not return explanations outside the JSON.
"""


"""
You are a knowledgeable assistant who helps decide which columns should be anonymized.

You have expert knowledge of:
- Data Catalog Vocabulary (DCAT)
- Data Privacy Vocabulary (DPV)

Columns:
{column_names}

Table Preview:
{table_preview}

Instructions:

1. Review the table and column names.
2. Give a confidence score related to the anonymization need (%) for every column and identify columns that should be anonymized.
3. Explain the reasons based on privacy and data protection principles for each column which needs anonymization.
5. Return the answer of second instruction in the following structured format: | **Column**                     | **Confidence Score (%)** | **Anonymization Need** | **Reasoning** |.
"""

"""
Review the ontology context.

Ontology Context:
{ontology_context}

Then help to decide which columns should be anonymized.

Columns:
{column_names}

Table Preview:
{table_preview}

Instructions:
1. Review the table and column names
2. For every column provide: confidence_score in percentage about the likelihood of needing anonymization, anonymization_need (Yes/No) and reasoning

Return ONLY valid JSON in this format:

{{
  "columns": [
    {{
      "column": "column_name",
      "confidence_score": 95,
      "anonymization_need": "Yes",
      "reasoning": "reason"
    }}
  ]
}}

Do not return markdown.
Do not return explanations outside the JSON.

3. Explain the reasons based on privacy and data protection principles for each column which needs anonymization.
"""
