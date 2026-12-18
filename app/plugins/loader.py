import importlib
import inspect
import pkgutil


class PluginLoader:
    """
    Generic plugin loader used throughout Kara.

    Automatically discovers subclasses of a given base class.
    Optional dependencies are supplied only to matching classes.
    """

    @staticmethod
    def load(
        package_name: str,
        base_class,
        dependencies: dict | None = None,
    ):
        plugins = []
        dependencies = dependencies or {}

        package = importlib.import_module(package_name)

        for _, module_name, _ in pkgutil.walk_packages(
            package.__path__,
            package.__name__ + ".",
        ):
            if module_name.endswith("__init__"):
                continue

            if module_name.endswith(".base"):
                continue

            module = importlib.import_module(module_name)

            for _, obj in inspect.getmembers(module, inspect.isclass):
                if (
                    issubclass(obj, base_class)
                    and obj is not base_class
                    and obj.__module__ == module.__name__
                ):
                    plugin_dependencies = dependencies.get(
                        obj.__name__,
                        {},
                    )

                    plugins.append(obj(**plugin_dependencies))

        return plugins