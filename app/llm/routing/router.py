
from app.llm.routing.policies import LLMRoutingPolicy


class LLMRouter:
    """
    Selects providers and evaluates fallback permissions
    according to task-specific routing policies.
    """

    def __init__(self, registry, policy=LLMRoutingPolicy):
        self.registry = registry
        self.policy = policy

    def select_provider(self, task):
        routing_policy = self.policy.get_policy(task)

        primary_name = routing_policy["primary"]
        fallback_name = routing_policy["fallback"]

        primary = self.registry.get(primary_name)

        if primary is not None:
            return primary

        if fallback_name:
            fallback = self.registry.get(fallback_name)

            if fallback is not None:
                return fallback

        raise RuntimeError(
            f"No available provider for task: {task}"
        )

    def should_fallback(self, task, error_type):
        """
        Determine whether a particular error permits fallback.
        """

        if error_type is None:
            return False

        routing_policy = self.policy.get_policy(task)

        if not routing_policy["fallback"]:
            return False

        return error_type in routing_policy.get(
            "fallback_on",
            (),
        )

    def get_fallback_provider(self, task, failed_provider):
        """
        Return a fallback only when the failed provider was
        the configured primary provider for this task.
        """

        routing_policy = self.policy.get_policy(task)

        primary = self.registry.get(
            routing_policy["primary"]
        )

        fallback_name = routing_policy["fallback"]

        if primary is not failed_provider:
            return None

        if not fallback_name:
            return None

        return self.registry.get(fallback_name)
