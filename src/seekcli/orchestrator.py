"""Orchestrator - routes user intents to appropriate agents."""

from typing import AsyncIterator, Dict, List, Optional

from seekcli.agents.base import BaseAgent
from seekcli.agents.general import GeneralAgent
from seekcli.agents.log_analyzer import LogAnalyzerAgent
from seekcli.agents.openapi_test_generator import OpenAPITestGeneratorAgent
from seekcli.agents.remote_connect import RemoteConnectAgent
from seekcli.providers.base import StreamChunk


class Orchestrator:
    """Routes user intents to specialized agents using rule-based matching."""

    def __init__(self):
        """Initialize orchestrator with all agents."""
        # Register specialized agents
        self._agents: List[BaseAgent] = [
            OpenAPITestGeneratorAgent(),
            RemoteConnectAgent(),
            LogAnalyzerAgent(),
        ]

        # General agent as fallback
        self._general_agent = GeneralAgent()

    def _route_to_agent(
        self, user_input: str, agent_name: Optional[str] = None
    ) -> BaseAgent:
        """Route user input to appropriate agent based on keywords or manual selection.

        Args:
            user_input: User's natural language input
            agent_name: Optional agent name for manual selection

        Returns:
            BaseAgent: Selected agent (general agent if no match)
        """
        # Manual agent selection takes priority
        if agent_name:
            for agent in self._agents:
                if agent.name == agent_name:
                    return agent
            if self._general_agent.name == agent_name:
                return self._general_agent

        # Check each specialized agent for keyword match
        for agent in self._agents:
            if agent.matches_intent(user_input):
                return agent

        # Default to general agent
        return self._general_agent

    async def process_intent(
        self,
        user_input: str,
        context: Optional[Dict] = None,
        agent_name: Optional[str] = None,
    ) -> AsyncIterator[StreamChunk]:
        """Process user intent by routing to appropriate agent.

        Args:
            user_input: User's natural language request
            context: Optional context (credentials, conversation history, etc.)
            agent_name: Optional agent name for manual selection

        Yields:
            StreamChunk: Streaming response from selected agent
        """
        if not user_input or not user_input.strip():
            yield StreamChunk(
                content="Please provide a request.",
                chunk_type="error",
                is_final=True,
            )
            return

        # Route to agent
        agent = self._route_to_agent(user_input, agent_name)

        # Emit agent selection info with system chunk type
        if agent.name != "general":
            yield StreamChunk(
                content=f"Agent: {agent.name}",
                chunk_type="system",
                metadata={"agent": agent.name, "description": agent.description},
            )

        # Process with selected agent
        try:
            async for chunk in agent.process(user_input, context):
                yield chunk
        except Exception as e:
            yield StreamChunk(
                content=f"Agent error: {str(e)}",
                chunk_type="error",
                is_final=True,
            )

    def list_agents(self) -> List[Dict[str, str]]:
        """List all available agents with their capabilities.

        Returns:
            List of agent info dicts
        """
        agents_info = []

        for agent in self._agents:
            agents_info.append(
                {
                    "name": agent.name,
                    "description": agent.description,
                    "keywords": ", ".join(agent.keywords),
                }
            )

        agents_info.append(
            {
                "name": self._general_agent.name,
                "description": self._general_agent.description,
                "keywords": "fallback for all queries",
            }
        )

        return agents_info
