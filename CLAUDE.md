# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

BlossomAgent is a multi-agent engagement system built with Flask that provides AI-powered engagement agents for various use cases like DAOs, communities, and organizations. The system uses multiple specialized agents working together to provide personalized engagement strategies.

## Architecture

### Core Components

- **Main Flask Application** (`main.py`): Web interface and API endpoints
- **Agent System** (`agents/`): 8 specialized engagement agents with base class inheritance
- **Framework** (`utils/framework.py`): Central orchestration system managing all components
- **LLM Integration** (`llm/`): Provider management for OpenAI, Anthropic, and Google AI
- **Database Layer** (`data/`): SQLAlchemy models for users, API keys, and engagement metrics
- **State Management** (`graph/`): Persistent state storage for agents and system state

### Agent Architecture

All agents inherit from `BaseAgent` class in `agents/base_agent.py`. The 8 engagement agents are:
- Motivation Mapping Agent
- Goal Setting Agent  
- Behavior Monitoring Agent
- Social Dynamics Agent
- Emotional Anchoring Agent
- Habit Formation Agent
- Evolution Agent
- Analytics Agent

Each agent runs asynchronously and can be activated/deactivated independently through the web interface.

## Development Commands

### Environment Setup
```bash
# Install dependencies using Python 3.11+
python3 -m pip install -e .
```

### Running the Application
```bash
# Run Flask development server
python3 main.py

# Alternative using Flask CLI
flask run --host=0.0.0.0 --port=5000 --debug
```

### Database Management
```bash
# Initialize database (handled automatically on startup)
python3 -c "from main import app, db; app.app_context().push(); db.create_all()"
```

## Key Environment Variables

- `SESSION_SECRET`: Flask session secret key
- `DATABASE_URL`: SQLAlchemy database connection string
- LLM provider API keys (OpenAI, Anthropic, Google)

## Important Implementation Details

### Agent Lifecycle
- Agents are managed by `AgentManager` in `utils/agent_manager.py`
- Each agent runs in its own async loop with start/stop capabilities
- Agent state is persisted using `StateManager` in `graph/state_manager.py`

### API Authentication
- Uses custom API key system with Bearer token authentication
- API keys are managed through the web interface at `/api-access`
- Two main API endpoints: `/api/v1/generate` and `/api/v1/analyze`

### Database Schema
- Uses SQLAlchemy with Flask-SQLAlchemy extension
- Main models: `User`, `APIKey`, `EngagementMetrics`
- Database initialization happens automatically on app startup

### LLM Provider Management
- Supports multiple LLM providers through `LLMProviderManager`
- Provider selection handled in `llm/providers.py`
- Default provider is OpenAI for agent responses

## File Structure Notes

- `templates/`: Jinja2 HTML templates for web interface
- `tools/api.py`: Additional API utilities
- `utils/`: Core utility modules (display, progress tracking, visualization)
- `attached_assets/`: Documentation and reference materials
- `.local/`, `__pycache__/`: Generated directories (ignored by git)

## Testing

No specific test framework is configured. When adding tests, check for existing testing patterns in the codebase first.