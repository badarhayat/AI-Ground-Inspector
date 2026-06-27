# AI Ground Inspector

A professional Streamlit application for surface mine safety inspections using Google Gemini vision-capable analysis.

## Features

- Upload 1-20 mine photographs
- Automatic image classification (bench, haul road, waste dump, crusher, stockpile, workshop, other)
- Category-aware safety analysis per image
- Consolidated final inspection assessment
- Strict structured JSON validation with Pydantic
- Downloadable professional PDF report
- Modular architecture for future external system integration

## Quick Start

1. Create and activate a Python environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the project root:

```bash
copy .env.example .env
```

4. Add your Google Gemini API key to `.env`:

```env
GOOGLE_API_KEY=your_actual_api_key
```

5. Run the app:

```bash
streamlit run app.py
```

## Project Structure

- `app.py`: Streamlit interface and workflow orchestration
- `inspector/analyzer.py`: Google Gemini API integration and analysis pipeline
- `inspector/prompts.py`: Classification, analysis, and merge prompts
- `inspector/schemas.py`: Pydantic schemas and validation models
- `inspector/report_generator.py`: Professional PDF report generation
- `inspector/utils.py`: Image utilities, parsing, and error helpers
