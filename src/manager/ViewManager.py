from inspect import signature

from pysman.service_manager import ServiceManager

from src.application.view.SMSView import SMSView


class ViewManager:
    """Instantiates the views with their dependencies and keeps the live instances.

    Views are mounted into a container, and remounted whenever the interface has to
    be rebuilt, for instance after a theme change. A view asks for an interface the way
    a service does, and gets whatever the aliases in Main bind it to.
    """

    def __init__(self):
        self.view_container = {}
        self.view_blueprints = {}
        self.container = None
        self.service_manager = None

    def set_service_manager(self, service_manager: ServiceManager):
        self.service_manager = service_manager

    def set_views(self, views: dict[str, type[SMSView]]):
        self.view_blueprints = views

    def get(self, view_name: str) -> SMSView:
        return self.view_container[view_name]

    def mount(self, container):
        self.unmount()
        self.container = container

        for view_name, view in self.view_blueprints.items():
            self.view_container[view_name] = self.__instantiate(container, view)

    def unmount(self):
        for view in self.view_container.values():
            view.destroy()

        self.view_container = {}

    def __instantiate(self, container, view: type[SMSView]) -> SMSView:
        """The first argument is the container, every other one is resolved from its
        annotation."""
        dependencies = [
            self.__resolve(parameter.annotation)
            for name, parameter in signature(view).parameters.items()
            if name != "container"
        ]

        return view(container, *dependencies)

    def __resolve(self, annotation: type):
        implementation = self.service_manager.aliases.get(annotation.__name__, annotation)

        return self.service_manager.get_service(implementation.__name__)
