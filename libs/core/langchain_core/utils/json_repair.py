"""JSON repair utilities for handling malformed JSON strings."""

from __future__ import annotations

import json
import re
from typing import Any


def repair_json(json_str: str) -> str:
    """Repair common malformed JSON patterns.
    
    This function attempts to fix common issues in malformed JSON strings:
    - Incomplete strings (missing closing quotes)
    - Missing closing brackets/braces
    - Trailing commas
    - Unescaped quotes within strings
    - Incomplete escape sequences
    
    Args:
        json_str: The potentially malformed JSON string to repair.
        
    Returns:
        A repaired JSON string that should be valid JSON.
    """
    if not json_str or not json_str.strip():
        return '{}'
    
    # First, try to parse as-is to see if it's already valid
    try:
        json.loads(json_str)
        return json_str
    except json.JSONDecodeError:
        pass
    
    # Start repair process
    repaired = json_str.strip()
    
    # Fix common patterns step by step
    repaired = _fix_trailing_commas(repaired)
    repaired = _fix_incomplete_strings(repaired)
    repaired = _fix_unescaped_quotes(repaired)
    repaired = _fix_incomplete_structures(repaired)
    repaired = _fix_incomplete_escapes(repaired)
    
    return repaired


def _fix_trailing_commas(json_str: str) -> str:
    """Remove trailing commas before closing brackets/braces."""
    # Remove trailing commas before closing braces or brackets
    json_str = re.sub(r',\s*}', '}', json_str)
    json_str = re.sub(r',\s*]', ']', json_str)
    return json_str


def _fix_incomplete_strings(json_str: str) -> str:
    """Fix incomplete strings by adding missing closing quotes."""
    lines = json_str.split('\n')
    fixed_lines = []
    
    for line in lines:
        # Check if line has an odd number of unescaped quotes
        quote_count = 0
        escaped = False
        
        for char in line:
            if char == '\\' and not escaped:
                escaped = True
            elif char == '"' and not escaped:
                quote_count += 1
                escaped = False
            else:
                escaped = False
        
        # If odd number of quotes, we likely have an incomplete string
        if quote_count % 2 == 1:
            # Add closing quote at the end, but before any trailing punctuation
            line = re.sub(r'([^"\s])\s*$', r'\1"', line)
            if not line.endswith('"'):
                line += '"'
        
        fixed_lines.append(line)
    
    return '\n'.join(fixed_lines)


def _fix_unescaped_quotes(json_str: str) -> str:
    """Fix unescaped quotes within string values."""
    # This is a simplified approach - look for quotes within string values
    # and escape them if they're not already escaped
    result = []
    in_string = False
    escaped = False
    
    i = 0
    while i < len(json_str):
        char = json_str[i]
        
        if char == '\\' and not escaped:
            escaped = True
            result.append(char)
        elif char == '"':
            if not in_string:
                # Starting a string
                in_string = True
                result.append(char)
            elif escaped:
                # Already escaped quote
                result.append(char)
                escaped = False
            else:
                # Check if this might be an unescaped quote within a string
                # Look ahead to see if there's more content that suggests we're still in a string
                if i + 1 < len(json_str):
                    next_chars = json_str[i+1:i+10]  # Look ahead a bit
                    # If we see characters that suggest we're still in a string value
                    if re.match(r'[^,}\]\s]', next_chars):
                        # This might be an unescaped quote, escape it
                        result.append('\\"')
                    else:
                        # This is likely the end of the string
                        in_string = False
                        result.append(char)
                else:
                    # End of input, close the string
                    in_string = False
                    result.append(char)
        else:
            result.append(char)
            if escaped:
                escaped = False
        
        i += 1
    
    return ''.join(result)


def _fix_incomplete_structures(json_str: str) -> str:
    """Fix incomplete JSON structures by adding missing closing brackets/braces."""
    stack = []
    in_string = False
    escaped = False
    
    for char in json_str:
        if escaped:
            escaped = False
            continue
            
        if char == '\\':
            escaped = True
            continue
            
        if char == '"' and not escaped:
            in_string = not in_string
            continue
            
        if not in_string:
            if char == '{':
                stack.append('}')
            elif char == '[':
                stack.append(']')
            elif char in '}]':
                if stack and stack[-1] == char:
                    stack.pop()
    
    # Add missing closing characters
    return json_str + ''.join(reversed(stack))


def _fix_incomplete_escapes(json_str: str) -> str:
    """Fix incomplete escape sequences at the end of strings."""
    # Remove trailing backslashes that aren't part of valid escape sequences
    # This is a simple approach - remove single backslashes at the end of lines
    lines = json_str.split('\n')
    fixed_lines = []
    
    for line in lines:
        # If line ends with a single backslash (not \\), remove it
        if line.endswith('\\') and not line.endswith('\\\\'):
            line = line[:-1]
        fixed_lines.append(line)
    
    return '\n'.join(fixed_lines)


def safe_json_loads(json_str: str, **kwargs: Any) -> Any:
    """Safely load JSON with repair fallback.
    
    First attempts standard json.loads, then falls back to repair_json
    if that fails.
    
    Args:
        json_str: The JSON string to parse.
        **kwargs: Additional arguments to pass to json.loads.
        
    Returns:
        The parsed JSON object.
        
    Raises:
        json.JSONDecodeError: If both standard parsing and repair fail.
    """
    try:
        return json.loads(json_str, **kwargs)
    except json.JSONDecodeError:
        # Try to repair and parse again
        repaired = repair_json(json_str)
        return json.loads(repaired, **kwargs)
