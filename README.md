# Acceptance Criteria Validator

A Gradio interface that validates the acceptance criteria in a Jira issue against evidence supplied through drag-and-drop document uploads.

## Run locally

1. Create and activate a Python virtual environment.
2. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Configure `.env` with `DOCUMENT_INTELLIGENCE_ENDPOINT`, `JIRA_URL`, `JIRA_EMAIL`, `JIRA_TOKEN`, and `OPENAI_API_KEY`. Azure authentication is provided through `DefaultAzureCredential`.
4. Start the app:

   ```bash
   python app.py
   ```

Enter a Jira issue key (the default is `SCRUM-7`), upload one or more supported evidence documents, and select **Run validation**.

Supported upload formats: PDF, PNG, JPEG, TIFF, BMP, HEIC, DOCX, XLSX, and PPTX.
