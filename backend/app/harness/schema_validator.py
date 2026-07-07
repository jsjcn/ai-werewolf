from __future__ import annotations

import json
import re

from pydantic import ValidationError

from app.game.actions import AgentAction


class SchemaValidator:
    def parse(self, raw: str) -> tuple[AgentAction | None, str]:
        """
        Parse raw LLM output into AgentAction with smart JSON extraction.

        Tries multiple strategies:
        1. Direct JSON parsing
        2. Extract JSON from code blocks (```json ... ```)
        3. Extract first complete JSON object from mixed content
        4. Fix common JSON errors (trailing commas, comments, missing braces)
        """
        # Strategy 1: Direct parsing (fastest path)
        data = self._try_direct_parse(raw)

        # Strategy 2: Extract from code blocks
        if data is None:
            data = self._try_extract_code_block(raw)

        # Strategy 3: Extract first complete JSON object
        if data is None:
            data = self._try_extract_json_object(raw)

        # Strategy 4: Fix common errors and retry
        if data is None:
            data = self._try_fix_and_parse(raw)

        if data is None:
            return None, "json_decode_error: unable to extract valid JSON from output"

        # Validate against schema
        try:
            return AgentAction.model_validate(data), ""
        except ValidationError as exc:
            return None, f"schema_validation_error: {exc}"

    def _try_direct_parse(self, text: str) -> dict | None:
        """Try to parse the text directly as JSON."""
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None

    def _try_extract_code_block(self, text: str) -> dict | None:
        """Extract JSON from markdown code blocks like ```json ... ```"""
        pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
        match = re.search(pattern, text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(1))
            except json.JSONDecodeError:
                pass
        return None

    def _try_extract_json_object(self, text: str) -> dict | None:
        """Extract the first complete JSON object from mixed content."""
        start = text.find('{')
        if start == -1:
            return None

        # Use stack to match braces, respecting strings
        stack = 0
        in_string = False
        escape = False

        for i in range(start, len(text)):
            char = text[i]

            if escape:
                escape = False
                continue

            if char == '\\':
                escape = True
                continue

            if char == '"':
                in_string = not in_string
                continue

            if in_string:
                continue

            if char == '{':
                stack += 1
            elif char == '}':
                stack -= 1
                if stack == 0:
                    # Found complete JSON object
                    try:
                        return json.loads(text[start:i+1])
                    except json.JSONDecodeError:
                        return None

        return None

    def _try_fix_and_parse(self, text: str) -> dict | None:
        """Try to fix common JSON errors and parse."""
        # Remove single-line comments
        text = re.sub(r'//.*?$', '', text, flags=re.MULTILINE)

        # Remove multi-line comments
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.DOTALL)

        # Remove trailing commas before closing braces/brackets
        text = re.sub(r',(\s*[}\]])', r'\1', text)

        # Try to balance braces
        open_braces = text.count('{')
        close_braces = text.count('}')
        if open_braces > close_braces:
            text += '}' * (open_braces - close_braces)

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return None

