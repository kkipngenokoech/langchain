"""OpenAI chat model integration."""

from typing import Any, Dict, List, Optional

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage
from langchain_core.outputs import ChatResult


class ChatOpenAI(BaseChatModel):
    """OpenAI Chat large language models.

    To use, you should have the ``openai`` python package installed, and the
    environment variable ``OPENAI_API_KEY`` set with your API key.

    Any parameters that are valid to be passed to the openai.create call can be passed
    in, even if not explicitly saved on this class.

    Example:
        .. code-block:: python

            from langchain_classic.chat_models import ChatOpenAI
            llm = ChatOpenAI(model="gpt-4o-mini")
    """

    def __init__(self, **kwargs: Any) -> None:
        """Initialize the ChatOpenAI model."""
        super().__init__(**kwargs)

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        """Call out to OpenAI's endpoint with k unique prompts.

        Args:
            messages: The messages to pass into the model.
            stop: Optional list of stop words to use when generating.
            run_manager: Optional callback manager.

        Returns:
            The full LLM output.

        Example:
            .. code-block:: python

                response = llm._generate(messages)
        """
        # Implementation would go here
        pass

    @property
    def _llm_type(self) -> str:
        """Return type of chat model."""
        return "openai-chat"
