"""OpenAI Functions agent."""

from typing import Any, Dict, List, Optional, Sequence

from langchain_core.agents import AgentAction, AgentFinish
from langchain_core.callbacks import CallbackManagerForChainRun
from langchain_core.language_models import BaseLanguageModel
from langchain_core.messages import BaseMessage
from langchain_core.tools import BaseTool


class OpenAIFunctionsAgent:
    """Agent that uses OpenAI Functions.

    Example:
        .. code-block:: python

            from langchain_classic.agents import OpenAIFunctionsAgent
            from langchain_classic.chat_models import ChatOpenAI
            from langchain_core.tools import Tool

            llm = ChatOpenAI(model="gpt-4o-mini")
            tools = [Tool(name="search", description="Search tool", func=lambda x: x)]
            agent = OpenAIFunctionsAgent.from_llm_and_tools(llm, tools)
    """

    def __init__(
        self,
        llm: BaseLanguageModel,
        tools: Sequence[BaseTool],
        **kwargs: Any,
    ) -> None:
        """Initialize the agent."""
        self.llm = llm
        self.tools = tools

    @classmethod
    def from_llm_and_tools(
        cls,
        llm: BaseLanguageModel,
        tools: Sequence[BaseTool],
        **kwargs: Any,
    ) -> "OpenAIFunctionsAgent":
        """Create an agent from an LLM and tools.

        Args:
            llm: The language model to use.
            tools: The tools to use.

        Returns:
            The agent.

        Example:
            .. code-block:: python

                from langchain_classic.chat_models import ChatOpenAI
                llm = ChatOpenAI(model="gpt-4o-mini")
                agent = OpenAIFunctionsAgent.from_llm_and_tools(llm, tools)
        """
        return cls(llm=llm, tools=tools, **kwargs)

    def plan(
        self,
        intermediate_steps: List[tuple],
        callbacks: Optional[CallbackManagerForChainRun] = None,
        **kwargs: Any,
    ) -> AgentAction | AgentFinish:
        """Given input, decided what to do.

        Args:
            intermediate_steps: Steps the LLM has taken to date,
                along with observations
            callbacks: Callbacks to run.
            **kwargs: User inputs.

        Returns:
            Action specifying what tool to use.
        """
        # Implementation would go here
        pass
