from __future__ import annotations

import asyncio
import inspect
from collections.abc import Callable, Sequence
from typing import Any, Dict, List, Optional, Union, cast

from langchain_core.language_models import BaseLanguageModel
from langchain_core.messages import BaseMessage, ToolMessage
from langchain_core.runnables import Runnable, RunnableConfig
from langchain_core.tools import BaseTool
from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import create_react_agent

from langchain.agents.middleware import (
    ModelRequest,
    ModelResponse,
    MiddlewareFunction,
    apply_middleware,
)
from langchain.agents.structured_output import (
    StructuredOutputInfo,
    ToolStrategy,
    get_structured_output_tools,
)


def _get_bound_model(
    model: BaseLanguageModel,
    tools: Sequence[BaseTool],
    response_format: Optional[Union[ToolStrategy, Any]] = None,
    structured_output_tools: Optional[Dict[str, StructuredOutputInfo]] = None,
    effective_response_format: Optional[Union[ToolStrategy, Any]] = None,
) -> BaseLanguageModel:
    """Get the model bound with tools and response format.
    
    Args:
        model: The base language model
        tools: Regular tools to bind
        response_format: Original response format from create_agent
        structured_output_tools: All structured output tools from original format
        effective_response_format: Runtime-narrowed response format from middleware
    """
    final_tools = list(tools)
    
    # Add structured output tools, filtering by effective format if narrowed
    if structured_output_tools:
        if (
            effective_response_format
            and isinstance(effective_response_format, ToolStrategy)
            and effective_response_format != response_format
        ):
            # Filter to only tools in the narrowed format
            narrowed_names = {tc.name for tc in effective_response_format.schema_specs}
            structured_tools = [
                info.tool for name, info in structured_output_tools.items()
                if name in narrowed_names
            ]
        else:
            # Use all structured tools
            structured_tools = [info.tool for info in structured_output_tools.values()]
        
        final_tools.extend(structured_tools)
    
    # Bind the model with final tools and effective response format
    bound_model = model.bind_tools(final_tools)
    
    if effective_response_format and hasattr(bound_model, "with_structured_output"):
        bound_model = bound_model.with_structured_output(
            effective_response_format.schema if isinstance(effective_response_format, ToolStrategy)
            else effective_response_format
        )
    
    return bound_model


def _handle_model_output(
    output: Any,
    structured_output_tools: Dict[str, StructuredOutputInfo],
    effective_response_format: Optional[Union[ToolStrategy, Any]] = None,
) -> Dict[str, Any]:
    """Handle model output, parsing structured responses and filtering by effective format."""
    result = {"messages": [], "structured_response": None}
    
    if hasattr(output, "tool_calls") and output.tool_calls:
        for tool_call in output.tool_calls:
            # Check if this is a structured output tool call
            if tool_call["name"] in structured_output_tools:
                # If we have an effective format that's narrowed, check if this call is allowed
                if (
                    effective_response_format
                    and isinstance(effective_response_format, ToolStrategy)
                    and tool_call["name"] not in {tc.name for tc in effective_response_format.schema_specs}
                ):
                    # This tool call is not in the narrowed format, treat as unhandled
                    continue
                
                # Parse the structured response
                info = structured_output_tools[tool_call["name"]]
                try:
                    parsed = info.schema.model_validate(tool_call["args"])
                    result["structured_response"] = parsed
                    # Add tool message to indicate successful parsing
                    result["messages"].append(
                        ToolMessage(
                            content=str(parsed),
                            tool_call_id=tool_call.get("id", ""),
                        )
                    )
                except Exception as e:
                    # Failed to parse, treat as regular tool call
                    result["messages"].append(
                        ToolMessage(
                            content=f"Error parsing structured output: {e}",
                            tool_call_id=tool_call.get("id", ""),
                        )
                    )
    
    return result


