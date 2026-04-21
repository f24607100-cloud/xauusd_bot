# Coding Conventions

## Language Standards
- **Python**: PEP 8 style, Type hints are mandatory for all public functions/classes.
- **JavaScript/React**: Functional components, Hooks-based state management, standard ESLint rules.

## Naming Conventions
- **Files**: Lowercase with hyphens (e.g., `market-analyst.py`) or underscores (standard Python convention used in this project).
- **Functions/Variables**: `snake_case` in Python, `camelCase` in JS.
- **Classes**: `PascalCase`.

## API Design
- RESTful endpoints under `/api/v1`.
- JSON-based communication.
- Consistent error handling with Pydantic models.

## Logging
- Use structured logging (as seen in `api/main.py`).
- Include extra context where possible (e.g., event IDs, user IDs).
