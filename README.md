# Mini-Assignment 4: CrewAI Orchestration

## Pipeline Overview
This project implements a 2-stage CrewAI pipeline:

1. **Research Stage (`research`)**
- Crew: `research_crew`
- Purpose: collect structured facts, trends, and risks for a topic.
- Output: research brief in markdown.

2. **Analysis Stage (`analysis`)**
- Crew: `analysis_crew`
- Purpose: transform research into an executive summary, recommendations, and mitigations.
- Input: output from `research` via `previous_result` in `crew.kickoff(inputs={...})`.

## Files
- `crews.py`: defines agents, tasks, and crews for each stage.
- `pipeline.py`: orchestration logic (sequencing, retries, checkpointing, resume).
- `checkpoint.json`: sample successful checkpoint.
- `output.txt`: sample execution log.
- `requirements.txt`: Python dependencies.
- `prompt-log.md`: full AI chat history used during development.

## Reliability Features Implemented
- **Retry logic**: up to 3 retries per stage with exponential backoff.
- **Checkpointing**: saves each completed stage to `checkpoint.json`.
- **Resume support**: re-run skips stages already in checkpoint and continues from the next stage.

## Setup
1. Create and activate a Python 3.10-3.13 environment.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Create a local `.env` file (do not commit):
   ```env
   DEEPSEEK_API_KEY=your_key_here
   DEEPSEEK_API_BASE=https://api.deepseek.com
   DEEPSEEK_MODEL=deepseek-chat
   ```
  Note: for OpenAI-compatible gateways, keep `DEEPSEEK_MODEL` as `deepseek-chat` (no provider prefix), and use a base URL that resolves to a `/v1` endpoint.

## Run Pipeline
```bash
python pipeline.py --topic "AI agents in software engineering education"
```

Optional flags:
- `--checkpoint checkpoint.json`
- `--retries 3`
- `--delay 2`

## Resume After Failure
- Re-run the same command.
- The orchestrator reads `checkpoint.json`, skips completed stages, and continues from the first incomplete stage.

## Challenges and Solutions
- **Challenge**: handling transient API errors.
  **Solution**: retry with exponential backoff and detailed stage logs.
- **Challenge**: avoiding repeated work after interruption.
  **Solution**: stage-level checkpoint file and skip logic on restart.
- **Challenge**: keeping API keys secure.
  **Solution**: load secrets from local `.env` using `python-dotenv`.