def _create_agent_node(
    model: BaseLanguageModel,
    tools: Sequence[BaseTool],
    middleware: Optional[Sequence[MiddlewareFunction]] = None,
    response_format: Optional[Union[ToolStrategy, Any]] = None,
) -> Callable:
    """Create the agent node function."""
    # Get structured output tools from response format
    structured_output_tools = {}
    if isinstance(response_format, ToolStrategy):
        structured_output_tools = get_structured_output_tools(response_format)
    
    async def agent_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Agent node that processes messages and returns responses."""
        messages = state.get("messages", [])
        
        # Get effective response format from state (set by middleware) or use original
        effective_response_format = state.get("effective_response_format", response_format)
        
        # Create model request
        request = ModelRequest(
            messages=messages,
            tools=tools,
            response_format=effective_response_format,
        )
        
        # Apply middleware if provided
        if middleware:
            async def base_handler(req: ModelRequest) -> ModelResponse:
                bound_model = _get_bound_model(
                    model=model,
                    tools=req.tools,
                    response_format=response_format,
                    structured_output_tools=structured_output_tools,
                    effective_response_format=req.response_format,
                )
                output = await bound_model.ainvoke(req.messages)
                return ModelResponse(output=output)
            
            response = await apply_middleware(middleware, request, base_handler)
            output = response.output
            
            # Store effective response format in state for edge functions
            state["effective_response_format"] = request.response_format
        else:
            bound_model = _get_bound_model(
                model=model,
                tools=tools,
                response_format=response_format,
                structured_output_tools=structured_output_tools,
                effective_response_format=effective_response_format,
            )
            output = await bound_model.ainvoke(messages)
        
        # Handle the output
        result = _handle_model_output(
            output,
            structured_output_tools,
            effective_response_format=state.get("effective_response_format", response_format),
        )
        
        # Update state
        new_state = dict(state)
        new_state["messages"] = messages + [output] + result["messages"]
        if result["structured_response"] is not None:
            new_state["structured_response"] = result["structured_response"]
        
        return new_state
    
    return agent_node


def _should_continue(state: Dict[str, Any]) -> str:
    """Determine if the agent should continue or end."""
    messages = state.get("messages", [])
    if not messages:
        return "end"
    
    last_message = messages[-1]
    
    # Check if we have a structured response
    if state.get("structured_response") is not None:
        return "end"
    
    # Check if the last message has tool calls
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        # Check if any tool calls are for structured output
        effective_format = state.get("effective_response_format")
        if isinstance(effective_format, ToolStrategy):
            narrowed_names = {tc.name for tc in effective_format.schema_specs}
            for tool_call in last_message.tool_calls:
                if tool_call["name"] in narrowed_names:
                    return "end"
        return "continue"
    
    return "end"


def _create_tool_node(tools: Sequence[BaseTool]) -> Callable:
    """Create the tool execution node."""
    tool_map = {tool.name: tool for tool in tools}
    
    async def tool_node(state: Dict[str, Any]) -> Dict[str, Any]:
        """Execute tools based on tool calls in the last message."""
        messages = state.get("messages", [])
        if not messages:
            return state
        
        last_message = messages[-1]
        if not (hasattr(last_message, "tool_calls") and last_message.tool_calls):
            return state
        
        tool_messages = []
        for tool_call in last_message.tool_calls:
            tool_name = tool_call["name"]
            if tool_name in tool_map:
                tool = tool_map[tool_name]
                try:
                    result = await tool.ainvoke(tool_call["args"])
                    tool_messages.append(
                        ToolMessage(
                            content=str(result),
                            tool_call_id=tool_call.get("id", ""),
                        )
                    )
                except Exception as e:
                    tool_messages.append(
                        ToolMessage(
                            content=f"Error executing tool {tool_name}: {e}",
                            tool_call_id=tool_call.get("id", ""),
                        )
                    )
        
        new_state = dict(state)
        new_state["messages"] = messages + tool_messages
        return new_state
    
    return tool_node


def create_agent(
    model: BaseLanguageModel,
    tools: Sequence[BaseTool],
    *,
    middleware: Optional[Sequence[MiddlewareFunction]] = None,
    response_format: Optional[Union[ToolStrategy, Any]] = None,
    **kwargs: Any,
) -> CompiledStateGraph:
    """Create an agent with the given model, tools, and optional middleware.
    
    Args:
        model: The language model to use
        tools: Tools available to the agent
        middleware: Optional middleware functions to apply
        response_format: Optional structured output format
        **kwargs: Additional arguments
    
    Returns:
        A compiled state graph representing the agent
    """
    # Validate that narrowed response format is a subset of original
    if isinstance(response_format, ToolStrategy):
        # This validation will be done at runtime by middleware
        pass
    
    # Create the state graph
    workflow = StateGraph(dict)
    
    # Add nodes
    agent_node = _create_agent_node(model, tools, middleware, response_format)
    workflow.add_node("agent", agent_node)
    
    if tools:
        tool_node = _create_tool_node(tools)
        workflow.add_node("tools", tool_node)
    
    # Add edges
    workflow.set_entry_point("agent")
    
    if tools:
        workflow.add_conditional_edges(
            "agent",
            _should_continue,
            {
                "continue": "tools",
                "end": "__end__",
            },
        )
        workflow.add_edge("tools", "agent")
    else:
        workflow.add_edge("agent", "__end__")
    
    return workflow.compile()
