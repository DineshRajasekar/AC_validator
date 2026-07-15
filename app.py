"""Gradio front end for validating Jira acceptance criteria against uploaded files."""

import json
import mimetypes
import os
import re
from pathlib import Path
from typing import Any

import gradio as gr
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from jira import JIRA
from openai import OpenAI


load_dotenv(override=True)

MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
SUPPORTED_FILE_TYPES = [
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".tif",
    ".tiff",
    ".bmp",
    ".heic",
    ".docx",
    ".xlsx",
    ".pptx",
]
SYSTEM_PROMPT = """You are a strict QA validation assistant.
Evaluate each acceptance criterion independently against the provided evidence text.
Return only JSON with this shape:
{
  "results": [
    {"ac_id":"AC-1","verdict":"PASS|FAIL","rationale":"short text","confidence":0.0}
  ]
}
Include one result for every input ac_id exactly once.
"""


def required_setting(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise gr.Error(f"Missing required configuration: {name}. Add it to your .env file.")
    return value


def create_clients() -> tuple[DocumentIntelligenceClient, JIRA, OpenAI]:
    doc_client = DocumentIntelligenceClient(
        endpoint=required_setting("DOCUMENT_INTELLIGENCE_ENDPOINT"),
        credential=DefaultAzureCredential(),
    )
    jira_client = JIRA(
        server=required_setting("JIRA_URL"),
        basic_auth=(required_setting("JIRA_EMAIL"), required_setting("JIRA_TOKEN")),
    )
    openai_client = OpenAI(api_key=required_setting("OPENAI_API_KEY"))
    return doc_client, jira_client, openai_client


def extract_text(doc_client: DocumentIntelligenceClient, uploaded_files: list[str]) -> str:
    extracted_documents = []
    for uploaded_file in uploaded_files:
        file_path = Path(uploaded_file)
        extension = file_path.suffix.lower()
        if extension not in SUPPORTED_FILE_TYPES:
            raise gr.Error(
                f"Unsupported file type: {file_path.name}. "
                f"Upload one of: {', '.join(SUPPORTED_FILE_TYPES)}."
            )

        content_type = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
        with file_path.open("rb") as file_handle:
            result = doc_client.begin_analyze_document(
                "prebuilt-read",
                body=file_handle,
                content_type=content_type,
            ).result()

        content = getattr(result, "content", None)
        if not content and getattr(result, "paragraphs", None):
            content = "\n".join(
                paragraph.content
                for paragraph in result.paragraphs
                if getattr(paragraph, "content", None)
            )
        if not content:
            raise gr.Error(f"No readable text was found in {file_path.name}.")
        extracted_documents.append(f"Source file: {file_path.name}\n{content}")

    return "\n\n---\n\n".join(extracted_documents)


def adf_to_text(value: Any) -> str:
    """Convert Jira's Atlassian Document Format into plain text when necessary."""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        text = value.get("text", "")
        children = value.get("content", [])
        return text + "\n" + "\n".join(adf_to_text(child) for child in children)
    if isinstance(value, list):
        return "\n".join(adf_to_text(item) for item in value)
    return ""


def parse_ac_blocks(description: str) -> list[dict[str, str]]:
    sections = re.findall(r"h3\.\s*(.*?)(?=\nh3\.|\Z)", description, flags=re.DOTALL | re.IGNORECASE)
    ac_items = []
    for section in sections:
        lines = [line.strip() for line in section.splitlines() if line.strip()]
        if not lines:
            continue
        match = re.match(r"(AC-\d+)", lines[0], flags=re.IGNORECASE)
        ac_id = match.group(1).upper() if match else f"AC-{len(ac_items) + 1}"
        ac_text = "\n".join(lines[1:]).strip() if len(lines) > 1 else lines[0]
        if ac_text:
            ac_items.append({"ac_id": ac_id, "ac_text": ac_text})
    return ac_items


def chunked(items: list[dict[str, str]], size: int):
    for start in range(0, len(items), size):
        yield items[start : start + size]


def evaluate_acs(
    openai_client: OpenAI, ac_items: list[dict[str, str]], evidence_text: str, batch_size: int = 10
) -> list[dict[str, Any]]:
    results = []
    for batch in chunked(ac_items, batch_size):
        response = openai_client.chat.completions.create(
            model=MODEL,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": json.dumps({"acceptance_criteria": batch, "evidence": evidence_text}),
                },
            ],
        )
        try:
            results.extend(json.loads(response.choices[0].message.content).get("results", []))
        except (AttributeError, json.JSONDecodeError) as error:
            raise gr.Error("The validation model returned an unreadable response. Please try again.") from error
    return results


def validate(issue_key: str, uploaded_files: list[str] | None):
    issue_key = (issue_key or "").strip().upper()
    if not issue_key:
        raise gr.Error("Enter a Jira issue key, for example SCRUM-7.")
    if not uploaded_files:
        raise gr.Error("Upload at least one document before running validation.")

    doc_client, jira_client, openai_client = create_clients()
    evidence_text = extract_text(doc_client, uploaded_files)
    issue = jira_client.issue(issue_key)
    description = adf_to_text(getattr(issue.fields, "description", None)).strip()
    ac_items = parse_ac_blocks(description)
    if not ac_items:
        raise gr.Error(f"No h3 acceptance-criteria sections were found in Jira issue {issue_key}.")

    model_results = evaluate_acs(openai_client, ac_items, evidence_text)
    results_by_id = {str(item.get("ac_id", "")).upper(): item for item in model_results}
    rows = []
    for ac in ac_items:
        result = results_by_id.get(ac["ac_id"], {})
        verdict = str(result.get("verdict", "FAIL")).upper()
        rows.append([
            ac["ac_id"],
            "PASS" if verdict == "PASS" else "FAIL",
            result.get("confidence", ""),
            result.get("rationale", "No rationale returned."),
        ])

    pass_count = sum(row[1] == "PASS" for row in rows)
    summary = (
        f"### Validation complete: {issue_key}\n\n"
        f"{len(rows)} acceptance criteria assessed — **{pass_count} passed** and "
        f"**{len(rows) - pass_count} failed**."
    )
    return summary, rows


with gr.Blocks(title="Correspondence Demo") as demo:
    gr.Markdown(
        "# Correspondence Demo\n"
        "Validate Jira acceptance criteria against one or more uploaded documents."
    )
    with gr.Row():
        issue_key_input = gr.Textbox(
            label="Jira issue key",
            value="SCRUM-7",
            placeholder="e.g. SCRUM-7",
            scale=1,
        )
        uploaded_files_input = gr.File(
            label="Evidence documents",
            file_count="multiple",
            file_types=SUPPORTED_FILE_TYPES,
            type="filepath",
            scale=2,
        )
    validate_button = gr.Button("Run validation", variant="primary")
    summary_output = gr.Markdown()
    results_output = gr.Dataframe(
        headers=["Acceptance criterion", "Verdict", "Confidence", "Rationale"],
        datatype=["str", "str", "str", "str"],
        interactive=False,
        wrap=True,
        label="Validation results",
    )

    validate_button.click(
        fn=validate,
        inputs=[issue_key_input, uploaded_files_input],
        outputs=[summary_output, results_output],
    )


if __name__ == "__main__":
   demo.launch(
    theme=gr.themes.Soft(),
    server_name="0.0.0.0",
    server_port=8080,
)
