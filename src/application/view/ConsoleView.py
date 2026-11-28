from src.application.component.SMSTextBox import SMSTextBox
from src.application.service.MainThread import MainThread
from src.application.service.ThemeProvider import ThemeProvider
from src.application.view.SMSView import SMSView
from src.domain.event.EventManagerInterface import EventManagerInterface


class ConsoleView(SMSView):
    def __init__(
        self,
        container,
        theme_provider: ThemeProvider,
        event_manager: EventManagerInterface,
        main_thread: MainThread,
    ):
        super().__init__(container, theme_provider, event_manager, main_thread)

        self.create_view()

    def create_view(self):
        self.render_title("Console output")
        self.render_toolbar([("Clear", self.__clear, "ghost")])
        self.render_status()

        self.output = SMSTextBox(container=self, theme=self.theme)
        self.output.grid(row=self.ROW_BODY, column=0, sticky="nsew")

        self.subscribe("output", lambda message: self.output.append(message + "\n"))

    def __clear(self):
        self.output.clear()
