"""LLM Chain for connecting prompts and LLMs."""

from typing import Any, Dict, List, Optional

from langchain_core.callbacks import CallbackManagerForChainRun
from langchain_core.chains import Chain
from langchain_core.language_models import BaseLanguageModel
from langchain_core.prompts import BasePromptTemplate


class LLMChain(Chain):
    """Chain to run queries against LLMs.

    Example:
        .. code-block:: python

            from langchain_classic.chains import LLMChain
            from langchain_classic.chat_models import ChatOpenAI
            from langchain_core.prompts import PromptTemplate

            prompt = PromptTemplate.from_template("Tell me a joke about {topic}")
            llm = ChatOpenAI(model="gpt-4o-mini")
            chain = LLMChain(llm=llm, prompt=prompt)
            chain.run(topic="cats")
    """

    def __init__(
        self,
        llm: BaseLanguageModel,
        prompt: BasePromptTemplate,
        **kwargs: Any,
    ) -> None:
        """Initialize the chain."""
        super().__init__(**kwargs)
        self.llm = llm
        self.prompt = prompt

    @property
    def input_keys(self) -> List[str]:
        """Will be whatever keys the prompt expects.

        :meta private:
        """
        return self.prompt.input_variables

    @property
    def output_keys(self) -> List[str]:
        """Will always return text key.

        :meta private:
        """
        return ["text"]

    def _call(
        self,
        inputs: Dict[str, Any],
        run_manager: Optional[CallbackManagerForChainRun] = None,
    ) -> Dict[str, str]:
        """Run the chain.

        Args:
            inputs: Dictionary of inputs to the chain.
            run_manager: Optional callback manager.

        Returns:
            Dictionary with the output text.
        """
        # Implementation would go here
        return {"text": ""}

    def run(self, **kwargs: Any) -> str:
        """Convenience method for executing chain.

        Args:
            **kwargs: Keyword arguments to pass to the chain.

        Returns:
            The output text.

        Example:
            .. code-block:: python

                from langchain_classic.chat_models import ChatOpenAI
                llm = ChatOpenAI(model="gpt-4o-mini")
                result = chain.run(topic="programming")
        """
        return self(kwargs)["text"]
